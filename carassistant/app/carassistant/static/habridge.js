// The page of the Home Assistant plugin (habridge.py, docs/home-assistant.md): choose the entity of Home Assistant for every interface and see at once what it
// delivers. The app asks Home Assistant, this page only asks the app (an administrator only): entities to choose from, the attributes of the chosen one (the
// field Attribute offers them in the same list), and a reading of what is typed.
(function () {
  var form = document.querySelector("[data-hb-form]");
  if (!form || !window.fetch) { return; }
  var panel = form.querySelector("[data-hb-panel]");
  var previewUrl = form.getAttribute("data-preview"), entitiesUrl = form.getAttribute("data-entities"), attributesUrl = form.getAttribute("data-attributes");
  var T = { saved: form.getAttribute("data-saved") || "", all: form.getAttribute("data-all") || "", none: form.getAttribute("data-none") || "", noha: form.getAttribute("data-noha") || "", noattr: form.getAttribute("data-noattr") || "" };
  var PICKABLE = "[data-hb-entity], [data-hb-attr]";  // the two fields that open the list: the entity, and the attribute of it
  var active = null, showAll = false, typing = null, settling = null, asking = 0, checking = null, busy = false;
  var ENTITY = /^[a-z][a-z0-9_]*\.[a-z0-9_]+$/i;  // what an entity of Home Assistant looks like: while only words are typed, the field is searching, not wrong

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) { n.className = cls; }
    if (text !== undefined && text !== null) { n.textContent = text; }
    return n;
  }

  function isAttr(input) { return input.hasAttribute("data-hb-attr"); }

  // the entity of the row a field belongs to (the attribute is read from it)
  function entityOf(input) {
    var box = input.closest(".hb-in, .hb-lrow");
    return box && box.querySelector("[data-hb-entity]");
  }

  // the options of a row are there once an entity is chosen
  function syncOptions(input) {
    var box = input.closest(".hb-in, .hb-lrow");
    var options = box && box.querySelector(".hb-opts");
    if (options) { options.hidden = !ENTITY.test(input.value.trim()); }
  }

  // ---- what each field says (the line under it)
  function setStatus(input, info) {
    var box = input.closest(".hb-in, .hb-lrow");
    var line = box && box.querySelector("[data-hb-status]");
    if (!line) { return; }
    var level = info && info.level ? info.level : "idle";
    line.setAttribute("data-level", level);
    line.textContent = "";
    var dot = el("i", "av-dot" + (level === "ok" || level === "warn" || level === "bad" ? " " + level : ""));
    dot.setAttribute("aria-hidden", "true");
    line.appendChild(dot);
    line.appendChild(el("b", "", info ? info.text : ""));
    if (info && info.from) { line.appendChild(document.createTextNode(" ")); line.appendChild(el("small", "", info.from)); }
  }

  // the attribute of a row is being typed and is not one of the names of the list yet: nothing is said about the row until it is
  function lookingFor(input) {
    if (!active || !isAttr(active) || entityOf(active) !== input) { return false; }
    var name = active.value.trim();
    return name !== "" && !Array.prototype.some.call(panel.querySelectorAll(".hb-opt"), function (b) { return b.getAttribute("data-id") === name; });
  }

  // ---- the line about the trips under the tracker row: about the plugin as it is saved, so it goes while another tracker is typed
  function setTrip(info) {
    var line = form.querySelector("[data-hb-trip]");
    if (!line) { return; }
    var input = form.querySelector('input[name="e.position"]');
    line.hidden = !info || (input && input.value.trim() !== input.defaultValue.trim());
    if (line.hidden) { return; }
    line.setAttribute("data-level", info.level);
    line.textContent = "";
    var dot = el("i", "av-dot" + (info.level === "ok" || info.level === "warn" || info.level === "bad" ? " " + info.level : ""));
    dot.setAttribute("aria-hidden", "true");
    line.appendChild(dot);
    line.appendChild(el("b", "", info.text));
  }

  function check() {
    if (busy) { checking = true; return; }
    busy = true;
    var body = new URLSearchParams(new FormData(form));
    fetch(previewUrl, { method: "POST", body: body, credentials: "same-origin", headers: { "Accept": "application/json" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        busy = false;
        if (!data) { return; }
        var note = form.querySelector("[data-hb-noha]");
        if (note) { note.hidden = data.ha !== false; }  // (Home Assistant cannot be reached: the line says so)
        Array.prototype.forEach.call(form.querySelectorAll("[data-hb-entity]"), function (input) {
          var typed = input.value.trim();
          var searching = (input === active && !ENTITY.test(typed)) || lookingFor(input);  // (words for the list below, no entity or attribute yet: nothing to say about it)
          setStatus(input, typed && !searching ? (data.rows || {})[input.name] : null);
        });
        setTrip(data.trip);
        if (checking) { checking = null; check(); }
      })
      .catch(function () { busy = false; });
  }

  function later() { clearTimeout(typing); typing = setTimeout(check, 450); }
  function settle() { clearTimeout(settling); settling = setTimeout(check, 450); }  // (a timer of its own: a word that is being typed keeps its own)

  // ---- the list of entities to choose from
  function close() {
    var was = active;
    panel.hidden = true; active = null;
    if (was && isAttr(was)) { settle(); }  // (what was not said about a row while its attribute was typed comes back)
  }

  function open(input) {
    active = input;
    var holder = input.closest(".hb-fld");
    if (holder && panel.previousElementSibling !== holder) { holder.insertAdjacentElement("afterend", panel); }
    panel.hidden = false;
    ask();
  }

  function ask() {
    if (!active) { return; }
    var mine = ++asking, attr = isAttr(active), typed = active.value.trim(), url;
    if (attr) {
      var entity = entityOf(active);
      url = attributesUrl + "?entity=" + encodeURIComponent(entity ? entity.value.trim() : "") + "&q=" + encodeURIComponent(typed);
    } else {
      url = entitiesUrl + "?slot=" + encodeURIComponent(active.getAttribute("data-slot")) + "&q=" + encodeURIComponent(typed) + "&all=" + (showAll ? 1 : 0);
    }
    fetch(url, { credentials: "same-origin", headers: { "Accept": "application/json" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (mine !== asking || !data) { return; }
        draw(attr ? { entities: data.attributes, ha: data.ha } : data, attr, typed);  // (the attributes are listed like entities: the name, what it says now)
        if (attr) { settle(); }  // (a name that is typed in full is in the list now)
      })
      .catch(function () { /* the list stays as it is */ });
  }

  function draw(data, attr, typed) {
    panel.textContent = "";
    var list = el("div", "hb-list-opts");
    (data.entities || []).forEach(function (e) {
      var b = el("button", "hb-opt");
      b.type = "button"; b.setAttribute("role", "option"); b.setAttribute("data-id", e.id);
      var names = el("span", "hb-on");
      names.appendChild(el("b", "", e.name || e.id));
      if (e.name) { names.appendChild(el("small", "", e.id)); }
      var where = [e.device, e.area].filter(function (x, i, all) { return x && all.indexOf(x) === i; }).join(" · ");
      if (where) { names.appendChild(el("small", "hb-ctx", where)); }  // the device and the area, as Home Assistant shows them
      b.appendChild(names);
      b.appendChild(el("i", "", (e.state + (e.unit ? " " + e.unit : "")).trim()));
      list.appendChild(b);
    });
    if (!(data.entities || []).length) { list.appendChild(el("p", "hint hb-none", data.ha === false ? T.noha : (attr && !typed ? T.noattr : T.none))); }
    panel.appendChild(list);
    if (attr) { return; }  // (every attribute of the entity is in the list: there is no "all" to show)
    var foot = el("label", "check hb-all");
    var box = document.createElement("input");
    box.type = "checkbox"; box.checked = showAll;
    box.addEventListener("change", function () { showAll = box.checked; ask(); if (active) { active.focus(); } });
    foot.appendChild(box);
    foot.appendChild(el("span", "", T.all));
    panel.appendChild(foot);
  }

  panel.addEventListener("mousedown", function (e) { e.preventDefault(); });  // choosing must not take the focus from the field first
  panel.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest(".hb-opt");
    if (!b || !active) { return; }
    var input = active;
    input.value = b.getAttribute("data-id");
    if (!isAttr(input)) { syncOptions(input); }
    close();
    clearTimeout(settling);  // (the check below says it already)
    input.dispatchEvent(new Event("change", { bubbles: true }));
    check();
  });

  form.addEventListener("focusin", function (e) { if (e.target.matches && e.target.matches(PICKABLE) && active !== e.target) { open(e.target); } });
  form.addEventListener("input", function (e) {
    if (!e.target.matches || !e.target.matches(PICKABLE)) { return; }
    if (!isAttr(e.target)) { syncOptions(e.target); }
    if (active !== e.target) { open(e.target); } else { clearTimeout(typing); typing = setTimeout(function () { ask(); check(); }, 250); }
  });
  form.addEventListener("change", function (e) { if (!panel.contains(e.target)) { later(); } });
  form.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && active) { close(); }
    if (e.key === "Enter" && e.target.matches && e.target.matches(PICKABLE + ", .hb-n")) { e.preventDefault(); }  // Enter picks nothing and does not save by accident
    if (e.key === "ArrowDown" && active && e.target === active) { var first = panel.querySelector(".hb-opt"); if (first) { e.preventDefault(); first.focus(); } }
  });
  panel.addEventListener("keydown", function (e) {
    var cur = document.activeElement;
    if (!cur || !cur.classList.contains("hb-opt")) { return; }
    if (e.key === "ArrowDown" && cur.nextElementSibling) { e.preventDefault(); cur.nextElementSibling.focus(); }
    if (e.key === "ArrowUp") { e.preventDefault(); if (cur.previousElementSibling) { cur.previousElementSibling.focus(); } else if (active) { active.focus(); } }
  });
  form.addEventListener("click", function (e) {
    var pick = e.target.closest && e.target.closest("[data-hb-pick]");
    if (pick) {  // the button opens the list, or closes it when it is open (the focus alone may open it first: look before)
      var input = pick.closest(".hb-fld").querySelector(PICKABLE), wasOpen = active === input;
      input.focus();
      if (wasOpen) { close(); } else if (active !== input) { open(input); }
      return;
    }
    var add = e.target.closest && e.target.closest("[data-hb-add]");
    if (add) { addRow(add.closest(".hb-in").querySelector("[data-hb-list]")); return; }
    var del = e.target.closest && e.target.closest("[data-hb-del]");
    if (del) { var row = del.closest("[data-hb-lrow]"); if (active && row.contains(active)) { close(); } row.remove(); check(); }
  });
  document.addEventListener("click", function (e) { if (active && !form.contains(e.target)) { close(); } });
  document.addEventListener("focusin", function (e) { if (active && !form.contains(e.target)) { close(); } });

  // ---- a row more in a list (doors, windows, lights, warnings)
  function addRow(list) {
    if (!list) { return; }
    var next = parseInt(list.getAttribute("data-next"), 10) || 0, max = parseInt(list.getAttribute("data-max"), 10) || 16;
    if (list.querySelectorAll("[data-hb-lrow]").length >= max) { return; }
    var tpl = list.querySelector("template[data-hb-tpl]");
    var holder = document.createElement("div");
    holder.innerHTML = tpl.innerHTML.replace(/\.#\./g, "." + next + ".").replace(/\.#"/g, "." + next + '"');
    var row = holder.firstElementChild;
    list.insertBefore(row, tpl);
    list.setAttribute("data-next", String(next + 1));
    var name = row.querySelector(".hb-n");
    if (name) { name.focus(); }
  }

  // ---- the page saves by itself: after a switch or a chosen sensor what is finished is saved (the app says which interfaces changed); a row that is
  // not finished (no sensor yet, a sensor that does not exist) is left alone and says nothing. *Save* stays for everything else (the interval).
  var autoTimer = null, saving = false, again = false;
  function saved(keys) {
    keys.forEach(function (key) {
      var row = form.querySelector('[data-hb-slot="' + key + '"]');
      if (!row) { return; }
      Array.prototype.forEach.call(row.querySelectorAll("input"), function (input) {  // (the saved state is the page now: the line about the trips follows it)
        if (input.type === "checkbox") { input.defaultChecked = input.checked; } else { input.defaultValue = input.value; }
      });
      var word = row.querySelector("[data-hb-saved]");
      if (!word) { return; }
      word.textContent = T.saved;
      clearTimeout(word._gone);
      word._gone = setTimeout(function () { word.textContent = ""; }, 2500);
    });
    setTrip(null);
    settle();
  }
  function autosave() {
    if (saving) { again = true; return; }
    saving = true;
    var body = new URLSearchParams(new FormData(form));
    body.set("auto", "1");
    fetch(form.getAttribute("action"), { method: "POST", body: body, credentials: "same-origin", headers: { "Accept": "application/json", "X-Requested-With": "fetch" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        saving = false;
        if (data && data.saved && data.saved.length) { saved(data.saved); }
        if (again) { again = false; autosave(); }
      })
      .catch(function () { saving = false; });
  }
  form.addEventListener("change", function (e) {
    var t = e.target;
    if (!t.closest || panel.contains(t) || !t.closest("[data-hb-slot]")) { return; }  // (the interval and the list's own box are not an interface)
    clearTimeout(autoTimer);
    autoTimer = setTimeout(autosave, 300);
  });

  check();
  // ---- the switch of an interface: switched on, the page asks for the sensor (the list of entities opens in its field)
  form.addEventListener("change", function (e) {
    var sw = e.target.closest && e.target.closest("[data-hb-on]");
    if (!sw || !sw.checked) { return; }
    var row = sw.closest("[data-hb-slot]");
    var field = row && row.querySelector("[data-hb-entity]");
    if (field) { setTimeout(function () { field.focus(); }, 0); }
  });

  setInterval(function () { if (!document.hidden) { check(); } }, 15000);  // the car moves on: the lines say what Home Assistant says now
})();
