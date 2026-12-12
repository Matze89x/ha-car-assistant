/* The preview of the plugin workshop of the manual: it draws the settings page of a plugin.json with the SAME markup and the SAME style sheets as the app
   (docs/assets/workshop/ is a copy of the app's own files, made by tools/sync_workshop_assets.py). The markup below follows templates/_addon_fields.html of
   the app line by line; tests/test_workshop_page.py draws every example in a browser and compares the page with what the app draws.
   The page of the manual sends {m: the manifest, lang} with postMessage; this file answers with its height. */
(function () {
  "use strict";
  var T = {
    en: { yes: "Yes", no: "No", general: "General", add: "Add", copy: "Copy", own: "Own rows", name: "Name", use: "Use {name}", hint: "Show the hint", sort: "Drag to sort (the arrow keys work too)", count: "The app would accept this package: {n} settings.", off: "Off" },
    de: { yes: "Ja", no: "Nein", general: "Allgemein", add: "Hinzufügen", copy: "Kopieren", own: "Eigene Zeilen", name: "Name", use: "{name} nutzen", hint: "Hinweis anzeigen", sort: "Zum Sortieren ziehen (auch mit den Pfeiltasten)", count: "Die App würde dieses Paket annehmen: {n} Einstellungen.", off: "Aus" }
  };
  var lang = "en", icons = {};

  function t(k, o) { var s = (T[lang] || T.en)[k] || T.en[k] || k; Object.keys(o || {}).forEach(function (x) { s = s.replace("{" + x + "}", o[x]); }); return s; }
  function e(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;"); }
  function icon(name, size) { size = size || 18; return '<svg class="ico" width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="' + e(icons[name] || "") + '"/></svg>'; }
  function has(o, k) { return o && Object.prototype.hasOwnProperty.call(o, k); }
  function str(v) { return v == null ? "" : typeof v === "boolean" ? (v ? "1" : "0") : String(v); }

  function switchRow(name, label, on) {
    return '<label class="nm-row sw-row"><span class="nm-t">' + e(label) + '</span><span class="nm-state"><i class="y">' + t("yes") + '</i><i class="n">' + t("no") + '</i></span><span class="switch"><input type="checkbox" name="' + e(name) + '" value="1"' + (on ? " checked" : "") + "><span></span></span></label>";
  }
  function opts(f) { return (f.options || []).map(function (o) { return typeof o === "object" ? o : { value: String(o), label: String(o) }; }); }
  function showif(f) {
    var c = f.show_if;
    if (c && c.key !== undefined && c.equals !== undefined) { return 'data-showif-key="' + e(c.key) + '" data-showif-eq="' + e(c.equals) + '"'; }
    if (c) { return 'data-showif-key="" data-showif-eq="" data-showif="' + e(JSON.stringify(c)) + '"'; }
    return 'data-showif-key="" data-showif-eq=""';
  }

  function itField(base, fd, val) {
    if (fd.type === "value") { return '<p class="it-ro">' + (fd.label ? '<span class="it-rl">' + e(fd.label) + "</span> " : "") + '<b class="it-rv">' + e(val || "–") + "</b></p>"; }
    var h = '<label class="it-f">' + e(fd.label || "");
    if (fd.type === "select") {
      h += '<select name="' + e(base + fd.key) + '">' + (!fd.required && !has(fd, "default") ? '<option value="">–</option>' : "") + opts(fd).map(function (o) { return '<option value="' + e(o.value) + '"' + (val === o.value ? " selected" : "") + ">" + e(o.label) + "</option>"; }).join("") + "</select>";
    } else {
      h += '<span class="inp-unit"><input type="' + (fd.type === "number" ? "number" : "text") + '" name="' + e(base + fd.key) + '" value="' + e(val) + '" autocomplete="off" placeholder="' + e(fd.placeholder || "") + '"';
      if (fd.type === "number") { h += ' step="' + (has(fd, "step") ? e(fd.step) : "any") + '"' + (has(fd, "min") ? ' min="' + e(fd.min) + '"' : "") + (has(fd, "max") ? ' max="' + e(fd.max) + '"' : ""); } else { h += ' maxlength="' + e(fd.max_length || "") + '"'; }
      h += ">" + (fd.unit ? '<span class="unit">' + e(fd.unit) + "</span>" : "") + "</span>";
    }
    return h + "</label>";
  }
  function itRow(key, r) {
    var h = '<div class="it-row sub-card" data-it-row><div class="it-top"><span class="it-h"><b>' + e(r.label) + '</b></span><label class="it-sw"><span class="nm-state"><i class="y">' + t("yes") + '</i><i class="n">' + t("no") + '</i></span><span class="switch"><input type="checkbox" name="' + e(key + "__" + r.id + "__on") + '" value="1"' + (r.on ? " checked" : "") + ' aria-label="' + e(t("use", { name: r.label })) + '"><span></span></span></label></div>';
    if (r.help) { h += '<p class="it-help">' + e(r.help) + "</p>"; }
    if ((r.fields || []).length) { h += '<div class="it-in">' + r.fields.map(function (fd) { return itField(key + "__" + r.id + "__", fd, has(fd, "default") ? str(fd.default) : ""); }).join("") + "</div>"; }
    return h + "</div>";
  }
  function itemsField(f) {
    var h = '<fieldset class="set-group it-set" data-items="' + e(f.key) + '"><legend>' + e(f.label) + "</legend>", groups = [], by = {};
    (f.catalog || []).forEach(function (c) { var g = c.group || ""; if (!by[g]) { by[g] = { name: g, rows: [] }; groups.push(by[g]); } by[g].rows.push(c); });
    groups.forEach(function (g) {
      h += (g.name ? '<h4 class="it-grp">' + e(g.name) + "</h4>" : "") + '<div class="it-rows">' + g.rows.map(function (c) { return itRow(f.key, { id: c.id, label: c.label, help: c.help, on: c.default === true, fields: c.fields }); }).join("") + "</div>";
    });
    if (f.custom) {
      h += '<div class="it-custom" data-it-custom><h4 class="it-grp">' + e(f.custom.label || t("own")) + '</h4><div class="it-rows" data-it-list></div><button type="button" class="small it-add">' + icon("plus", 16) + "<span>" + t("add") + "</span></button></div>";
    }
    return h + "</fieldset>";
  }

  function field(f, val, shown) {
    var ty = f.type, h;
    if (ty === "tab" || ty === "group") { return ""; }
    if (ty === "section") { return '<div class="set-sec wide" ' + showif(f) + "><h3>" + (f.icon ? icon(f.icon, 18) + " " : "") + e(f.label) + "</h3>" + (f.help ? '<p class="hint">' + icon("info", 14) + " " + e(f.help) + "</p>" : "") + "</div>"; }
    if (ty === "info") { return '<p class="hint set-info" ' + showif(f) + ">" + icon("info", 14) + " " + (f.label ? "<b>" + e(f.label) + "</b> " : "") + e(f.help) + "</p>"; }
    if (ty === "value") {
      var lv = "";
      ["ok", "warn", "bad"].forEach(function (k) { if (((f.state || {})[k] || []).indexOf(val) >= 0) { lv = k; } });
      var line = '<span class="av-l">' + e(f.label) + '</span><b class="av-v">' + (f.copy && val ? '<button type="button" class="small av-copy">' + icon("content-copy", 14) + "<span>" + t("copy") + "</span></button>" : "") + (lv ? '<i class="av-dot ' + lv + '" aria-hidden="true"></i>' : "") + e(val || "–") + "</b>";
      return f.help ? '<details class="addon-field addon-value av-fold" ' + showif(f) + '><summary class="av-row">' + line + icon("chevron-down", 16) + '</summary><p class="addon-help">' + e(f.help) + "</p></details>" : '<div class="addon-field addon-value" ' + showif(f) + '><div class="av-row">' + line + "</div></div>";
    }
    var wide = f.wide || ["list", "textarea", "multiselect", "items"].indexOf(ty) >= 0;
    h = '<div class="addon-field' + (wide ? " wide" : "") + '" ' + showif(f) + ">";
    var picked = val ? val.split(",") : [];
    if (ty === "bool") { h += switchRow(f.key, f.label, val === "1"); }
    else if ((ty === "select" || ty === "radio") && f.style === "segmented") { h += '<fieldset class="set-group"><legend>' + e(f.label) + '</legend><div class="seg-set">' + opts(f).map(function (o) { return '<label><input type="radio" name="' + e(f.key) + '" value="' + e(o.value) + '"' + (val === o.value ? " checked" : "") + "><span>" + e(o.label) + "</span></label>"; }).join("") + "</div></fieldset>"; }
    else if (ty === "select") { h += "<label>" + e(f.label) + '<select name="' + e(f.key) + '">' + opts(f).map(function (o) { return '<option value="' + e(o.value) + '"' + (val === o.value ? " selected" : "") + ">" + e(o.label) + "</option>"; }).join("") + "</select></label>"; }
    else if (ty === "radio") { h += '<fieldset class="set-group"><legend>' + e(f.label) + "</legend>" + opts(f).map(function (o) { return '<label class="check"><input type="radio" name="' + e(f.key) + '" value="' + e(o.value) + '"' + (val === o.value ? " checked" : "") + "> <span>" + e(o.label) + "</span></label>"; }).join("") + "</fieldset>"; }
    else if (ty === "items") { h += itemsField(f); }
    else if (ty === "multiselect" && f.style === "chips") { h += '<fieldset class="set-group"><legend>' + e(f.label) + '</legend><div class="chips-set">' + opts(f).map(function (o) { return '<label><input type="checkbox" name="' + e(f.key + "__" + o.value) + '" value="1"' + (picked.indexOf(o.value) >= 0 ? " checked" : "") + "><span>" + e(o.label) + "</span></label>"; }).join("") + "</div></fieldset>"; }
    else if (ty === "multiselect") { h += '<fieldset class="set-group ms-grid"><legend>' + e(f.label) + "</legend>" + opts(f).map(function (o) { return switchRow(f.key + "__" + o.value, o.label, picked.indexOf(o.value) >= 0); }).join("") + "</fieldset>"; }
    else if (ty === "list") { h += '<fieldset class="set-group"><legend>' + e(f.label) + '</legend><div class="lf-row" data-sort-item><button type="button" class="grip" aria-label="' + e(t("sort")) + '" title="' + e(t("sort")) + '">' + icon("drag-vertical", 20) + '</button><input type="text" name="' + e(f.key) + '" autocomplete="off"></div><button type="button" class="small lf-add">' + icon("plus", 16) + "<span>" + t("add") + "</span></button></fieldset>"; }
    else if (ty === "slider") { var sv = val || f.min; h += "<label>" + e(f.label) + '<span class="sl-row"><input type="range" name="' + e(f.key) + '" value="' + e(sv) + '" min="' + e(f.min) + '" max="' + e(f.max) + '" step="' + (has(f, "step") ? e(f.step) : 1) + '" data-slider><output class="sl-val">' + e(sv) + (f.unit ? " " + e(f.unit) : "") + "</output></span></label>"; }
    else if (ty === "textarea") { h += "<label>" + e(f.label) + '<textarea name="' + e(f.key) + '" rows="' + (f.rows || 4) + '" maxlength="1000" placeholder="' + e(f.placeholder || "") + '">' + e(val) + "</textarea></label>"; }
    else if (ty === "color") { h += "<label>" + e(f.label) + '<input type="color" name="' + e(f.key) + '" value="' + e(val || "#000000") + '"></label>'; }
    else {
      var it = { password: "password", number: "number", url: "url", email: "email", time: "time", date: "date" }[ty] || "text";
      h += "<label>" + e(f.label) + '<span class="inp-unit"><input type="' + it + '" name="' + e(f.key) + '" value="' + e(ty === "password" ? "" : val) + '" maxlength="200" autocomplete="off" placeholder="' + e(ty === "password" ? (val ? "••••••" : f.placeholder || "") : f.placeholder || "") + '"';
      if (ty === "number") { h += ' step="' + (has(f, "step") ? e(f.step) : "any") + '"' + (has(f, "min") ? ' min="' + e(f.min) + '"' : "") + (has(f, "max") ? ' max="' + e(f.max) + '"' : ""); }
      h += (f.required && ty !== "password" ? " required" : "") + ">" + (f.unit ? '<span class="unit">' + e(f.unit) + "</span>" : "") + "</span></label>";
    }
    if (f.help && f.help_fold) { h += '<details class="addon-hfold"><summary aria-label="' + e(t("hint")) + '">' + icon("help-circle-outline", 16) + '</summary><p class="addon-help addon-fhelp">' + e(f.help) + "</p></details>"; }
    else if (f.help) { h += '<p class="addon-help addon-fhelp">' + e(f.help) + "</p>"; }
    return h + "</div>";
  }

  function fields(list, shown) {
    var h = "", sw = false, av = false, grp = false;
    list.forEach(function (f) {
      if (f.type === "bool" && !sw) { h += '<div class="set-swgrid">'; sw = true; } else if (f.type !== "bool" && sw) { h += "</div>"; sw = false; }
      if (f.type === "value" && !av) { h += '<div class="av-list">'; av = true; } else if (f.type !== "value" && av) { h += "</div>"; av = false; }
      if ((f.type === "group" || f.type === "section") && grp) { h += "</div></details>"; grp = false; }
      if (f.type === "group") { h += '<details class="set-fold wide"' + (f.open ? " open" : "") + " " + showif(f) + ">" + "<summary>" + (f.icon ? icon(f.icon, 18) : "") + "<span>" + e(f.label) + "</span>" + icon("chevron-down", 16) + "</summary>" + (f.help ? '<p class="hint">' + icon("info", 14) + " " + e(f.help) + "</p>" : "") + '<div class="set-fold-body">'; grp = true; }
      h += field(f, shown[f.key] === undefined ? "" : shown[f.key], shown);
    });
    return h + (av ? "</div>" : "") + (sw ? "</div>" : "") + (grp ? "</div></details>" : "");
  }

  function tabs(list) { // addons.settings_tabs: every setting belongs to the tab before it; what comes first is the tab General
    var groups = [], lead = [];
    list.forEach(function (f) {
      if (f.type === "tab") { groups.push({ id: f.id, label: f.label, icon: f.icon || "", fields: [], columns: f.cols || 1, help: f.help || "" }); }
      else if (groups.length) { groups[groups.length - 1].fields.push(f); } else { lead.push(f); }
    });
    if (!groups.length) { return []; }
    if (lead.length) { var ids = groups.map(function (g) { return g.id; }); groups.unshift({ id: ids.indexOf("general") < 0 ? "general" : "_general", label: "", icon: "", fields: lead, columns: 1, help: "" }); }
    return groups.length < 2 ? [] : groups;
  }

  function localised(m) { // the texts in the language of the page (l10n), like the real page does it
    var out = (m.settings || []).map(function (f) {
      var own = ((f.l10n || {})[lang]) || {}, g = {};
      Object.keys(f).forEach(function (k) { g[k] = f[k]; });
      ["label", "help", "placeholder"].forEach(function (k) { if (own[k]) { g[k] = own[k]; } });
      if (g.options) { g.options = opts(g).map(function (o) { var ol = ((o.l10n || {})[lang]) || {}; return { value: o.value, label: ol.label || o.label }; }); }
      return g;
    });
    var r = {}; Object.keys(m).forEach(function (k) { r[k] = m[k]; }); r.settings = out; return r;
  }

  function render(m) {
    m = localised(m);
    var shown = {}, n = 0;
    m.settings.forEach(function (f) { if (f.key && has(f, "default")) { shown[f.key] = str(f.default); } if (["tab", "group", "section", "info"].indexOf(f.type) < 0) { n++; } });
    var h = '<p class="ws-name"><b>' + e(m.name) + "</b>" + (m.version ? ' <span class="muted">' + e(m.version) + "</span>" : "") + "</p>";
    if (m.description) { h += '<p class="hint">' + icon("info", 14) + " " + e(m.description) + "</p>"; }
    var tb = tabs(m.settings);
    if (tb.length) {
      h += '<nav class="seg-tabs" data-ws-tabs>' + tb.map(function (g, i) { return '<a href="#ws-' + e(g.id) + '" data-tab="' + e(g.id) + '" class="' + (i ? "" : "on") + '">' + (g.icon ? icon(g.icon, 18) : "") + "<span>" + e(g.label || t("general")) + "</span></a>"; }).join("") + "</nav>";
      h += '<div class="addon-fields set-form">' + tb.map(function (g, i) { return '<div class="set-panel' + (g.columns === 2 ? " set-cols" : "") + '" data-ws-panel="' + e(g.id) + '"' + (i ? " hidden" : "") + ">" + (g.help ? '<div class="notice info">' + icon("info") + "<span>" + e(g.help) + "</span></div>" : "") + fields(g.fields, shown) + "</div>"; }).join("") + "</div>";
    } else { h += '<div class="addon-fields set-form">' + fields(m.settings, shown) + "</div>"; }
    return h + '<p class="hint ws-count">' + icon("info", 14) + " " + e(t("count", { n: n })) + "</p>";
  }

  function draw(msg) {
    lang = msg.lang === "de" ? "de" : "en";
    var out = document.getElementById("out");
    out.innerHTML = render(msg.m);
    var nav = out.querySelector("[data-ws-tabs]");
    if (nav) {
      nav.addEventListener("click", function (ev) {
        var a = ev.target.closest("a[data-tab]");
        if (!a) { return; }
        ev.preventDefault();
        Array.prototype.forEach.call(nav.querySelectorAll("a"), function (x) { x.classList.toggle("on", x === a); });
        Array.prototype.forEach.call(out.querySelectorAll("[data-ws-panel]"), function (p) { p.hidden = p.getAttribute("data-ws-panel") !== a.getAttribute("data-tab"); });
        tell();
      });
    }
    tell();
  }
  function tell() { parent.postMessage({ ws: "height", h: Math.ceil(document.documentElement.getBoundingClientRect().height) }, "*"); }

  var last = null;
  window.addEventListener("message", function (ev) { if (ev.data && ev.data.ws === "draw") { last = ev.data; if (Object.keys(icons).length) { draw(last); } } });
  window.render = render; // for the test that compares it with the app
  window.setLang = function (l) { lang = l; };
  fetch("../assets/workshop/icons.json").then(function (r) { return r.json(); }).then(function (j) { icons = j; window.icons = j; if (last) { draw(last); } parent.postMessage({ ws: "ready" }, "*"); });
})();
