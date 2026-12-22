// The fields of a plugin's settings, set-up and raw data: the channel picker, the own rows of a list, the conversion with its examples and converter.
// Only these pages load it (app.js is on every page: what nobody needs there stays out of it).

// The list of Plugin API channels of an own row (items.py, select[data-pick]): the select stays in the form (it is what is saved, and the page works without
// this script); here it is hidden and a field with a list below it stands in its place - one heading per group, then ONE line per channel: its name, after it
// in small letters its own name (cut with "..." when the line is too long), at the right "open" or "occupied" ("connected" on the row that is chosen). An occupied
// channel (a disabled option) is dimmed and cannot be picked.
(function () {
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) { e.className = cls; } if (text) { e.textContent = text; } return e; }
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
    var last = null, holder = select.closest("[data-it-custom]"), icons = holder && holder.querySelector("template[data-ifp-icons]");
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
      var row = el("button", "ifp-row" + (o.disabled ? " is-off" : "")), left = el("span", "ifp-l");
      row.type = "button"; row.disabled = o.disabled; row.setAttribute("data-v", o.value);
      if (o.title) { row.title = o.title; }  // (who holds it: the tooltip)
      left.appendChild(el("b", "", o.getAttribute("data-name") || o.text));
      if (o.disabled && o.title) { left.appendChild(el("i", "", "\uD83D\uDD12 " + o.title)); }  // (who holds it)
      row.appendChild(chip(o.value));  // ("Disconnected" has its plug)
      row.appendChild(left);
      if (o.value) { row._tag = el("span", "ifp-tag me"); row.appendChild(row._tag); }
      if (o.getAttribute("data-eg")) { row.appendChild(el("span", "ifp-eg", o.getAttribute("data-eg"))); }  // (what the channel takes, as an example)
      list.appendChild(row);
      return row;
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
    function open() {
      if (!rows.length) { build(); show(); }
      pop.hidden = false; pop.showModal(); btn.setAttribute("aria-expanded", "true"); fit();
      var cur = select.value ? list.querySelector(".is-sel") : null; list.scrollTop = cur ? Math.max(0, cur.offsetTop - list.offsetTop) : 0;
    }
    btn.addEventListener("click", function () { if (pop.hidden) { open(); } else { close(); } });
    select.addEventListener("change", function () {  // the head of an own row is named after the channel picked, at once
      var own = select.closest(".it-own.it-c"), head = own && own.querySelector(":scope > .it-top"), o = select.options[select.selectedIndex];
      if (!head) { return; }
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
    show();
  }
  window.carPick = function (root) { Array.prototype.forEach.call((root || document).querySelectorAll("select[data-pick]"), enhance); };
  window.carPick();
})();
// Settings of the type items (items.py): the own rows of a catalogue. The plus appends a row (from the <template> of the setting), the cross takes one
// away; the rows are numbered again after every change (their fields are named <key>__~<n>__<field>), so the order saved is the order shown.
(function () {
  function numbers(box) {
    var rows = box.querySelectorAll("[data-it-own]"), add = box.querySelector(".it-add");
    Array.prototype.forEach.call(rows, function (row, i) {
      Array.prototype.forEach.call(row.querySelectorAll("[name]"), function (el) { el.name = el.name.replace(/__~(?:\d+|#)__/, "__~" + i + "__"); });
      Array.prototype.forEach.call(row.querySelectorAll("[data-rowif-base]"), function (el) {  // the condition of a field names its neighbours by the same numbered names
        el.setAttribute("data-rowif-base", el.getAttribute("data-rowif-base").replace(/__~(?:\d+|#)__/, "__~" + i + "__"));
      });
      var first = row.querySelector("input, select, textarea"), named = row.querySelector("[data-it-id]");
      if (first) { first.dispatchEvent(new Event("input", { bubbles: true })); }  // the conditions are looked at again with the new names
      if (named && named !== first) { named.dispatchEvent(new Event("input", { bubbles: true })); }  // the conversion of the row is named after its id or, a new row, its place
    });
    if (add) { add.setAttribute("data-n", String(rows.length)); }
    var set = box.closest("[data-items]");  // "12 of 30" beside the heading of the setting, wherever that heading stands
    Array.prototype.forEach.call(set ? document.querySelectorAll('[data-it-count][data-it-for="' + set.getAttribute("data-items") + '"]') : [], function (count) {
      count.textContent = count.getAttribute("data-it-count").replace("{n}", String(rows.length));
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
    Array.prototype.forEach.call(box.querySelectorAll("[data-it-own]"), function (row) {
      if (row.classList.contains("it-header")) { cur = cycle[k % cycle.length]; k++; }
      row.setAttribute("data-tone", String(cur));
      var chip = row.querySelector(":scope > .it-top > .it-chip");
      if (chip) { chip.className = chip.className.replace(/\bc[1-7]\b/g, "c" + cur); }
    });
  }
  document.addEventListener("sortchange", function (event) {  // own rows put in another order: number them again (the order saved is the order shown)
    var box = event.target.closest && event.target.closest("[data-it-custom]");
    if (box && event.target.hasAttribute("data-it-list")) { numbers(box); }
  });
  document.addEventListener("click", function (event) {
    var more = event.target.closest && event.target.closest(".it-more");
    if (more) { more.setAttribute("aria-expanded", more.closest(".it-row").classList.toggle("is-open") ? "true" : "false"); return; }
    var add = event.target.closest && event.target.closest(".it-add"), del = event.target.closest && event.target.closest(".it-own .it-del");
    if (add) {
      var box = add.closest("[data-it-custom]"), list = box.querySelector("[data-it-list]");
      var tpl = box.querySelector(add.getAttribute("data-tpl") === "header" ? "template[data-it-new-header]" : "template[data-it-new]");
      if (!tpl || list.querySelectorAll("[data-it-own]").length >= (parseInt(box.getAttribute("data-max"), 10) || Infinity)) { return; }
      var row = tpl.content.firstElementChild.cloneNode(true);
      list.appendChild(row);
      if (window.carPick) { window.carPick(row); }
      numbers(box);
      (row.querySelector("input:not([type=hidden]), select") || row).focus();
    } else if (del) {
      var holder = del.closest("[data-it-custom]"), gone = del.closest("[data-it-own]");
      window.carAsk(del.getAttribute("data-ask"), function () { gone.remove(); numbers(holder); }, del.getAttribute("data-ask-title"), del.getAttribute("data-ask-ok"));
    }
  });
})();

// The conversion of a plugin's value (one Jinja expression per field; settings rows and the page Raw data): *Output* follows while typing - the server
// works it out, nothing is saved. In an own row the channel follows what is picked.
(function () {
  function preview(box) {
    var list = box.querySelector(".raw-io"), input = box.querySelector("input"), field = box.getAttribute("data-conv"), q = new URLSearchParams();
    if (!input || !field) { return; }
    q.set("field", field); q.set("r__" + field, input.value);
    var row = box.closest("[data-it-own]"), unit = row && row.querySelector('input[name$="__unit"]');  // the unit typed in the row (not saved yet) goes into the output
    if (unit) { q.set("unit", unit.value); }
    var rid = row && row.querySelector("[data-it-id]");
    if (rid && rid.value) { q.set("row", rid.value); }  // the raw value of the row stays in sight whichever channel is picked
    fetch(box.getAttribute("data-preview") + "?" + q.toString(), { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (got) {
      list.className = "raw-io is-" + (got.state || (got.ok ? "stored" : "refused"));
      list.querySelector(".raw-val").textContent = got.raw; list.querySelector(".raw-made").textContent = got.out;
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
