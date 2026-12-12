/* The plugin workshop of the manual (docs/plugin-workshop.md): an editor to put the settings of a plugin together - with the buttons and fields below, or in the code -
   and, beside it, the preview that draws the page exactly as the app does (docs/workshop/preview.html is the app's own look). Nothing is sent anywhere: it all runs in
   this page. The check here is a short one (what would make the app refuse the package at the first look); the app checks more. */
(function () {
  "use strict";
  var root = null;

  var TXT = {
    en: {
      examples: "Start from an example", clear: "Empty", e_minimal: "Minimal", e_tabs: "Tabs", e_items: "Rows", e_status: "Status lines",
      plugin: "The plugin", id: "ID", name: "Name", version: "Version", description: "Description", settings: "The settings", add: "Add", code: "The code",
      code_hint: "This is the text of the plugin.json. Change it here and the fields above follow, or the other way round.", preview: "The preview",
      up: "Up", down: "Down", del: "Remove", more: "More", type: "Type", key: "Key", label: "Label", help: "Help text", def: "Start value", placeholder: "Placeholder",
      unit: "Unit", min: "Smallest", max: "Largest", step: "Step", options: "Choices (one per line: value = name)", tab_id: "ID of the tab", icon: "Icon", open: "Open at the start",
      empty: "No settings yet. Add the first one with a button above.", items_note: "A catalogue of rows is edited in the code below; here it can only be moved or removed.",
      ok: "The first check is fine.", copy: "Copy the code", copied: "Copied",
      t_text: "Text", t_password: "Password", t_number: "Number", t_url: "Web address", t_email: "E-mail", t_textarea: "Long text", t_bool: "Switch", t_select: "Choice",
      t_radio: "Radio buttons", t_multiselect: "Several choices", t_slider: "Slider", t_color: "Colour", t_time: "Time", t_date: "Date", t_value: "Status line", t_info: "Note",
      t_section: "Heading", t_group: "Fold group", t_tab: "Tab", t_items: "Rows",
      e_json: "The text is not valid: {d}", e_obj: "The text must be one object { ... }.", e_id: "The package needs an id of small letters, digits and dashes.", e_name: "The package needs a name.",
      e_version: "The package needs a version, for example 1.0.0.", e_type: "Setting {n}: the type \"{t}\" does not exist.", e_key: "Setting {n}: it needs a key of letters, digits and underscores.",
      e_dup: "Setting {n}: the key \"{k}\" is used twice.", e_opts: "Setting {n}: a choice needs at least one option.", e_tab: "Setting {n}: a tab needs an id."
    },
    de: {
      examples: "Mit einem Beispiel anfangen", clear: "Leer", e_minimal: "Minimal", e_tabs: "Tabs", e_items: "Zeilen", e_status: "Statuszeilen",
      plugin: "Das Plugin", id: "ID", name: "Name", version: "Version", description: "Beschreibung", settings: "Die Einstellungen", add: "Hinzufügen", code: "Der Code",
      code_hint: "Das ist der Text der plugin.json. Ändere ihn hier, dann folgen die Felder oben - oder umgekehrt.", preview: "Die Vorschau",
      up: "Nach oben", down: "Nach unten", del: "Entfernen", more: "Mehr", type: "Art", key: "Schlüssel", label: "Beschriftung", help: "Hilfetext", def: "Startwert", placeholder: "Platzhalter",
      unit: "Einheit", min: "Kleinster", max: "Größter", step: "Schritt", options: "Auswahl (eine pro Zeile: Wert = Name)", tab_id: "ID des Tabs", icon: "Symbol", open: "Am Anfang offen",
      empty: "Noch keine Einstellung. Füge die erste mit einem Knopf oben hinzu.", items_note: "Einen Katalog von Zeilen bearbeitest du im Code unten; hier kann er nur verschoben oder entfernt werden.",
      ok: "Die erste Prüfung ist in Ordnung.", copy: "Code kopieren", copied: "Kopiert",
      t_text: "Text", t_password: "Passwort", t_number: "Zahl", t_url: "Web-Adresse", t_email: "E-Mail", t_textarea: "Langer Text", t_bool: "Schalter", t_select: "Auswahl",
      t_radio: "Auswahlknöpfe", t_multiselect: "Mehrfachauswahl", t_slider: "Schieberegler", t_color: "Farbe", t_time: "Uhrzeit", t_date: "Datum", t_value: "Statuszeile", t_info: "Hinweis",
      t_section: "Überschrift", t_group: "Faltgruppe", t_tab: "Tab", t_items: "Zeilen",
      e_json: "Der Text ist nicht gültig: {d}", e_obj: "Der Text muss ein Objekt { ... } sein.", e_id: "Das Paket braucht eine ID aus kleinen Buchstaben, Ziffern und Strichen.", e_name: "Das Paket braucht einen Namen.",
      e_version: "Das Paket braucht eine Version, zum Beispiel 1.0.0.", e_type: "Einstellung {n}: die Art \"{t}\" gibt es nicht.", e_key: "Einstellung {n}: sie braucht einen Schlüssel aus Buchstaben, Ziffern und Unterstrichen.",
      e_dup: "Einstellung {n}: der Schlüssel \"{k}\" kommt doppelt vor.", e_opts: "Einstellung {n}: eine Auswahl braucht mindestens eine Option.", e_tab: "Einstellung {n}: ein Tab braucht eine ID."
    }
  };
  var lang = (document.documentElement.lang || "en").slice(0, 2) === "de" ? "de" : "en";
  function t(k, o) { var s = TXT[lang][k] || TXT.en[k] || k; Object.keys(o || {}).forEach(function (x) { s = s.replace("{" + x + "}", o[x]); }); return s; }

  var EXAMPLES = {
    minimal: { id: "my-plugin", kind: "plugin", name: "My plugin", version: "1.0.0", description: "Shows the smallest page of settings.", settings: [
      { key: "name", type: "text", label: "Name", placeholder: "Garage", help: "A text the person types." },
      { key: "interval", type: "number", label: "Every ... minutes", default: 15, min: 1, max: 120 },
      { key: "mode", type: "select", label: "Mode", default: "a", options: [{ value: "a", label: "A" }, { value: "b", label: "B" }] },
      { key: "notify", type: "bool", label: "Tell me about changes", default: true }] },
    tabs: { id: "my-tabs", kind: "plugin", name: "Settings in tabs", version: "1.0.0", description: "What comes before the first tab is the tab General; then a tab with a heading and a fold group.", settings: [
      { key: "user", type: "text", label: "User name" }, { key: "pass", type: "password", label: "Password" },
      { type: "section", key: "sec_net", label: "Connection", help: "A heading with a short note." },
      { key: "host", type: "text", label: "Address", placeholder: "https://example.com" },
      { type: "tab", id: "more", label: "More", icon: "wrench" },
      { type: "group", key: "grp_adv", label: "Advanced" },
      { key: "timeout", type: "number", label: "Timeout (s)", default: 10, min: 1, max: 60 }, { key: "debug", type: "bool", label: "Keep a log" }] },
    items: { id: "my-items", kind: "plugin", name: "A catalogue of rows", version: "1.0.0", description: "One window per row: No / Yes, and the fields only while it says Yes.", settings: [
      { key: "queries", type: "items", label: "Readings", catalog: [
        { id: "alpha", label: "Alpha", group: "First", help: "What it is.", default: true, fields: [
          { key: "address", type: "text", label: "Address", required: true, max_length: 40 },
          { key: "factor", type: "number", label: "Factor", min: 0, max: 100, step: 0.1, default: 1 }] },
        { id: "beta", label: "Beta", group: "Second", fields: [{ key: "mode", type: "select", label: "Mode", options: [{ value: "a", label: "A" }, { value: "b", label: "B" }] }] }],
        custom: { label: "Own rows", max_rows: 5, fields: [{ key: "address", type: "text", label: "Address", required: true }] } }] },
    status: { id: "my-status", kind: "plugin", name: "Status lines", version: "1.0.0", description: "Lines the service fills in, and a note.", settings: [
      { type: "info", key: "note", label: "Good to know", help: "A line of text between the settings." },
      { key: "state", type: "value", label: "Connection", default: "waiting", state: { ok: ["connected"], warn: ["waiting"], bad: ["failed"] } },
      { key: "last", type: "value", label: "Last reading", default: "-" },
      { key: "on", type: "bool", label: "Read every hour", default: true }] }
  };

  var KNOWN = ["text", "password", "number", "url", "email", "textarea", "bool", "select", "radio", "multiselect", "slider", "color", "time", "date", "value", "info", "section", "group", "tab", "items"];
  var ADDABLE = ["text", "number", "bool", "select", "textarea", "password", "slider", "value", "info", "section", "group", "tab"];
  var WITH_OPTIONS = ["select", "radio", "multiselect"];
  var man = null, timer = 0, frame = null, ready = false, h = null;

  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) { n.className = cls; } if (text !== undefined) { n.textContent = text; } return n; }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }

  function check(m) { // the short check: what makes the app refuse a package at the first look
    if (!m || typeof m !== "object" || Array.isArray(m)) { return t("e_obj"); }
    if (!/^[a-z0-9][a-z0-9-]{0,63}$/.test(m.id || "")) { return t("e_id"); }
    if (!m.name || typeof m.name !== "string") { return t("e_name"); }
    if (!m.version) { return t("e_version"); }
    var seen = {};
    var list = Array.isArray(m.settings) ? m.settings : [];
    for (var i = 0; i < list.length; i++) {
      var f = list[i], n = i + 1;
      if (!f || KNOWN.indexOf(f.type) < 0) { return t("e_type", { n: n, t: f && f.type }); }
      if (f.type === "tab") { if (!/^[a-z0-9_-]+$/i.test(f.id || "")) { return t("e_tab", { n: n }); } continue; }
      if (!/^[A-Za-z0-9_]{1,40}$/.test(f.key || "")) { return t("e_key", { n: n }); }
      if (seen[f.key]) { return t("e_dup", { n: n, k: f.key }); }
      seen[f.key] = true;
      if (WITH_OPTIONS.indexOf(f.type) >= 0 && !(Array.isArray(f.options) && f.options.length)) { return t("e_opts", { n: n }); }
    }
    return "";
  }

  /* ---- the page ---- */
  function build() {
    root.innerHTML = "";
    root.classList.add("wsb");
    var ex = el("div", "wsb-examples"); ex.appendChild(el("span", "wsb-lead", t("examples") + ":"));
    ["minimal", "tabs", "items", "status"].forEach(function (k) { var b = el("button", "wsb-btn", t("e_" + k)); b.type = "button"; b.addEventListener("click", function () { load(clone(EXAMPLES[k])); }); ex.appendChild(b); });
    var cb = el("button", "wsb-btn", t("clear")); cb.type = "button"; cb.addEventListener("click", function () { load({ id: "my-plugin", kind: "plugin", name: "My plugin", version: "1.0.0", description: "", settings: [] }); }); ex.appendChild(cb);
    root.appendChild(ex);

    var cols = el("div", "wsb-cols"); root.appendChild(cols);
    var left = el("div", "wsb-left"), right = el("div", "wsb-right"); cols.appendChild(left); cols.appendChild(right);

    var head = el("section", "wsb-box"); head.appendChild(el("h3", "", t("plugin")));
    [["id", "id"], ["name", "name"], ["version", "version"], ["description", "description"]].forEach(function (p) {
      var lab = el("label", "wsb-f"); lab.appendChild(el("span", "", t(p[0]))); var inp = el("input"); inp.type = "text"; inp.setAttribute("data-head", p[1]); lab.appendChild(inp); head.appendChild(lab);
    });
    left.appendChild(head);

    var sets = el("section", "wsb-box"); sets.appendChild(el("h3", "", t("settings")));
    var addbar = el("div", "wsb-add"); sets.appendChild(addbar);
    ADDABLE.forEach(function (ty) { var b = el("button", "wsb-btn", "+ " + t("t_" + ty)); b.type = "button"; b.addEventListener("click", function () { addSetting(ty); }); addbar.appendChild(b); });
    h = el("div", "wsb-rows"); sets.appendChild(h); left.appendChild(sets);

    var code = el("section", "wsb-box"); code.appendChild(el("h3", "", t("code"))); code.appendChild(el("p", "wsb-hint", t("code_hint")));
    var ta = el("textarea", "wsb-code"); ta.spellcheck = false; ta.setAttribute("data-code", "1"); code.appendChild(ta);
    var msg = el("p", "wsb-msg"); msg.setAttribute("data-msg", "1"); code.appendChild(msg);
    var cp = el("button", "wsb-btn", t("copy")); cp.type = "button"; cp.addEventListener("click", function () { if (navigator.clipboard) { navigator.clipboard.writeText(ta.value); cp.textContent = t("copied"); setTimeout(function () { cp.textContent = t("copy"); }, 1500); } }); code.appendChild(cp);
    left.appendChild(code);

    var pv = el("section", "wsb-box wsb-pv"); pv.appendChild(el("h3", "", t("preview")));
    frame = el("iframe", "wsb-frame"); frame.setAttribute("title", t("preview")); frame.src = "workshop/preview.html"; pv.appendChild(frame); right.appendChild(pv);

    head.addEventListener("input", function (ev) { var k = ev.target.getAttribute("data-head"); if (k) { man[k] = ev.target.value; if (!man[k] && k === "description") { delete man[k]; } changed(false); } });
    ta.addEventListener("input", function () { codeChanged(ta.value); });
    ta.addEventListener("keydown", function (ev) { if (ev.key !== "Tab" || ev.shiftKey || ev.ctrlKey || ev.metaKey) { return; } ev.preventDefault(); var s = ta.selectionStart; ta.value = ta.value.slice(0, s) + "  " + ta.value.slice(ta.selectionEnd); ta.selectionStart = ta.selectionEnd = s + 2; codeChanged(ta.value); });
    window.addEventListener("message", function (ev) {
      if (ev.source !== frame.contentWindow || !ev.data) { return; }
      if (ev.data.ws === "ready") { ready = true; send(); } else if (ev.data.ws === "height") { frame.style.height = Math.max(120, ev.data.h) + "px"; }
    });
  }

  /* ---- the rows of the settings ---- */
  function prop(row, f, i, key, label, kind) {
    var lab = el("label", "wsb-f"); lab.appendChild(el("span", "", label));
    var inp = kind === "area" ? el("textarea") : el("input");
    if (kind !== "area") { inp.type = kind === "num" ? "number" : kind === "check" ? "checkbox" : "text"; if (kind === "num") { inp.step = "any"; } }
    if (kind === "check") { inp.checked = f[key] === true; lab.className = "wsb-f wsb-chk"; inp.addEventListener("change", function () { if (inp.checked) { f[key] = true; } else { delete f[key]; } changed(false); }); lab.insertBefore(inp, lab.firstChild); return lab; }
    var cur = f[key];
    if (key === "options") { cur = (f.options || []).map(function (o) { return typeof o === "object" ? o.value + " = " + o.label : o + " = " + o; }).join("\n"); }
    inp.value = cur === undefined || cur === null ? "" : String(cur);
    inp.addEventListener("input", function () {
      var v = inp.value;
      if (key === "options") { var out = []; v.split("\n").forEach(function (line) { if (!line.trim()) { return; } var p = line.split("="); var val = p[0].trim(), name = p.length > 1 ? p.slice(1).join("=").trim() : val; if (val) { out.push({ value: val, label: name || val }); } }); f.options = out; }
      else if (v === "") { delete f[key]; }
      else if (kind === "num") { f[key] = Number(v); }
      else if (key === "default" && f.type === "number") { f[key] = Number(v); }
      else { f[key] = v; }
      changed(false);
    });
    lab.appendChild(inp); return lab;
  }
  function rowFor(f, i) {
    var row = el("div", "wsb-row"), top = el("div", "wsb-top");
    var kind = el("span", "wsb-kind", t("t_" + f.type)); top.appendChild(kind);
    var idk = f.type === "tab" ? "id" : "key";
    var key = prop(row, f, i, idk, f.type === "tab" ? t("tab_id") : t("key"), "text"); key.className += " wsb-grow"; top.appendChild(key);
    var lab = prop(row, f, i, "label", t("label"), "text"); lab.className += " wsb-grow"; top.appendChild(lab);
    var acts = el("span", "wsb-acts");
    [["up", "↑", -1], ["down", "↓", 1], ["del", "✕", 0]].forEach(function (a) { var b = el("button", "wsb-ico", a[1]); b.type = "button"; b.title = t(a[0]); b.setAttribute("aria-label", t(a[0])); b.addEventListener("click", function () { move(i, a[2]); }); acts.appendChild(b); });
    top.appendChild(acts); row.appendChild(top);
    if (f.type === "items") { row.appendChild(el("p", "wsb-hint", t("items_note"))); return row; }
    var more = el("details", "wsb-more"); more.appendChild(el("summary", "", t("more")));
    var grid = el("div", "wsb-grid"); more.appendChild(grid);
    var ty = el("label", "wsb-f"); ty.appendChild(el("span", "", t("type"))); var sel = el("select");
    KNOWN.filter(function (k) { return k !== "items"; }).forEach(function (k) { var o = el("option", "", t("t_" + k)); o.value = k; if (k === f.type) { o.selected = true; } sel.appendChild(o); });
    sel.addEventListener("change", function () { f.type = sel.value; if (f.type === "tab" && !f.id) { f.id = f.key || "tab"; } if (f.type !== "tab" && !f.key) { f.key = f.id || "setting"; } rebuildRows(); changed(false); });
    ty.appendChild(sel); grid.appendChild(ty);
    var T = f.type;
    if (T !== "tab") { /* a tab has no value */ }
    if (["text", "password", "number", "url", "email", "textarea", "slider", "value", "select", "radio", "multiselect", "color", "time", "date"].indexOf(T) >= 0 && T !== "multiselect") { grid.appendChild(prop(row, f, i, "default", t("def"), T === "number" || T === "slider" ? "num" : "text")); }
    if (T === "bool") { grid.appendChild(prop(row, f, i, "default", t("def"), "check")); }
    if (["text", "password", "number", "url", "email", "textarea"].indexOf(T) >= 0) { grid.appendChild(prop(row, f, i, "placeholder", t("placeholder"), "text")); }
    if (T === "number" || T === "slider") { ["min", "max", "step"].forEach(function (k) { grid.appendChild(prop(row, f, i, k, t(k), "num")); }); }
    if (T === "number" || T === "slider" || T === "text") { grid.appendChild(prop(row, f, i, "unit", t("unit"), "text")); }
    if (T === "tab" || T === "section" || T === "group") { grid.appendChild(prop(row, f, i, "icon", t("icon"), "text")); }
    if (T === "group") { grid.appendChild(prop(row, f, i, "open", t("open"), "check")); }
    if (WITH_OPTIONS.indexOf(T) >= 0) { var o = prop(row, f, i, "options", t("options"), "area"); o.className += " wsb-wide"; grid.appendChild(o); }
    var hp = prop(row, f, i, "help", t("help"), "area"); hp.className += " wsb-wide"; grid.appendChild(hp);
    row.appendChild(more); return row;
  }
  function rebuildRows() {
    h.innerHTML = "";
    var list = man.settings || [];
    if (!list.length) { h.appendChild(el("p", "wsb-hint", t("empty"))); return; }
    list.forEach(function (f, i) { h.appendChild(rowFor(f, i)); });
  }
  function addSetting(ty) {
    var n = (man.settings || []).length + 1, f = { type: ty };
    if (ty === "tab") { f.id = "tab" + n; f.label = "Tab " + n; } else { f.key = (ty === "section" || ty === "group" || ty === "info" ? ty + "_" : "setting_") + n; f.label = t("t_" + ty); }
    if (WITH_OPTIONS.indexOf(ty) >= 0) { f.options = [{ value: "a", label: "A" }, { value: "b", label: "B" }]; }
    if (ty === "slider") { f.min = 0; f.max = 100; }
    (man.settings = man.settings || []).push(f); rebuildRows(); changed(false);
  }
  function move(i, d) {
    var a = man.settings;
    if (d === 0) { a.splice(i, 1); } else { var j = i + d; if (j < 0 || j >= a.length) { return; } var x = a[i]; a[i] = a[j]; a[j] = x; }
    rebuildRows(); changed(false);
  }

  /* ---- keeping the three in step ---- */
  function fillHead() { ["id", "name", "version", "description"].forEach(function (k) { var i = root.querySelector('[data-head="' + k + '"]'); if (i) { i.value = man[k] === undefined ? "" : man[k]; } }); }
  function load(m) { man = m; fillHead(); rebuildRows(); changed(true); }
  function changed(fromCode) {
    if (!fromCode) { root.querySelector("[data-code]").value = JSON.stringify(man, null, 2); }
    window.clearTimeout(timer); timer = window.setTimeout(send, 150);
    var err = check(man), msg = root.querySelector("[data-msg]");
    msg.textContent = err || t("ok"); msg.className = "wsb-msg " + (err ? "bad" : "good");
  }
  function codeChanged(text) {
    var msg = root.querySelector("[data-msg]");
    var m;
    try { m = JSON.parse(text); } catch (e) { msg.textContent = t("e_json", { d: String(e.message).slice(0, 140) }); msg.className = "wsb-msg bad"; return; }
    man = m && typeof m === "object" ? m : {};
    if (!Array.isArray(man.settings)) { man.settings = man.settings === undefined ? [] : man.settings; }
    if (Array.isArray(man.settings)) { fillHead(); rebuildRows(); }
    changed(true);
  }
  function send() {
    if (!ready || !frame || !frame.contentWindow) { return; }
    var err = check(man);
    frame.contentWindow.postMessage({ ws: "draw", m: err ? lastGood : man, lang: lang }, "*");
    if (!err) { lastGood = clone(man); }
  }
  var lastGood = clone(EXAMPLES.minimal);

  function start() {
    root = document.querySelector("[data-workshop]");
    if (!root) { return; }
    build(); load(clone(EXAMPLES.minimal));
  }
  if (typeof document$ !== "undefined" && document$.subscribe) { document$.subscribe(start); } else if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", start); } else { start(); }
})();
