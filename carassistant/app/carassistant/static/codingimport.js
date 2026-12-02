/* The import window of a page of an integration (codingimport_web.py, templates/_coding_import.html): three steps in one popup.
   1 put the log in (drop it on the window or choose it - the app finds out what it is, or offers a prepared note when it cannot) - 2 check what would
   happen - 3 the bar, then what came of it.
   The server answers with pieces of a page (every text escaped); they are put in element by element, never as one string of markup. */
(function () {
  var dlg = document.getElementById("cimp");
  if (!dlg || !window.fetch || !window.FormData || !window.DOMParser) { return; }
  var base = dlg.getAttribute("data-base");
  var steps = {}, dots = {};
  [1, 2, 3].forEach(function (n) {
    steps[n] = dlg.querySelector('[data-imp-step="' + n + '"]');
    dots[n] = dlg.querySelector('[data-imp-dot="' + n + '"]');
  });
  var stepName = dlg.querySelector("[data-imp-label]");
  var pick = steps[1].querySelector("form");
  var fileInput = pick.querySelector("input[type=file]"), fileName = pick.querySelector("[data-imp-fname]");
  var area = pick.querySelector("[data-imp-drop]"), unknown = pick.querySelector("[data-imp-unknown]");
  var note = steps[1].querySelector(".imp-msg");
  var prog = steps[3].querySelector(".imp-prog");
  var meter = prog.querySelector("[role=progressbar]"), fill = prog.querySelector(".bar-fill"), pct = prog.querySelector(".upd-prog-pct");
  var result = steps[3].querySelector(".imp-result");
  var busy = false, finished = null;  // finished: null while nothing was imported, else {ok, problems}

  function show(n) {
    [1, 2, 3].forEach(function (i) {
      steps[i].hidden = i !== n;
      dots[i].classList.toggle("on", i === n);
      dots[i].classList.toggle("done", i < n);
    });
    stepName.textContent = dots[n].getAttribute("data-label");
  }

  function piece(html) {
    var doc = new DOMParser().parseFromString(html, "text/html");
    return doc.body.firstElementChild;
  }

  function put(box, el) {
    while (box.firstChild) { box.removeChild(box.firstChild); }
    if (el) { box.appendChild(document.importNode(el, true)); }
  }

  function say(text) { note.textContent = text; note.hidden = !text; }

  function bar(value) {
    fill.style.width = value + "%";
    meter.setAttribute("aria-valuenow", String(value));
    pct.textContent = Math.round(value) + " %";
  }

  function leave() {
    // what was imported shows on the page itself: read it again, with a message that says how it went
    var key = !finished ? "" : (!finished.ok ? "err.ci_failed" : (finished.problems ? "ci_done_problems" : "ci_done"));
    window.location.assign(window.location.pathname + (key ? "?m=" + encodeURIComponent(key) : ""));
  }

  dlg.addEventListener("cancel", function (e) { if (busy) { e.preventDefault(); } });  // Escape does not close the window while it works ...
  dlg.addEventListener("close", function () {
    if (busy && !dlg.open && dlg.showModal) { dlg.showModal(); return; }  // ... and where a browser does not let it be refused, the window comes back
    if (finished) { leave(); }
  });

  // step 1: a file is dropped on the window or chosen with the button (the field itself stays hidden); it goes to the server at once, which finds out
  // what it is and says what it would do - or, when no reader knows it, offers a prepared note
  function forget() {
    fileInput.value = "";
    fileName.textContent = fileName.getAttribute("data-none");
    fileName.classList.remove("set");
    area.classList.remove("on");
    put(unknown, null);
    unknown.hidden = true;
    say("");
  }

  function check(file) {
    if (busy || !file) { return; }
    fileName.textContent = file.name;
    fileName.classList.add("set");
    put(unknown, null);
    unknown.hidden = true;
    say("");
    var data = new FormData();
    data.set("file", file, file.name);
    busy = true;
    dlg.setAttribute("data-busy", "1");
    area.setAttribute("data-reading", dlg.getAttribute("data-reading") || "");
    fetch(pick.getAttribute("action"), { method: "POST", body: data, credentials: "same-origin", cache: "no-store" })
      .then(function (r) { return r.text().then(function (html) { return { ok: r.ok, el: piece(html) }; }); })
      .then(function (a) {
        busy = false;
        dlg.removeAttribute("data-busy");
        area.removeAttribute("data-reading");
        fileInput.value = "";
        if (a.el && a.el.getAttribute("data-imp") === "unknown") {
          put(unknown, a.el);
          unknown.hidden = false;
          return;
        }
        if (!a.ok || !a.el) {
          var why = a.el && a.el.querySelector(".imp-warn");
          say(why ? why.textContent.trim() : dlg.getAttribute("data-error"));
          return;
        }
        put(steps[2], a.el);
        show(2);
      })
      .catch(function () { busy = false; dlg.removeAttribute("data-busy"); area.removeAttribute("data-reading"); say(dlg.getAttribute("data-error")); });
  }

  pick.querySelector("[data-imp-pick]").addEventListener("click", function () { fileInput.click(); });
  fileInput.addEventListener("change", function () { check(fileInput.files && fileInput.files[0]); });
  pick.addEventListener("submit", function (e) { e.preventDefault(); });

  function hasFiles(e) {
    var t = e.dataTransfer && e.dataTransfer.types;
    return !!t && Array.prototype.indexOf.call(t, "Files") >= 0;
  }
  // the whole window takes the file (a file that falls beside the field must not make the browser open it), but only the first step uses it
  dlg.addEventListener("dragover", function (e) {
    if (!hasFiles(e)) { return; }
    e.preventDefault();
    area.classList.toggle("on", !steps[1].hidden && !busy);
  });
  dlg.addEventListener("dragleave", function (e) {
    if (e.target === dlg || !dlg.contains(e.relatedTarget)) { area.classList.remove("on"); }
  });
  dlg.addEventListener("drop", function (e) {
    if (!hasFiles(e)) { return; }
    e.preventDefault();
    area.classList.remove("on");
    if (!steps[1].hidden && e.dataTransfer.files && e.dataTransfer.files.length) { check(e.dataTransfer.files[0]); }
  });

  // step 2: back, or the last yes
  steps[2].addEventListener("click", function (e) {
    if (e.target.closest && e.target.closest("[data-imp-back]")) { forget(); show(1); }
  });
  steps[2].addEventListener("submit", function (e) {
    var form = e.target.closest && e.target.closest("form[data-imp-run]");
    if (!form) { return; }
    e.preventDefault();
    run(new FormData(form));
  });

  // step 3: the bar follows what the server says about its own work; at the end the answer says how it went
  function run(data) {
    if (busy) { return; }
    busy = true;
    dlg.setAttribute("data-busy", "1");
    show(3);
    put(result, null);
    prog.hidden = false;
    bar(0);
    var token = String(data.get("token") || "");
    var over = false;
    function ask() {
      return fetch(base + "/" + encodeURIComponent(token) + "/status", { credentials: "same-origin", cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d && !over && typeof d.pct === "number") { bar(d.pct); } })
        .catch(function () {});  // the next time
    }
    var timer = setInterval(ask, 300);
    ask();
    function end(el) {
      over = true;
      clearInterval(timer);
      busy = false;
      dlg.removeAttribute("data-busy");
      var ok = !!el && el.getAttribute("data-ok") === "1";
      finished = { ok: ok, problems: ok && parseInt(el.getAttribute("data-problems") || "0", 10) > 0 };
      if (ok) { bar(100); }
      prog.hidden = true;
      dots[3].classList.remove("on");
      dots[3].classList.add("done");
      put(result, el);
    }
    fetch(base + "/run", { method: "POST", body: data, credentials: "same-origin", cache: "no-store" })
      .then(function (r) { return r.text(); })
      .then(function (html) { end(piece(html)); })
      .catch(function () {
        var el = document.createElement("div");
        el.setAttribute("data-imp", "done");
        el.setAttribute("data-ok", "0");
        var p = document.createElement("p");
        p.className = "imp-warn";
        p.textContent = dlg.getAttribute("data-error");
        el.appendChild(p);
        end(el);
      });
  }

  dlg.addEventListener("click", function (e) {
    if (e.target.closest && e.target.closest("[data-imp-close]")) { leave(); }
  });
})();
