/* The page Files (an explorer of the car's files). The page works without this script (every change is a form post); this adds what a form cannot do:
   uploads with a bar - one file after the other, also a dropped folder with its folders -, moving by dragging a row onto a folder, the sheet of actions of a
   row (the dots, or a right click), the choice of a target folder for Move, and the bar that appears when something is ticked.
   The root [#fx] holds the address of the page (data-base), the folder that is open (data-folder) and the texts the script says (data-t-*). A row is
   [.fx-row] with data-token ("d12" a folder, "f7" a file), data-name and data-href. */
(function () {
  var root = document.getElementById("fx");
  if (!root) { return; }
  var base = root.getAttribute("data-base"), here = root.getAttribute("data-folder") || "";
  var form = document.getElementById("fx-form"), bar = document.getElementById("fx-bar"), rowsBox = document.getElementById("fx-rows");
  var say = function (key) { return root.getAttribute("data-t-" + key) || ""; };
  var el = function (id) { return document.getElementById(id); };
  var reload = function () { window.location.href = window.location.pathname + window.location.search; };
  var readonly = root.hasAttribute("data-readonly");  /* looking only: nothing goes in and nothing is moved */

  /* ---------------------------------------------------------------- what is ticked */
  function ticks() { return form ? Array.prototype.slice.call(form.querySelectorAll(".fx-row .fx-tick:checked")) : []; }
  function tokens() { return ticks().map(function (box) { return box.value; }); }
  function refresh() {
    var on = ticks(), all = form ? form.querySelectorAll(".fx-row .fx-tick") : [];
    Array.prototype.forEach.call(form ? form.querySelectorAll(".fx-row") : [], function (row) {
      var box = row.querySelector(".fx-tick");
      row.classList.toggle("sel", !!(box && box.checked));
    });
    if (!bar) { return; }
    bar.hidden = !on.length;
    el("fx-count").textContent = say("selected").replace("{n}", String(on.length));
    if (el("fx-do-rename")) { el("fx-do-rename").hidden = on.length !== 1; }
    var allbox = el("fx-all");
    allbox.checked = on.length > 0 && on.length === all.length;
    allbox.indeterminate = on.length > 0 && on.length < all.length;
  }
  if (form) {
    form.addEventListener("change", function (event) {
      if (event.target.id === "fx-all") {
        Array.prototype.forEach.call(form.querySelectorAll(".fx-row .fx-tick"), function (box) { box.checked = event.target.checked; });
      }
      refresh();
    });
  }
  var trail = document.querySelector(".fx-trail");
  if (trail) { trail.scrollLeft = trail.scrollWidth; }  /* a long path shows its end: the folder that is open */

  /* a picture that cannot be shown as a small picture keeps its symbol */
  root.addEventListener("error", function (event) {
    if (event.target && event.target.tagName === "IMG" && event.target.closest(".fx-thumb")) { event.target.remove(); }
  }, true);

  /* ---------------------------------------------------------------- the sheet of actions of a row, rename, move, delete */
  function rowOf(node) { return node && node.closest ? node.closest(".fx-row") : null; }
  function open(dialog) { if (dialog.showModal) { dialog.showModal(); } else { dialog.setAttribute("open", ""); } }

  function sheet(row) {
    var dir = row.getAttribute("data-kind") === "dir", token = row.getAttribute("data-token"), href = row.getAttribute("data-href");
    el("fx-act-t").textContent = row.getAttribute("data-name");
    el("fx-a-open").setAttribute("href", href);
    el("fx-a-open").target = dir ? "" : "_blank";
    el("fx-a-dl").setAttribute("href", dir ? base + "/zip?d=" + token.slice(1) : href + "?dl=1");
    var does = function (id, what) { if (el(id)) { el(id).onclick = function () { el("fx-act").close(); what(); }; } };  /* (not there for who may not) */
    does("fx-a-rename", function () { rename(token, row.getAttribute("data-name")); });
    does("fx-a-move", function () { moveDialog([token]); });
    does("fx-a-delete", function () { removeNow([token]); });
    open(el("fx-act"));
  }
  function rename(token, name) {
    el("fx-ren-sel").value = token;
    var input = el("fx-ren-name");
    input.value = name;
    open(el("fx-ren"));
    input.focus();
    var dot = token[0] === "f" ? name.lastIndexOf(".") : -1;  /* a file: the name without its ending is chosen, so typing keeps the ending */
    input.setSelectionRange(0, dot > 0 ? dot : name.length);
  }
  function removeNow(list) {
    el("fx-del-sel").value = "";
    var f = el("fx-del");
    Array.prototype.forEach.call(f.querySelectorAll("input[name=sel]:not(#fx-del-sel)"), function (n) { n.remove(); });
    list.forEach(function (t, i) {
      var input = i === 0 ? el("fx-del-sel") : f.appendChild(document.createElement("input"));
      input.type = "hidden"; input.name = "sel"; input.value = t;
    });
    if (f.requestSubmit) { f.requestSubmit(); } else { f.submit(); }
  }
  function moveDialog(list) {
    var targets = el("fx-targets"), picked = el("fx-mv-sel");
    picked.textContent = "";
    list.forEach(function (t) {
      var input = document.createElement("input");
      input.type = "hidden"; input.name = "sel"; input.value = t;
      picked.appendChild(input);
    });
    targets.textContent = "";
    var skip = list.filter(function (t) { return t[0] === "d"; }).join(",");
    fetch(base + "/tree?skip=" + encodeURIComponent(skip), { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (data) {
      var add = function (id, name, level, path) {
        var b = document.createElement("button");
        b.type = "button"; b.className = "mi fx-target";
        b.style.paddingInlineStart = "calc(var(--mi-pad-x) + " + (level * 18) + "px)";
        b.title = path;
        var chip = document.createElement("span");
        chip.className = "mi-ic c4";
        chip.innerHTML = el("fx-folder-ico").innerHTML;
        var text = document.createElement("span");
        text.className = "mi-t"; text.textContent = name;
        b.appendChild(chip); b.appendChild(text);
        if (String(id) === here) { b.disabled = true; }
        b.addEventListener("click", function () { el("fx-mv-to").value = id; el("fx-mv-form").submit(); });
        targets.appendChild(b);
      };
      add("", say("top"), 0, "");
      data.folders.forEach(function (f) { add(f.id, f.name, f.level, f.path); });
      open(el("fx-mv"));
    }).catch(function () { problem(say("failed")); });
  }

  root.addEventListener("click", function (event) {
    var more = event.target.closest(".fx-more");
    if (more) { event.preventDefault(); sheet(rowOf(more)); return; }
    var inline = event.target.closest("[data-fx]");
    if (inline) {
      var row = rowOf(inline), token = row.getAttribute("data-token"), what = inline.getAttribute("data-fx");
      if (what === "rename") { rename(token, row.getAttribute("data-name")); }
      else if (what === "move") { moveDialog([token]); }
      else if (what === "delete") { removeNow([token]); }
      return;
    }
    if (event.target.closest("#fx-do-rename")) { var one = tokens(); if (one.length === 1) { rename(one[0], rowFor(one[0]).getAttribute("data-name")); } return; }
    if (event.target.closest("#fx-do-move")) { moveDialog(tokens()); return; }
  });
  function rowFor(token) { return form.querySelector('.fx-row[data-token="' + token + '"]'); }
  root.addEventListener("contextmenu", function (event) {
    var row = rowOf(event.target);
    if (row) { event.preventDefault(); sheet(row); }
  });

  /* ---------------------------------------------------------------- uploading */
  var queue = [], running = false, finished = 0, total = 0, failed = [];
  var panel = el("fx-up");

  function add(list, folder) {
    if (!list.length) { return; }
    if (!running) { finished = 0; total = 0; failed = []; el("fx-up-err").textContent = ""; el("fx-up-end").hidden = true; }
    list.forEach(function (item) { queue.push({ file: item.file, rel: item.rel || "", folder: folder }); });
    total += list.length;
    panel.hidden = false;
    if (!running) { running = true; next(); }
  }
  function progress(part) {
    el("fx-up-t").textContent = say("uploading").replace("{i}", String(Math.min(finished + 1, total))).replace("{n}", String(total));
    el("fx-up-bar").style.width = Math.round(((finished + part) / total) * 100) + "%";
  }
  function next() {
    var item = queue.shift();
    if (!item) { return end(); }
    el("fx-up-n").textContent = item.rel || item.file.name;
    progress(0);
    var data = new FormData();
    data.append("folder", item.folder);
    if (item.rel) { data.append("relpath", item.rel); }
    data.append("file", item.file, item.file.name);
    var xhr = new XMLHttpRequest();
    xhr.open("POST", base + "/upload");
    xhr.setRequestHeader("X-Requested-With", "fetch");
    xhr.upload.onprogress = function (e) { if (e.lengthComputable && e.total) { progress(e.loaded / e.total); } };
    var done = function (error) {
      if (error) { failed.push({ name: item.rel || item.file.name, error: error }); }
      finished += 1;
      next();
    };
    xhr.onload = function () {
      var said = null;
      try { said = JSON.parse(xhr.responseText); } catch (e) { said = null; }
      done(xhr.status >= 200 && xhr.status < 300 && said && said.ok ? "" : ((said && said.error) || ("HTTP " + xhr.status)));
    };
    xhr.onerror = function () { done("network"); };
    xhr.send(data);
  }
  function end() {
    running = false;
    el("fx-up-bar").style.width = "100%";
    if (!failed.length) { reload(); return; }
    el("fx-up-t").textContent = say("failed");
    el("fx-up-n").textContent = "";
    failed.forEach(function (f) {
      var li = document.createElement("li");
      li.textContent = f.name + " - " + f.error;
      el("fx-up-err").appendChild(li);
    });
    el("fx-up-end").hidden = false;
  }
  el("fx-up-reload").addEventListener("click", reload);

  Array.prototype.forEach.call(document.querySelectorAll("input[data-fx-pick]"), function (input) {
    input.addEventListener("change", function (event) {
      event.stopImmediatePropagation();  /* (app.js would send the form: the files go one by one, with a bar) */
      add(Array.prototype.map.call(input.files, function (f) { return { file: f }; }), here);
      input.value = "";
    }, true);
  });
  /* a photo of the camera is called "image.jpg" on an iPhone, always: a name with the day and the time says more and is free */
  function stamped(file) {
    var d = new Date(), pad = function (n) { return (n < 10 ? "0" : "") + n; };
    var ext = (/\.[A-Za-z0-9]+$/.exec(file.name) || [file.type === "image/png" ? ".png" : ".jpg"])[0].toLowerCase();
    var name = say("photo") + " " + d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + " " + pad(d.getHours()) + "-" + pad(d.getMinutes()) + "-" + pad(d.getSeconds()) + ext;
    try { return new File([file], name, { type: file.type, lastModified: file.lastModified }); } catch (e) { return file; }
  }
  Array.prototype.forEach.call(document.querySelectorAll("input[data-fx-cam]"), function (input) {
    input.addEventListener("change", function () {
      add(Array.prototype.map.call(input.files, function (f) { return { file: stamped(f) }; }), here);
      input.value = "";
    });
  });

  /* ---------------------------------------------------------------- drag and drop: files from outside go in, rows go into a folder */
  var INNER = "application/x-ca-files";
  function has(event, type) { var t = event.dataTransfer && event.dataTransfer.types; return !!t && Array.prototype.indexOf.call(t, type) >= 0; }
  function dropTarget(event) {
    var row = event.target.closest ? event.target.closest(".fx-row.dir, [data-drop]") : null;
    if (!row) { return null; }
    return { node: row, folder: row.hasAttribute("data-drop") ? row.getAttribute("data-drop") : row.getAttribute("data-token").slice(1) };
  }
  function clearOn() { Array.prototype.forEach.call(root.querySelectorAll(".drop-on"), function (n) { n.classList.remove("drop-on"); }); }

  if (rowsBox && !readonly) {
    rowsBox.addEventListener("dragstart", function (event) {
      var row = rowOf(event.target);
      if (!row) { return; }
      var own = row.querySelector(".fx-tick");
      var list = own && own.checked ? tokens() : [row.getAttribute("data-token")];
      event.dataTransfer.setData(INNER, list.join(","));
      event.dataTransfer.effectAllowed = "move";
    });
  }
  document.addEventListener("dragover", function (event) {
    if (readonly || (!has(event, "Files") && !has(event, INNER))) { return; }
    event.preventDefault();  /* (else the browser opens a file that was dropped beside the page) */
    clearOn();
    var hit = dropTarget(event);
    if (hit) { hit.node.classList.add("drop-on"); }
    else if (has(event, "Files")) { document.body.classList.add("fx-dragging"); }
  });
  document.addEventListener("dragleave", function (event) {
    if (!event.relatedTarget) { document.body.classList.remove("fx-dragging"); clearOn(); }
  });
  document.addEventListener("drop", function (event) {
    var inner = has(event, INNER), outer = has(event, "Files");
    if (readonly || (!inner && !outer)) { return; }
    event.preventDefault();
    document.body.classList.remove("fx-dragging");
    var hit = dropTarget(event);
    clearOn();
    if (inner) {
      if (!hit) { return; }
      var data = new FormData();
      data.append("folder", here);
      data.append("to", hit.folder);
      event.dataTransfer.getData(INNER).split(",").forEach(function (t) { data.append("sel", t); });
      fetch(base + "/move", { method: "POST", body: data, credentials: "same-origin", headers: { "X-Requested-With": "fetch" } })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok && j.ok, error: j.error }; }); })
        .then(function (res) { if (res.ok) { reload(); } else { problem(res.error); } })
        .catch(function () { problem("network"); });
      return;
    }
    gather(event.dataTransfer, hit ? hit.folder : here);
  });

  function problem(text) {
    var slot = document.querySelector(".notice-slot");
    if (!slot) { return; }
    var note = document.createElement("div");
    note.className = "notice err"; note.setAttribute("role", "alert");
    note.textContent = text;
    slot.appendChild(note);
  }

  /* what was dropped: files, or folders (read through the entries of the browser, with their path) */
  function gather(transfer, folder) {
    var found = [], pending = 0, closed = false;
    var finish = function () { if (closed && !pending) { add(found, folder); } };
    var walk = function (entry, path) {
      pending += 1;
      if (entry.isFile) {
        entry.file(function (file) { found.push({ file: file, rel: path ? path + "/" + file.name : "" }); pending -= 1; finish(); }, function () { pending -= 1; finish(); });
      } else if (entry.isDirectory) {
        var reader = entry.createReader(), here2 = path ? path + "/" + entry.name : entry.name;
        var more = function () {
          reader.readEntries(function (list) {
            if (!list.length) { pending -= 1; finish(); return; }
            Array.prototype.forEach.call(list, function (child) { walk(child, here2); });
            more();
          }, function () { pending -= 1; finish(); });
        };
        more();
      } else { pending -= 1; finish(); }
    };
    var items = transfer.items;
    if (items && items.length && items[0].webkitGetAsEntry) {
      var entries = [];
      Array.prototype.forEach.call(items, function (it) { var e = it.kind === "file" ? it.webkitGetAsEntry() : null; if (e) { entries.push(e); } });
      entries.forEach(function (e) { walk(e, ""); });
      closed = true;
      finish();
    } else {
      add(Array.prototype.map.call(transfer.files, function (f) { return { file: f }; }), folder);
    }
  }

  /* ---------------------------------------------------------------- the viewer: a file is shown IN the page, so nobody is sent out of the app (a phone that
     is used like an app would leave it for a tab of the browser). A picture, a video, a sound, a text and - where the device can - a PDF are shown; the others
     get a card with the download. The arrows (and the keys, and a swipe) go to the file before and after it in the list. */
  var view = el("fx-view"), vbody = el("fx-view-body"), shown = [], at = 0, seq = 0, CUT = 512 * 1024;
  var vsay = function (key) { return view.getAttribute("data-t-" + key) || ""; };
  var IOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);  /* (a PDF in a frame shows only its first page there) */

  function clearView() { vbody.textContent = ""; }  /* (also stops a video) */
  function card(text, withOpen) {
    var box = document.createElement("div"), p = document.createElement("p");
    box.className = "fx-view-none";
    p.textContent = text;
    box.appendChild(p);
    var row = document.createElement("div");
    row.className = "fx-view-btns";
    [["fx-view-open", withOpen], ["fx-view-dl", true]].forEach(function (pair) {
      if (!pair[1]) { return; }
      var src = el(pair[0]), a = document.createElement("a");
      a.className = "button" + (pair[0] === "fx-view-open" || !withOpen ? " primary" : "");
      a.href = src.getAttribute("href");
      if (src.hasAttribute("download")) { a.setAttribute("download", ""); } else { a.target = "_blank"; a.rel = "noopener"; }
      a.innerHTML = src.innerHTML + "<span></span>";
      a.lastChild.textContent = src.getAttribute("title");
      row.appendChild(a);
    });
    box.appendChild(row);
    vbody.appendChild(box);
  }
  function media(tag, url) {
    var node = document.createElement(tag);
    node.controls = true;
    if (tag === "video") { node.setAttribute("playsinline", ""); }
    node.preload = "metadata";
    node.src = url;
    vbody.appendChild(node);
  }
  function showText(url, row, token) {
    fetch(url, { credentials: "same-origin", headers: { Range: "bytes=0-" + (CUT - 1) } }).then(function (r) {
      if (!r.ok) { throw new Error("status"); }
      var said = /charset=([^;]+)/i.exec(r.headers.get("content-type") || "");
      return r.arrayBuffer().then(function (buf) { return { buf: buf, charset: said ? said[1].trim() : "utf-8", cut: parseInt(row.getAttribute("data-size"), 10) > CUT }; });
    }).then(function (got) {
      if (token !== seq) { return; }
      var text;
      try { text = new TextDecoder(got.charset).decode(got.buf); } catch (e) { text = new TextDecoder("utf-8").decode(got.buf); }
      var pre = document.createElement("pre");
      pre.className = "fx-view-text";
      pre.textContent = text;  /* (text, never markup) */
      vbody.appendChild(pre);
      if (got.cut) { var p = document.createElement("p"); p.className = "fx-view-note"; p.textContent = vsay("cut"); vbody.appendChild(p); }
    }).catch(function () { if (token === seq) { clearView(); card(vsay("fail"), false); } });
  }
  function show(i) {
    at = Math.max(0, Math.min(i, shown.length - 1));
    var row = shown[at], url = row.getAttribute("data-href"), kind = row.getAttribute("data-view"), name = row.getAttribute("data-name"), token = ++seq;
    el("fx-view-t").textContent = name;
    el("fx-view-dl").setAttribute("href", url + "?dl=1");
    el("fx-view-open").setAttribute("href", url);
    el("fx-view-pos").textContent = vsay("of").replace("{i}", String(at + 1)).replace("{n}", String(shown.length));
    el("fx-view-prev").disabled = at === 0;
    el("fx-view-next").disabled = at === shown.length - 1;
    view.setAttribute("data-kind", kind);
    clearView();
    if (kind === "image") {
      var img = document.createElement("img");
      img.alt = name;
      img.addEventListener("error", function () { if (token === seq) { clearView(); card(vsay("fail"), false); } });
      img.src = url;
      vbody.appendChild(img);
    } else if (kind === "pdf") {
      if (IOS) { card(vsay("pdf"), true); }
      else { var frame = document.createElement("iframe"); frame.title = name; frame.src = url; vbody.appendChild(frame); }
    } else if (kind === "video" || kind === "audio") { media(kind, url); }
    else if (kind === "text") { showText(url, row, token); }
    else { card(vsay("none"), false); }
    if (!view.open) { open(view); }
  }
  root.addEventListener("click", function (event) {
    var link = event.target.closest(".fx-main");
    if (!link || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey || event.shiftKey) { return; }
    var row = rowOf(link);
    if (!row || row.getAttribute("data-kind") === "dir") { return; }
    event.preventDefault();
    shown = Array.prototype.slice.call(form.querySelectorAll(".fx-row:not(.dir)"));
    show(shown.indexOf(row));
  });
  el("fx-view-prev").addEventListener("click", function () { show(at - 1); });
  el("fx-view-next").addEventListener("click", function () { show(at + 1); });
  view.addEventListener("keydown", function (event) {
    if (event.key === "ArrowLeft" && at > 0) { show(at - 1); } else if (event.key === "ArrowRight" && at < shown.length - 1) { show(at + 1); }
  });
  view.addEventListener("close", function () { seq += 1; clearView(); });
  var swipe = null;
  vbody.addEventListener("touchstart", function (event) { swipe = event.touches.length === 1 ? event.touches[0].clientX : null; }, { passive: true });
  vbody.addEventListener("touchend", function (event) {
    if (swipe === null) { return; }
    var dx = event.changedTouches[0].clientX - swipe;
    swipe = null;
    if (Math.abs(dx) > 70) { show(at + (dx < 0 ? 1 : -1)); }
  });
})();
