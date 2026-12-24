// The fields of a plugin's settings, set-up and raw data: the channel picker, the own rows of a list, the conversion with its examples and converter.
// Only these pages load it (app.js is on every page: what nobody needs there stays out of it).

// The list of Plugin API channels of an own row (items.py, select[data-pick]): the select stays in the form (it is what is saved, and the page works without
// this script); here it is hidden and a field with a list below it stands in its place - one heading per group, then ONE line per channel: its name, after it
// in small letters its own name (cut with "..." when the line is too long), at the right "open" or "occupied" ("connected" on the row that is chosen). An occupied
// channel (a disabled option) is dimmed and cannot be picked, and every channel says at the right whether it is open or occupied.
(function () {
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) { e.className = cls; } if (text) { e.textContent = text; } return e; }
  // Which channels the rows of this page take now: the picked ones (a row of the catalogue only while it says Yes) and the fixed one of a row that is on.
  // As the server counts: a field its row keeps out of sight holds nothing (its value is thrown away), nor does a setting a condition hides, nor a row
  // another plugin holds; a row or tab out of sight keeps what it holds.
  function ignored(el) { return !!el.closest(".it-row.is-taken, .addon-field[hidden], [data-rowif][hidden]"); }
  function picks(form, except, drawn) {  // (``drawn``: as the server counted it when it drew the page - out of sight or not)
    var out = Object.create(null);
    function skip(el) { return drawn ? !!el.closest(".it-row.is-taken") : ignored(el); }
    function add(value, row) {
      if (!value || out[value]) { return; }
      var title = row && row.querySelector(":scope > .it-top .it-title"), name = row && row.querySelector(":scope > .it-top .it-h b, :scope > .nt");
      var typed = row && row.querySelector('[name$="__name"]'), id = row && row.querySelector("[data-it-id]");  // (an own row that is not compact)
      out[value] = (title && title.value) || (name && name.firstChild && name.firstChild.textContent.trim()) || (typed && typed.value) || (id && id.value) || "\u2013";
    }
    function off(row) { var sw = row && row.querySelector(".it-sw input, :scope > .switch input, :scope > label .switch input"); return !!sw && !sw.checked; }
    Array.prototype.forEach.call(form.querySelectorAll("[data-iface]"), function (row) { if (!off(row) && !skip(row)) { add(row.getAttribute("data-iface"), row); } });
    Array.prototype.forEach.call(form.querySelectorAll("select[data-pick]"), function (s) {
      var row = s.closest("[data-it-row], [data-it-own]");
      if (s !== except && !s.disabled && !off(row) && !skip(s)) { add(s.value, row); }
    });
    return out;
  }
  function clash(value, taken) {  // the same channel, or a whole group against one of its single ones
    var v;
    for (v in taken) { if (v === value || v.lastIndexOf(value + ".", 0) === 0 || value.lastIndexOf(v + ".", 0) === 0) { return v; } }
    return "";
  }
  // What OTHER plugins of the car hold: as the page was read, and asked again whenever a row or a list opens - it may have changed since (another window,
  // another person). Without an answer the page goes by what it knows; the server checks once more when it saves.
  function read(form) {
    if (!form._then) { try { form._then = JSON.parse(form.getAttribute("data-others") || "{}"); } catch (e) { form._then = {}; } }
    return form._then;
  }
  function note(after, who, words) {  // the line "occupied by ..." behind ``after``; none when ``who`` is empty
    var line = after.nextElementSibling;
    var there = !!line && line.classList.contains("ifp-held");
    if (!who) { if (there) { line.remove(); } return; }
    if (!there) { line = el("span", "field-err ifp-held"); after.parentNode.insertBefore(line, after.nextSibling); }
    line.textContent = "\uD83D\uDD12 " + words.replace("%s", who);
  }
  function fixedNote(row) {  // a row with a channel of its own that another plugin has taken meanwhile
    var form = row.closest(".set-form"), top = row.querySelector(":scope > .it-top");
    if (!form || !top || row.classList.contains("is-taken")) { return; }
    note(top, (form._others || read(form))[row.getAttribute("data-iface")], form.getAttribute("data-taken") || "%s");
  }
  function told(form) {
    Array.prototype.forEach.call(form.querySelectorAll("select[data-pick]"), function (s) { if (s._fresh) { s._fresh(); } });
    Array.prototype.forEach.call(form.querySelectorAll(".it-row.it-c.is-open[data-iface]"), fixedNote);
  }
  window.carChannels = function (form, row) {
    var url = form && form.getAttribute("data-channels");
    if (row && row.hasAttribute("data-iface")) { fixedNote(row); }
    if (!url || !window.fetch) { return; }
    fetch(url, { credentials: "same-origin", cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (got) {
      if (got && got.taken) { form._others = got.taken; told(form); }
    }).catch(function () { /* what the page knows stays */ });
  };
  function enhance(select) {
    if (select._pk) { return; }
    select._pk = true;
    var box = el("div", "ifp"), btn = el("button", "ifp-btn"), clear = el("button", "ifp-clear", "\u00d7"), pop = el("dialog", "vsw ifp-pop"), list = el("div", "ifp-list");
    var head = el("div", "vsw-head"), x = el("button", "vsw-x ifp-x"), field = select.closest("label");
    btn.type = "button"; clear.type = "button"; clear.setAttribute("aria-label", select.getAttribute("data-clear") || ""); pop.hidden = true;
    x.type = "button"; x.setAttribute("aria-label", select.getAttribute("data-close") || "");
    var cross = document.querySelector("template[data-ico-close]"); if (cross) { x.innerHTML = cross.innerHTML; } else { x.textContent = "\u00d7"; }
    head.appendChild(el("h2", "", field && field.firstChild ? field.firstChild.textContent.trim() : "")); head.appendChild(x);
    pop.appendChild(head); pop.appendChild(list);
    select.parentNode.insertBefore(box, select); box.appendChild(select); box.appendChild(btn); box.appendChild(clear);
    document.body.appendChild(pop);  // (outside the label of the field: a tap in the window must not press the field again)
    select.classList.add("ifp-native"); select.tabIndex = -1;
    var last = null, holder = select.closest("[data-it-custom], [data-ifp-box]"), icons = holder && holder.querySelector("template[data-ifp-icons]");
    function chip(value) {  // the chip of the channel, in one of the seven colours of the chips
      var i = 0, c = el("span", "mi-ic ifp-ic"), all = icons ? icons.content.children : [];
      for (; i < all.length; i += 1) { if (all[i].getAttribute("data-v") === value) { break; } }
      if (all[i]) { c.classList.add("c" + (i % 7 + 1)); c.innerHTML = all[i].innerHTML; } else { c.classList.add("is-none"); }
      return c;
    }
    var rows = [];
    function build() {  // (the list is made when the window is opened first: a page with a hundred fields carries the choices only once)
      var key = select.getAttribute("data-opts"), all = key && document.querySelector('template[data-opts-list="' + key + '"]');
      if (all) {  // (who holds what stands at the list, what is free to this field at the field)
        var value = select.value, who = JSON.parse(all.getAttribute("data-who") || "{}"), free = " " + select.getAttribute("data-free") + " ";
        select.innerHTML = all.innerHTML;
        [].forEach.call(select.options, function (o) { var w = who[o.value]; if (w && free.indexOf(" " + o.value + " ") < 0) { o.disabled = true; o.title = w; } });
        select.value = value; select.removeAttribute("data-opts");
      }
      rows = Array.prototype.map.call(select.options, function (o) {
      var group = o.getAttribute("data-group") || "";
      if (o.value && group !== last) { list.appendChild(el("p", "ifp-grp", group)); last = group; }
      var row = el("button", "ifp-row"), left = el("span", "ifp-l");
      row.type = "button"; row.setAttribute("data-v", o.value);
      row._option = o; row._off = o.disabled; row._who = o.title;  // (as the server saw it)
      left.appendChild(el("b", "", o.getAttribute("data-name") || o.text));
      row._lock = el("i", "", ""); left.appendChild(row._lock);  // (who holds it)
      row._by = o.getAttribute("data-by") ? left.appendChild(el("i", "", o.getAttribute("data-by"))) : null;  // (another plugin sends it already)
      row.appendChild(chip(o.value));  // ("Disconnected" has its plug)
      row.appendChild(left);
      if (o.value) { row._tag = el("span", "ifp-tag me"); row.appendChild(row._tag); }
      if (o.getAttribute("data-eg")) { row.appendChild(el("span", "ifp-eg", o.getAttribute("data-eg"))); }  // (what the channel takes, as an example)
      list.appendChild(row);
      return row;
    });
    }
    // Free or occupied, looked at every time the list opens: what other rows of the page take now is occupied, and what other plugins hold now (asked
    // again); what was taken when the page was read and has been let go of since is free again; everything else stays as the server said. The server
    // checks once more when the page is saved. (What the server names is widened to whole groups already: looked up as it is, without ``clash``.)
    function check() {
      var form = select.closest("form"), now = form ? picks(form, select) : {}, first = (form && form._first) || {};
      var then = form ? read(form) : {}, others = (form && form._others) || then;
      var words = (form && form.getAttribute("data-taken")) || "%s";
      rows.forEach(function (r) {
        var value = r.getAttribute("data-v"), here = value ? clash(value, now) : "", there = (value && others[value]) || "", why = "";
        var off = !!value && value !== select.value && (!!here || !!there || (r._off && !then[value] && !clash(value, first)));
        if (off) { why = there ? words.replace("%s", there) : here ? words.replace("%s", now[here]) : r._who; }
        r.disabled = off; r._option.disabled = off; r.classList.toggle("is-off", off);
        r.title = why;  // (who holds it: the tooltip)
        r._lock.textContent = why ? "\uD83D\uDD12 " + why : ""; r._lock.hidden = !why;
        if (r._by) { r._by.hidden = off; }
        var free = select.getAttribute("data-free-word");  // every channel says at the right whether it is free or occupied
        if (free && r._tag) {
          var chosen = value === select.value;
          r._tag.className = "ifp-tag " + (chosen ? "me" : off ? "busy" : "free");
          r._tag.textContent = chosen ? "\u2713 " + (select.getAttribute("data-on") || "") : off ? select.getAttribute("data-busy-word") : free;
        }
      });
    }
    function show() {
      var o = select.options[select.selectedIndex], on = select.getAttribute("data-on") || "";
      btn.textContent = "";
      btn.appendChild(chip(select.value));
      btn.appendChild(el("span", "ifp-name", o ? (o.getAttribute("data-name") || o.text) : ""));
      clear.hidden = !select.value;
      rows.forEach(function (r) {
        var chosen = r.getAttribute("data-v") === select.value;
        r.classList.toggle("is-sel", chosen);
        if (r._tag) { r._tag.textContent = chosen && on ? "\u2713 " + on : ""; }  // (only the chosen one says something: "connected")
      });
    }
    function close() { if (pop.open) { pop.close(); } pop.hidden = true; btn.setAttribute("aria-expanded", "false"); }
    function fit() {  // the list ends between two rows, never in the middle of one
      var limit = window.innerHeight * 0.72, used = 0, before = -1, kids = list.children;
      list.style.maxHeight = "none";
      for (var i = 0; i < kids.length; i += 1) {
        var next = kids[i].offsetTop - list.offsetTop + kids[i].offsetHeight;
        if (next > limit && i >= 4) { break; }
        before = kids[i].className === "ifp-grp" ? used : -1;
        used = next;
      }
      if (before >= 0) { used = before; }  // (not on a heading whose rows are below)
      list.style.maxHeight = used + "px";
    }
    function held() {  // the channel of this very field, meanwhile held by another plugin: said under it (it stays chosen, nothing is taken away)
      var form = select.closest(".set-form");
      if (form) { note(box, select.value ? (form._others || read(form))[select.value] : "", form.getAttribute("data-taken") || "%s"); }
    }
    select._fresh = function () { if (!pop.hidden) { check(); } held(); };
    select.addEventListener("change", held);
    function open() {
      if (!rows.length) { build(); show(); }
      window.carChannels(select.closest(".set-form"));
      check();
      pop.hidden = false; pop.showModal(); btn.setAttribute("aria-expanded", "true"); fit();
      var cur = select.value ? list.querySelector(".is-sel") : null; list.scrollTop = cur ? Math.max(0, cur.offsetTop - list.offsetTop) : 0;
    }
    btn.addEventListener("click", function () { if (pop.hidden) { open(); } else { close(); } });
    select.addEventListener("change", function () {  // the head of an own row is named after the channel picked, at once
      var own = select.closest(".it-own.it-c"), head = own && own.querySelector(":scope > .it-top"), o = select.options[select.selectedIndex];
      if (!head || own.hasAttribute("data-hb-row")) { return; }  // (a row of the Home Assistant plugin is named by the person: habridge.js)
      var name = head.querySelector(".it-h b"), old = head.querySelector(":scope > .mi-ic");
      if (!name) {  // (the person names this row: only the chip follows the channel)
        var own_chip = head.querySelector(".it-chip"), none = head.querySelector("template[data-ico-none]");
        if (own_chip && none) { own_chip.innerHTML = select.value ? chip(select.value).innerHTML : none.innerHTML; }
        return;
      }
      if (!select._own) { select._own = name.textContent; }
      name.textContent = select.value ? (o.getAttribute("data-name") || o.text) : select._own;
      if (old) { old.remove(); }
      if (select.value) { head.insertBefore(chip(select.value), head.firstChild); }
    });
    clear.addEventListener("click", function () { select.value = ""; select.dispatchEvent(new Event("change", { bubbles: true })); show(); });
    list.addEventListener("click", function (event) {
      var row = event.target.closest(".ifp-row");
      if (!row || row.disabled) { return; }
      select.value = row.getAttribute("data-v"); select.dispatchEvent(new Event("change", { bubbles: true })); show(); close(); btn.focus();
    });
    x.addEventListener("click", function () { close(); btn.focus(); });
    pop.addEventListener("click", function (event) { if (event.target === pop) { close(); } });  // (a tap beside the window)
    pop.addEventListener("close", function () { pop.hidden = true; btn.setAttribute("aria-expanded", "false"); });  // (Escape)
    select._show = show;  // (a script that sets the value itself says so)
    show();
    held();
  }
  function folded(select) { return !!select.closest(".it-row.it-c:not(.is-open)"); }  // (a folded row shows none of its fields)
  window.carPick = function (root) {
    Array.prototype.forEach.call((root || document).querySelectorAll("select[data-pick]"), function (select) { if (!folded(select)) { enhance(select); } });
  };
  window.carPick();
  Array.prototype.forEach.call(document.querySelectorAll("form"), function (form) { if (form.querySelector("select[data-pick]")) { form._first = picks(form, null, true); } });
})();
// Settings of the type items (items.py): the own rows of a catalogue. The plus appends a row (from the <template> of the setting), the cross takes one
// away; the rows are numbered again after every change (their fields are named <key>__~<n>__<field>), so the order saved is the order shown.
(function () {
  function quiet() { var e = new Event("input", { bubbles: true }); e.carRenumber = true; return e; }  // (the row's own listeners hear it; the page's conditions wait for the end)
  function numbers(box) {
    var rows = box.querySelectorAll("[data-it-own]"), add = box.querySelector(".it-add");
    Array.prototype.forEach.call(rows, function (row, i) {
      Array.prototype.forEach.call(row.querySelectorAll("[name]"), function (el) { el.name = el.name.replace(/__~(?:\d+|#)__/, "__~" + i + "__"); });
      Array.prototype.forEach.call(row.querySelectorAll("[data-rowif-base]"), function (el) {  // the condition of a field names its neighbours by the same numbered names
        el.setAttribute("data-rowif-base", el.getAttribute("data-rowif-base").replace(/__~(?:\d+|#)__/, "__~" + i + "__"));
      });
      var first = row.querySelector("input, select, textarea"), named = row.querySelector("[data-it-id]");
      if (first) { first.dispatchEvent(quiet()); }
      if (named && named !== first) { named.dispatchEvent(quiet()); }  // the conversion of the row is named after its id or, a new row, its place
    });
    var form = box.closest(".set-form, form");  // (on the guide pages the conditions listen on a part of the form)
    if (form) { form.dispatchEvent(new Event("input", { bubbles: true })); }  // the conditions are looked at again with the new names
    if (add) { add.setAttribute("data-n", String(rows.length)); }
    var set = box.closest("[data-items]");  // "12 of 30" beside the heading of the setting, wherever that heading stands
    Array.prototype.forEach.call(set ? document.querySelectorAll('[data-it-count][data-it-for="' + set.getAttribute("data-items") + '"]') : [], function (count) {
      var channels = count.getAttribute("data-it-channels");  // without a limit it counts channels: no headings, but the rows of an included list
      count.textContent = count.getAttribute("data-it-count").replace("{n}", String(channels === null ? rows.length : rows.length - box.querySelectorAll(".it-header").length + Number(channels)));
    });
    var full = rows.length >= (parseInt(box.getAttribute("data-max"), 10) || Infinity);  // a full list: the buttons are locked, the first one says why
    Array.prototype.forEach.call(box.querySelectorAll(".it-add"), function (b) {
      b.disabled = full;
      var text = b.hasAttribute("data-full") && b.querySelector("span");
      if (text) { text.textContent = b.getAttribute(full ? "data-full" : "data-label"); }
    });
    tones(box);
  }
  function tones(box) {  // the colour follows the heading above: every entry under it has its colour, until the next heading comes (the same turn as the server: items.py TONES)
    var cycle = [1, 6, 2, 3, 4, 7], cur = 5, k = 0;
    Array.prototype.forEach.call(box.querySelectorAll("[data-it-own], [data-it-fixed]"), function (row) {  // (a row of an included list wears the colour of its place, too)
      if (row.classList.contains("it-header")) { cur = cycle[k % cycle.length]; k++; }
      row.setAttribute("data-tone", String(cur));
      var chip = row.querySelector(":scope > .it-top > .mi-ic");
      if (chip) { chip.className = chip.className.replace(/\bc[1-7]\b/g, "c" + cur); }
    });
  }
  document.addEventListener("sortchange", function (event) {  // own rows put in another order: number them again (the order saved is the order shown)
    var box = event.target.closest && event.target.closest("[data-it-custom]");
    if (box && event.target.hasAttribute("data-it-list")) { numbers(box); }
  });
  // An opened row carries the Save of the page at its foot (a row just added says Add). It is made when the row is opened, so a page with a hundred rows
  // carries it once. After saving, the page is read again: it stands at the same row again, opened.
  var PLACE = "ca.row";
  // How a row is found again after the page was read anew: an own row by its id or name (its place changes when an empty row before it is left out),
  // every row else by the name of its first field.
  function rowId(row) { var el = row.querySelector("[data-it-id]"); return el ? el.value : ""; }
  function rowName(row) { var el = row.querySelector(':scope > .it-top .it-title, [name$="__name"], [name$="__label"]'); return el ? el.value.trim() : ""; }
  function rowKey(row) { var el = row.querySelector("[name]"); return { i: rowId(row), l: rowName(row), n: el ? el.getAttribute("name") : "" }; }
  function findRow(key) {
    var rows = Array.prototype.slice.call(document.querySelectorAll("form#aform .it-row.it-c"));
    var hit = rows.filter(function (r) { return r.hasAttribute("data-it-own") && ((key.i && rowId(r) === key.i) || (!key.i && key.l && rowName(r) === key.l)); })[0];
    if (hit) { return hit; }
    var el = key.n && document.querySelector('form#aform [name="' + key.n + '"]');
    return el && el.closest(".it-row.it-c");
  }
  function path() { return location.pathname.replace(/\/(setup|settings)$/, ""); }  // (a refused save answers at .../setup)
  function addSave(row) {
    var form = row.closest("form#aform");  // (the guide pages have their own buttons)
    if (!form || !row.classList.contains("it-c") || row.classList.contains("is-taken") || row.querySelector(":scope > .it-save")) { return; }
    var bars = form.querySelectorAll(".form-bar button.primary:not([data-it-save])"), main = bars[bars.length - 1];
    if (!main) { return; }
    var bar = document.createElement("div"), button = main.cloneNode(true), id = row.querySelector("[data-it-id]");
    bar.className = "form-bar it-save";
    button.type = "button";
    button.setAttribute("data-it-save", "");
    ["name", "value", "form", "id"].forEach(function (a) { button.removeAttribute(a); });
    var text = button.querySelector("span");
    if (text && (row.hasAttribute("data-new") || (id && !id.value))) { text.textContent = form.getAttribute("data-add") || text.textContent; }
    button.addEventListener("click", function () {
      try { sessionStorage.setItem(PLACE, JSON.stringify({ p: path(), k: rowKey(row), top: row.getBoundingClientRect().top, t: Date.now() })); } catch (e) { /* no storage: the page starts at the top */ }
      main.click();  // the page is saved as with its own button
    });
    bar.appendChild(button);
    row.appendChild(bar);
  }
  function backToRow() {
    var saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(PLACE) || "null"); sessionStorage.removeItem(PLACE); } catch (e) { return; }
    if (!saved || saved.p !== path() || Date.now() - saved.t > 60000) { return; }
    var row = findRow(saved.k || {});
    // a refused save: to the row only when the fault is in it - else the page stays at the top, where it says that nothing was saved
    if (!row || (document.querySelector("main[data-posted]") && !row.querySelector(".has-err, .field-err:not(.ifp-held)"))) { return; }
    fold(row, true);
    only(row);
    window.scrollBy({ top: row.getBoundingClientRect().top - saved.top, behavior: "instant" });
  }
  // On a tab with rows that open, the Save stands in the opened row, not under the sections. Below it appears only when the form holds something that no
  // opened row is seen to save - a switch, a row taken away, moved or closed again, a setting beside the list - so that nothing is lost without being
  // noticed. That is read from the fields themselves (what each held when the page came), not from what was clicked: whatever changed it, it counts,
  // and what is put back as it was does not. A plugin that was never saved keeps the Save, and so does a page drawn again after a refused one.
  var armed = false, asked = false;
  function seen(el) { return !!el && el.getClientRects().length > 0 && !el.closest("details:not([open])"); }  // (a closed group keeps its boxes)
  function holds(el) {
    if (el.type === "checkbox" || el.type === "radio") { return el.checked ? "1" : "0"; }
    if (el.type === "file") { return Array.prototype.map.call(el.files || [], function (f) { return f.name + ":" + f.size; }).join("|"); }
    return el.value;
  }
  function saved(form) { return Array.prototype.filter.call(form.elements, function (el) { return el.name && !/^(button|submit|reset|fieldset)$/.test(el.type); }); }
  // What the page came with. Where a browser can put a changed value back after "back", the value the server marked counts, not what stands there; a
  // channel the page only preselected (data-unstored) is not stored yet and so never "as it came".
  function came(el) {
    if (el.type === "checkbox" || el.type === "radio") { return el.defaultChecked ? "1" : "0"; }
    if (el.type === "text" || el.type === "textarea") { return el.defaultValue; }
    if (el.hasAttribute("data-unstored")) { return null; }
    var chosen = el.options && Array.prototype.filter.call(el.options, function (o) { return o.defaultSelected; })[0];
    return chosen ? chosen.value : holds(el);
  }
  function keep(form) {
    form._was = saved(form);
    form._was.forEach(function (el, i) {
      el._at = i;
      el._where = [el.closest(".set-card"), el.closest("[data-tab-panel]")];
      el._held = came(el);
    });
  }
  function loose(form) {  // where (card, tab) something would be lost
    var out = [], last = -1;
    saved(form).forEach(function (el) {
      var moved = el._at !== undefined && el._at < last;
      if (el._at > last) { last = el._at; }
      if (!moved && el._at !== undefined && holds(el) === el._held) { return; }
      var row = !moved && el.closest(".it-row.it-c.is-open");
      if (!row || !seen(row.querySelector(":scope > .it-save"))) { out.push([el.closest(".set-card"), el.closest("[data-tab-panel]")]); }
    });
    form._was.forEach(function (el) { if (!form.contains(el)) { out.push(el._where); } });
    return out;
  }
  function paint(form) {
    var panel = form.querySelector("[data-tab-panel]:not([hidden])") || form;
    var folds = !!panel.querySelector(".it-row.it-c") && !form.hasAttribute("data-first");
    var lost = folds ? loose(form) : [];
    Array.prototype.forEach.call(form.querySelectorAll(":scope > .form-bar, .set-card > .form-bar"), function (bar) {
      var card = bar.parentNode.classList.contains("set-card") ? bar.parentNode : null;
      // a section says it for its own fields; a change on another tab only, and every section of this one does
      var due = card ? lost.some(function (at) { return at[0] === card; }) || (lost.length > 0 && !lost.some(function (at) { return at[1] === panel && (!at[0] || seen(at[0])); })) : lost.length > 0;
      bar.classList.toggle("is-idle", folds && !due);
    });
  }
  function look() {  // once, after whatever is going on (a renumbering sends hundreds of events)
    if (!armed || asked) { return; }
    asked = true;
    setTimeout(function () {
      asked = false;
      var form = document.querySelector("form#aform.set-form");
      if (form) { paint(form); }
    }, 0);
  }
  ["input", "change", "sortchange", "click"].forEach(function (name) { document.addEventListener(name, look); });
  document.addEventListener("toggle", look, true);  // (a group opened or closed)
  function fold(row, open) {
    var was = row.classList.contains("is-open"), form = row.closest("form#aform");
    row.classList.toggle("is-open", open);
    var more = row.querySelector(":scope > .it-top .it-more");
    if (more) { more.setAttribute("aria-expanded", open ? "true" : "false"); }
    if (open && window.carPick) { window.carPick(row); }  // (the picker of its channel is built now)
    if (open) { addSave(row); }
    if (open && !was && window.carChannels) { window.carChannels(form, row); }  // free and occupied, as they are now
    look();
  }
  // A field the browser refuses (a number out of range) in a closed row: the row opens, so that it can be seen and named - else Save did nothing at all.
  document.addEventListener("invalid", function (event) {
    var row = event.target.closest && event.target.closest(".it-row.it-c:not(.is-open)");
    if (row) { fold(row, true); }
  }, true);
  function only(row) {  // the others close (a row with an error stays open: nobody must miss it); their fields stay in the form as they are
    var form = row.closest("form") || document, top = row.getBoundingClientRect().top;
    Array.prototype.forEach.call(form.querySelectorAll(".it-row.it-c.is-open"), function (other) {
      if (other !== row && !other.querySelector(".has-err, :invalid")) { fold(other, false); }
    });
    var moved = row.getBoundingClientRect().top - top;
    if (moved) { window.scrollBy({ top: moved, behavior: "instant" }); }  // (at once: the page scrolls smoothly otherwise)
  }
  document.addEventListener("click", function (event) {
    var more = event.target.closest && event.target.closest(".it-more");
    if (more) {
      var opened = more.closest(".it-row"), open = !opened.classList.contains("is-open");
      fold(opened, open);
      if (open) { only(opened); }
      return;
    }
    var add = event.target.closest && event.target.closest(".it-add"), del = event.target.closest && event.target.closest(".it-own .it-del");
    if (add) {
      var box = add.closest("[data-it-custom]"), list = box.querySelector("[data-it-list]");
      var tpl = box.querySelector(add.getAttribute("data-tpl") === "header" ? "template[data-it-new-header]" : "template[data-it-new]");
      if (!tpl || list.querySelectorAll("[data-it-own]").length >= (parseInt(box.getAttribute("data-max"), 10) || Infinity)) { return; }
      var row = tpl.content.firstElementChild.cloneNode(true);
      list.appendChild(row);
      row.setAttribute("data-new", "");
      if (window.carPick) { window.carPick(row); }
      numbers(box);
      if (row.classList.contains("it-c") && row.classList.contains("is-open")) { addSave(row); only(row); window.carChannels(row.closest(".set-form"), row); }
      (row.querySelector("input:not([type=hidden]), select") || row).focus();
    } else if (del) {
      var holder = del.closest("[data-it-custom]"), gone = del.closest("[data-it-own]");
      window.carAsk(del.getAttribute("data-ask"), function () { gone.remove(); numbers(holder); }, del.getAttribute("data-ask-title"), del.getAttribute("data-ask-ok"));
    }
  });
  function ready() {
    Array.prototype.forEach.call(document.querySelectorAll(".set-form .it-row.it-c.is-open"), addSave);  // (rows the server opened, e.g. for an error)
    backToRow();
    var form = document.querySelector("form#aform.set-form");
    if (!form) { return; }
    if (document.querySelector("main[data-posted]")) { form.setAttribute("data-first", ""); }  // a refused save: nothing is saved yet
    keep(form);
    armed = true;
    window.addEventListener("pageshow", look);  // (a browser that puts values back after "back" does so late)
    paint(form);
    if (window.MutationObserver) {  // a row of a list taken away or added, another tab, a condition that hides a row: look again
      new MutationObserver(look).observe(form, { childList: true, attributes: true, attributeFilter: ["hidden", "open"], subtree: true });
    }
  }
  if (document.readyState === "complete") { ready(); } else { document.addEventListener("DOMContentLoaded", ready); }
})();

// The conversion of a plugin's value (one Jinja expression per field; settings rows and the page Raw data): *Output* follows while typing - the server
// works it out, nothing is saved. In an own row the channel follows what is picked.
(function () {
  function preview(box) {
    var shown = box.querySelector(".conv-raw-row"), input = box.querySelector("input"), field = box.getAttribute("data-conv"), q = new URLSearchParams();
    if (!shown || !input || !field) { return; }
    q.set("field", field); q.set("r__" + field, input.value);
    var row = box.closest("[data-it-own]"), unit = row && row.querySelector('input[name$="__unit"]');  // the unit typed in the row (not saved yet) goes into the output
    if (unit) { q.set("unit", unit.value); }
    var rid = row && row.querySelector("[data-it-id]");
    if (rid && rid.value) { q.set("row", rid.value); }  // the raw value of the row stays in sight whichever channel is picked
    fetch(box.getAttribute("data-preview") + "?" + q.toString(), { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (got) {
      shown.className = "conv-raw-row is-" + (got.state || (got.ok ? "stored" : "refused"));
      shown.querySelector(".raw-in-v").textContent = got.raw; shown.querySelector(".raw-made").textContent = got.out;
    }).catch(function () {});
  }
  document.addEventListener("input", function (event) {
    var own = event.target.matches && event.target.matches('input[name$="__unit"]') && event.target.closest("[data-it-own]");
    var box = own ? own.querySelector("[data-conv]") : event.target.closest && event.target.closest("[data-conv]");
    if (!box) { return; }
    clearTimeout(box.wait); box.wait = setTimeout(function () { preview(box); }, 250);
  });
  document.addEventListener("change", function (event) {
    if (!event.target.matches || !event.target.matches("select[data-pick]")) { return; }
    var row = event.target.closest("[data-it-own]"), box = row && row.querySelector("[data-conv]");
    if (!box) { return; }
    rekey(row, box);
    preview(box);
  });
  function rekey(row, box) {  // the conversion belongs to the channel; a row without channel (Disconnected) has its own, named after the row
    var pick = row.querySelector("select[data-pick]"), id = row.querySelector("[data-it-id]"), key = pick ? pick.value : "";
    if (!key && id && id.value) { key = "row." + id.value; }
    var at = !key && id && /^(.+)__~(\d+)__id$/.exec(id.name);
    if (at) { key = "row.~" + at[1] + "~" + at[2]; }  // a new row has no id yet (the server gives it when saving): the conversion goes under the place of the row and the server puts it to the id
    box.setAttribute("data-conv", key);
    box.querySelector("input").name = "r__" + key;
  }
  document.addEventListener("input", function (event) {  // the name of an own row changes the key of its conversion while no channel is picked
    if (!event.target.matches || !event.target.matches("[data-it-id]")) { return; }
    var row = event.target.closest("[data-it-own]"), box = row && row.querySelector("[data-conv]");
    if (box) { rekey(row, box); }
  });
})();
// The examples at the conversion field and the converter at a hex field: a window of their own (top layer, nothing cuts it off). It moves to the body while open - a field stands in a <label>.
// The Jinja expression with one more piece behind it, so that the piece works on EVERYTHING before it: brackets where Jinja would bind it closer (a filter binds
// closer than any operator, * / closer than + -). "value" alone starts again; "if ... else none" (leave out) stays at the end.
function appended(text, piece) {
  var now = text.trim(), tail = "";
  if (piece === "value") { return "value"; }
  var cut = now.search(/ if .+ else none$/);
  if (cut >= 0) { tail = now.slice(cut); now = now.slice(0, cut); }
  now = now || "value";
  if (piece.indexOf("if ") === 0) { return tail ? now + tail : now + " " + piece; }
  var top = now.replace(/"[^"]*"|'[^']*'/g, "0");
  while (/\([^()]*\)/.test(top)) { top = top.replace(/\([^()]*\)/g, "0"); }
  var compare = /==|!=|<|>| (and|or|in|if) |^not /.test(top), plus = /[\w\]]\s*[+\-~]/.test(top), times = /[*\/%]/.test(top);
  var wrap = piece[0] === "|" ? compare || plus || times : /^[*\/]/.test(piece) ? compare || plus : compare;
  return (wrap ? "(" + now + ")" : now) + " " + piece + tail;
}
function converted(box) {  // what the field will hold, and whether there is something to add
  var hex = box.querySelector("[data-hex]").value, input = box.__input;
  box.querySelector("[data-res]").textContent = (input.value + hex).slice(0, input.maxLength > 0 ? input.maxLength : undefined) || "\u2013";
  box.querySelector("[data-put]").disabled = !hex;
}
document.addEventListener("keydown", function (event) {
  if (event.key !== "Enter" || !event.target.closest || !event.target.closest(".jin-conv")) { return; }
  event.preventDefault(); event.target.closest(".jin-conv").querySelector("[data-put]").click();
});
document.addEventListener("click", function (event) {
  if (!event.target.closest) { return; }
  var open = event.target.closest(".jin-open");
  if (open) {
    event.preventDefault();
    var wrap = open.parentNode, dlg = open.__dlg || wrap.querySelector("dialog");
    if (!dlg) { return; }  // the conversion trigger wears the look of such a button, but has no window (app.js sends it)
    var shared = dlg.getAttribute("data-opts"), all = shared && document.querySelector('template[data-opts-list="' + shared + '"]');
    if (all) { dlg.innerHTML = all.innerHTML; dlg.removeAttribute("data-opts"); }
    open.__dlg = dlg; dlg.__input = wrap.parentNode.querySelector("input");
    document.body.appendChild(dlg); dlg.showModal();
    dlg.scrollTop = 0;
    var now = dlg.querySelector("[data-jin-now]");
    if (now) { now.textContent = dlg.__input.value || "\u2013"; }
    var find = dlg.querySelector("[data-find]");
    if (find) { find.value = ""; found(dlg); find.focus(); return; }
    var dec = dlg.querySelector("[data-dec]");
    if (dec) { dec.value = dlg.querySelector("[data-hex]").value = ""; converted(dlg); dec.focus(); } else { dlg.querySelector("[data-jin-close]").focus(); }
    return;
  }
  var box = event.target.closest(".jin-dlg");
  if (!box) { return; }
  if (event.target === box || event.target.closest("[data-jin-close]")) { box.close(); return; }
  var pick = event.target.closest("[data-add], [data-ins], [data-set], [data-put]"), input = box.__input;
  if (!pick) { return; }
  if (pick.hasAttribute("data-add")) {  // an example is put BEHIND what stands there; the window stays open
    var made = appended(input.value, pick.getAttribute("data-add"));
    if (input.maxLength > 0 && made.length > input.maxLength) { return; }
    input.value = made;
    box.querySelector("[data-jin-now]").textContent = made;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    return;
  }
  if (pick.hasAttribute("data-ins") || pick.hasAttribute("data-set")) { input.value = pick.getAttribute("data-ins") || pick.getAttribute("data-set"); }
  else { var hex = box.querySelector("[data-hex]").value; if (!hex) { return; } input.value = (input.value + hex).slice(0, input.maxLength > 0 ? input.maxLength : undefined); }
  box.close();
  input.dispatchEvent(new Event("input", { bubbles: true })); input.focus();
});
document.addEventListener("input", function (event) {
  var from = event.target;
  if (!from.matches || !from.matches(".jin-conv [data-dec], .jin-conv [data-hex]")) { return; }
  event.stopPropagation();
  var dec = from.hasAttribute("data-dec"), other = from.closest(".jin-conv").querySelector(dec ? "[data-hex]" : "[data-dec]");
  from.value = from.value.replace(dec ? /[^0-9]/g : /[^0-9a-fA-F]/g, "").toUpperCase();
  var box = from.closest(".jin-conv");
  if (!from.value) { other.value = ""; converted(box); return; }
  var number = parseInt(from.value, dec ? 10 : 16), text = number.toString(dec ? 16 : 10).toUpperCase();
  other.value = dec && text.length % 2 ? "0" + text : text;
  converted(box);
}, true);
// The search of a field: every word typed has to stand in the entry (name, value, hint).
function found(box) {
  var words = box.querySelector("[data-find]").value.toLowerCase().split(/\s+/), any = false;
  box.querySelectorAll("[data-set]").forEach(function (row) {
    var text = row.textContent.toLowerCase();
    row.hidden = !words.every(function (word) { return text.indexOf(word) >= 0; });
    any = any || !row.hidden;
  });
  box.querySelector("[data-none]").hidden = any;
}
document.addEventListener("input", function (event) {
  if (!event.target.matches || !event.target.matches(".jin-search [data-find]")) { return; }
  event.stopPropagation(); found(event.target.closest(".jin-search"));
}, true);
