// Home: edit the widgets live. "Customise dashboard" turns Home into an editor: drag a widget by its grip to move it (the others
// shift), drag the bar on its right edge to make it small or wide, tap the eye to hide it. Every change is saved at once; a tap beside
// the widgets (or Escape, or the button) ends the editing - nothing else has to be pressed.
(function () {
  var grid = document.getElementById("wgrid");
  var btn = document.getElementById("wd-toggle");
  var tpl = document.getElementById("wd-tpl");

  // A small tile that stands alone in its row takes the whole row. Which one that is depends on what the page shows (a tile can be hidden by its setting, or
  // take the whole row for what it holds), so it is measured here; the server's guess (the class in the page) covers the moment before.
  function fillRows() {
    var all = Array.prototype.slice.call(grid.querySelectorAll(".wd-slot"));
    all.forEach(function (s) { s.classList.remove("fill"); });
    if (grid.classList.contains("editing")) { return; }
    var shown = all.filter(function (s) { return s.offsetWidth > 0; });
    var wide = shown.map(function (s) { return s.offsetWidth > grid.clientWidth * 0.75; });
    var open = -1;  // the tile that has a free place beside it
    shown.forEach(function (s, i) {
      if (wide[i]) { if (open >= 0) { shown[open].classList.add("fill"); } open = -1; return; }
      open = open < 0 ? i : -1;
    });
    if (open >= 0) { shown[open].classList.add("fill"); }
  }
  if (grid && window.MutationObserver) {
    var watch = { subtree: true, childList: true, attributes: true, attributeFilter: ["class", "data-opt-detail", "data-opt-from"] }, due = false;
    var watcher = new MutationObserver(function () {
      if (due) { return; }
      due = true;
      window.requestAnimationFrame(function () { due = false; fillRows(); watcher.takeRecords(); });
    });
    fillRows();
    watcher.observe(grid, watch);
    window.addEventListener("resize", function () { fillRows(); watcher.takeRecords(); });
  }

  if (!grid || !btn || !tpl || !window.fetch) { return; }

  var saveTimer = null, dirty = false, sent = null;  // (sent: the answer of the last save)
  function slots() { return Array.prototype.slice.call(grid.querySelectorAll(".wd-slot")); }

  function send() {
    clearTimeout(saveTimer);
    saveTimer = null;
    if (!dirty) { return; }
    dirty = false;
    var fd = new FormData();
    fd.append("ajax", "1");
    slots().forEach(function (s) {
      var k = s.getAttribute("data-k");
      fd.append("k", k);
      fd.append("size_" + k, s.classList.contains("m") ? "m" : "s");
      if (!s.classList.contains("off")) { fd.append("on_" + k, "1"); }
      if (s.hasAttribute("data-opts")) {  // settings of the widget (its edit button)
        JSON.parse(s.getAttribute("data-opts")).forEach(function (o) { fd.append("opt_" + k + "_" + o.key, s.getAttribute("data-opt-" + o.key)); });
      }
    });
    sent = fetch(grid.getAttribute("data-save"), { method: "POST", body: fd, credentials: "same-origin", keepalive: true });  // keepalive: it also arrives when the page is left right now
  }
  function save() {  // a change is sent a moment later (several in a row become one request) ...
    dirty = true;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(send, 250);
  }
  // ... but never later than the end of the editing or the end of the page: what was changed is saved when the editor is left
  window.addEventListener("pagehide", send);
  document.addEventListener("visibilitychange", function () { if (document.visibilityState === "hidden") { send(); } });

  // Smooth reflow: remember where every slot was, change the layout, slide each one from its old place.
  function flip(change) {
    var all = slots(), before = all.map(function (s) { return s.getBoundingClientRect(); });
    change();
    if (!all[0] || !all[0].animate) { return; }
    all.forEach(function (s, i) {
      var now = s.getBoundingClientRect(), dx = before[i].left - now.left, dy = before[i].top - now.top;
      if (dx || dy) { s.animate([{ transform: "translate(" + dx + "px," + dy + "px)" }, { transform: "none" }], { duration: 180, easing: "ease-out" }); }
    });
  }

  function setSize(slot, size) {
    slot.classList.toggle("m", size === "m");
    slot.classList.toggle("s", size !== "m");
    Array.prototype.forEach.call(slot.querySelectorAll(".wd"), function (w) { w.classList.toggle("m", size === "m"); w.classList.toggle("s", size !== "m"); });  // every look of the widget
  }

  function setLabel(editing) {
    var span = btn.querySelector(".lbl");
    if (span) { span.textContent = grid.getAttribute(editing ? "data-done" : "data-edit"); }
  }

  // The edit button of a widget opens its settings window: one select per option (the look, later more). A choice shows on the tile at once and is
  // stored with *Save*; the x, *Cancel*, Escape and a tap beside the window put back what was there.
  var labels = {};
  try { labels = JSON.parse(grid.getAttribute("data-labels") || "{}"); } catch (err) { labels = {}; }
  var SERVER_SIDE = ["soot_warn", "soot_red", "ash_max", "count", "regen_km", "who"], redraw = false;  // what a tile shows from these is worked out by the server (soot filter limits, number of rows)
  var undo = null, changed = null, kept = false;  // of the open window: put back what was there, is anything different, was Save pressed
  function remember(slot) {
    var keys = JSON.parse(slot.getAttribute("data-opts")).map(function (o) { return "data-opt-" + o.key; });
    var values = keys.map(function (k) { return slot.getAttribute(k); }), idle = slot.classList.contains("idle");
    var rows = Array.prototype.slice.call(slot.querySelectorAll("[data-ch]")), hidden = rows.map(function (r) { return r.hidden; });
    changed = function () { return keys.some(function (k, i) { return slot.getAttribute(k) !== values[i]; }); };
    undo = function () {
      keys.forEach(function (k, i) { if (values[i] === null) { slot.removeAttribute(k); } else { slot.setAttribute(k, values[i]); } });
      rows.forEach(function (r, i) { r.hidden = hidden[i]; });
      slot.classList.toggle("idle", idle);
    };
  }
  (function () {
    var dlg = document.getElementById("wopt");
    if (!dlg) { return; }
    dlg.querySelector("[data-wopt-save]").addEventListener("click", function () { kept = true; });  // (it closes the window as data-close does)
    var stale = null;  // the page is to be read again, but a window with unsaved choices is open: when that one closes
    function drawAgain(saved) {
      if (dlg.open) { stale = { saved: !!saved }; return; }
      if (saved) { try { sessionStorage.setItem("ca.saved", "1"); } catch (e) { /* no memory for it: no notice after the reload */ } }
      location.reload();
    }
    dlg.addEventListener("close", function () {
      if (!undo) { return; }
      var back = undo, save_it = kept, again = redraw;
      undo = null; redraw = false;
      if (!save_it) { flip(back); if (stale) { drawAgain(stale.saved); } return; }
      if (!changed()) { if (stale) { drawAgain(stale.saved); } else { window.caSaved(true); } return; }
      save();
      send();
      var done = function (ok) {
        if (ok && (again || stale)) { drawAgain(true); return; }  // the page is drawn again with what the server works out, and says Saved there
        window.caSaved(ok);
        if (!ok) { setTimeout(function () { drawAgain(false); }, 1600); }  // not stored: read what really is
      };
      sent.then(function (r) { done(r.ok); }, function () { done(false); });
    });
  })();
  function openSettings(slot) {
    var dlg = document.getElementById("wopt"), body = document.getElementById("wopt-body");
    if (!dlg || !body || !dlg.showModal) { return; }
    send();  // what was moved or switched before is on its way: what is chosen in the window waits for Save
    remember(slot);
    kept = false;
    redraw = false;
    document.getElementById("wopt-t").textContent = slot.getAttribute("data-title") || "";
    body.textContent = "";
    JSON.parse(slot.getAttribute("data-opts")).forEach(function (o) {
      if (!o.choices.length) { ticks(slot, o.key, body); return; }
      var label = document.createElement("label"), sel = document.createElement("select");
      label.textContent = labels[o.key] || o.key;
      o.choices.forEach(function (c) {
        var opt = document.createElement("option");
        opt.value = c; opt.textContent = labels[o.key + "." + c] || (c.indexOf("d:") === 0 ? c.slice(2) : c);  // "d:<name>": a driver
        if (c === slot.getAttribute("data-opt-" + o.key)) { opt.selected = true; }
        sel.appendChild(opt);
      });
      sel.addEventListener("change", function () {
        flip(function () { slot.setAttribute("data-opt-" + o.key, sel.value); });
        if (SERVER_SIDE.indexOf(o.key) >= 0) { redraw = true; }  // the server works out what the tile shows from it: the page is drawn again once it is saved
      });
      label.appendChild(sel);
      body.appendChild(label);
    });
    dlg.showModal();
  }

  // A list to tick (the values of *Vehicle data*): every row stands in the widget, hidden or not. The choice is the list of the ticked ids, "all" (also what
  // arrives later - stored by an earlier version) or "auto". At least one stays ticked, at most as many as the page says (data-max, the server's limit). A ticked value that has no row
  // right now (the car or a plugin sends nothing for it) keeps its tick.
  function ticks(slot, key, body) {
    var rows = Array.prototype.slice.call(slot.querySelectorAll("[data-ch]")), grid = slot.querySelector("[data-max]");
    var max = (grid && parseInt(grid.getAttribute("data-max"), 10)) || rows.length;
    var attr = "data-opt-" + key, stored = slot.getAttribute(attr) || "", boxes = [];
    var drawn = rows.map(function (r) { return r.getAttribute("data-ch"); });
    var away = stored === "all" || stored === "auto" ? [] : stored.split(",").filter(function (id) { return id && drawn.indexOf(id) < 0; });
    function make(parent, tag, cls) { var el = document.createElement(tag); el.className = cls; parent.appendChild(el); return el; }
    var count = make(body, "p", "hint"), first = null;  // (first: what was ticked when the window opened)
    function ticked() { return boxes.filter(function (b) { return b.checked; }); }
    function ids() { return ticked().map(function (b) { return b.value; }).join(","); }
    function show() {  // the widget shows what is ticked; the count and what can still be ticked follow
      var n = ticked().length;
      boxes.forEach(function (b) { b.row.hidden = !b.checked; b.disabled = b.checked ? n <= 1 : n >= max; });
      if (n) { slot.classList.remove("idle"); }  // a tile that had nothing to show has something now
      count.textContent = (labels[key + ".count"] || "{n} / {max}").replace("{n}", n).replace("{max}", Math.min(max, boxes.length));  // how many there are
    }
    function store(value) { slot.setAttribute(attr, value); show(); }

    // the values under the heading of their group, the groups in a fixed order; after them one group for each plugin with channels of its own
    function groupOf(row) { return row.getAttribute("data-group") || "other"; }
    var order = ["drive", "energy", "charge", "temp", "engine", "body", "other"], heads = {};
    rows.forEach(function (row) {
      var g = groupOf(row);
      heads[g] = row.getAttribute("data-group-label") || labels[key + ".g." + g] || g;
      if (order.indexOf(g) < 0) { order.push(g); }
    });
    order.forEach(function (g) {
      if (!heads.hasOwnProperty(g)) { return; }
      make(body, "p", "wopt-gh").textContent = heads[g];
      var list = make(body, "div", "wopt-gl");
      rows.filter(function (row) { return groupOf(row) === g; }).forEach(function (row) {
        var line = make(list, "label", "wopt-tick"), box = document.createElement("input"), text = document.createElement("span");
        box.type = "checkbox";
        box.value = row.getAttribute("data-ch");
        box.checked = !row.hidden;
        box.row = row;
        var label = row.querySelector(".cd-l"), svg = label.querySelector("svg"), channel = row.getAttribute("data-channel");
        if (svg) { text.appendChild(svg.cloneNode(true)); }
        var name = make(text, "span", "wopt-name");  // the label, small below it the name it is sent under (two may have one label)
        name.appendChild(document.createTextNode(label.textContent.trim()));
        if (channel) { make(name, "small", "").textContent = channel; }
        // as ticked before = as stored before: an automatic choice stays automatic
        box.addEventListener("change", function () { store(ids() === first ? stored : ticked().map(function (b) { return b.value; }).concat(away).join(",")); });
        line.appendChild(box);
        line.appendChild(text);
        var value = row.querySelector(".cd-v");  // what it says right now
        if (value) { make(line, "span", "wopt-val").textContent = value.textContent; }
        boxes.push(box);
      });
    });

    first = ids();
    show();
  }

  function enter() {
    document.body.classList.add("page-editing");  // the picture shows its own "Edit" button
    grid.classList.add("editing");
    slots().forEach(function (s) { if (!s.querySelector(".wd-ctl")) { s.appendChild(tpl.content.cloneNode(true)); } });
    setLabel(true);
  }
  // The warning bar in the editor (warnbar.py): a tap on a field opens the window of that field - on / off and, where there is one, its limit. The switches apply
  // at once, a limit with Save - all through window.caSend, the one way to save without a page of its own. The page is drawn again
  // when the editing ends, after the last answer of the server has come.
  var wbChanged = false, wbSaved = Promise.resolve(), wbChip = null;
  function wbSend(form) {
    wbChanged = true;
    var sent = window.caSend(form, false);
    wbSaved = Promise.all([wbSaved, sent]);
    return sent;
  }
  function wbOpen(chip) {
    var dlg = document.getElementById("wbopt");
    if (!dlg || !dlg.showModal) { return; }
    var id = chip.getAttribute("data-field"), limits = dlg.querySelector("[data-wbopt-limits]"), any = false;
    wbChip = chip;
    document.getElementById("wbopt-t").textContent = chip.getAttribute("data-label");
    Array.prototype.forEach.call(dlg.querySelectorAll("input[name=id]"), function (i) { i.value = id; });
    dlg.querySelector("input[type=checkbox][name=on]").checked = chip.getAttribute("aria-pressed") === "true";
    Array.prototype.forEach.call(limits.querySelectorAll("[data-for]"), function (field) {
      var mine = field.getAttribute("data-for") === id, input = field.querySelector("input");
      field.hidden = !mine;
      input.disabled = !mine;  // only the limits of this field are sent
      input.value = input.defaultValue;  // what is stored: what was typed and not saved is gone
      any = any || mine;
    });
    limits.hidden = !any;
    var hint = chip.classList.contains("nochan") ? "nochan" : chip.hasAttribute("data-energy") ? "energy" : id;  // one hint per window at most (the soot filter has its own)
    Array.prototype.forEach.call(dlg.querySelectorAll("[data-wbopt-hint]"), function (p) { p.hidden = p.getAttribute("data-wbopt-hint") !== hint; });
    dlg.showModal();
  }
  document.addEventListener("click", function (e) {  // the group "missing channels": open / close the list of the fields the car has no channel for
    var more = e.target.closest && e.target.closest("[data-wbe-more]");
    if (!more) { return; }
    var box = more.parentNode.querySelector("[data-wbe-missing]");
    var open = box.hasAttribute("hidden");
    if (open) { box.removeAttribute("hidden"); } else { box.setAttribute("hidden", ""); }
    more.setAttribute("aria-expanded", open ? "true" : "false");
  });
  document.addEventListener("click", function (e) {  // a tap on a field: its window
    var chip = e.target.closest && e.target.closest("[data-wbar-edit] .wchip");
    if (chip && !chip.hasAttribute("data-wbe-more")) { wbOpen(chip); }
  });
  document.addEventListener("change", function (e) {  // a switch: the field on / off
    var box = e.target, form = box.closest && box.closest("form[data-wbar-switch]");
    if (!form) { return; }
    if (box.name === "on" && wbChip) {
      wbChip.classList.toggle("off", !box.checked);
      wbChip.setAttribute("aria-pressed", box.checked ? "true" : "false");
    }
    wbSend(form);
  });
  document.addEventListener("submit", function (e) {  // the limits of one field: Save closes the window; the fields then show what the server stored
    var form = e.target;
    if (!form.hasAttribute || !form.hasAttribute("data-wbopt-limits")) { return; }
    e.preventDefault();
    var inputs = Array.prototype.slice.call(form.querySelectorAll("input[name^=lim_]:not(:disabled)"));
    wbSend(form).then(function (answer) {
      if (!answer) { return; }  // not saved: the toast says so and the page is read again
      form.closest("dialog").close();
      return answer.json().then(function (d) {
        inputs.forEach(function (i) { var v = d.limits[i.name.slice(4)]; if (v !== undefined) { i.defaultValue = v; i.value = v; } });
      });
    });
  });
  function leave() {
    send();
    grid.classList.remove("editing");
    if (wbChanged) { wbSaved.then(function () { location.reload(); }); }
    document.body.classList.remove("page-editing");
    setLabel(false);
  }

  // Leaving the page ends the editing: the app swaps pages without a reload and keeps the <body>, whose mark would otherwise stay - with "Done" on the page that
  // comes back and nothing behind it.
  document.addEventListener("ca:leave", function () { send(); document.body.classList.remove("page-editing"); });

  // "Edit page" turns the dashboard itself into the editor (widgets can be moved, resized, hidden; the picture gets an "Edit" button); the same button finishes.
  btn.addEventListener("click", function (e) {
    e.preventDefault();
    if (grid.classList.contains("editing")) { leave(); } else { enter(); }
  });
  // The same "Done" stands at the TOP while the dashboard is being edited (the list of widgets can be long): it only ends the editing.
  var doneTop = document.getElementById("wd-done-top");
  if (doneTop) { doneTop.addEventListener("click", function (e) { e.preventDefault(); if (grid.classList.contains("editing")) { leave(); } }); }
  // A tap beside the widgets ends the editing (and saves): on the page behind, in a gap of the grid - not on a widget with its controls, a button,
  // a link, a field or a window. Pointer events, not "click": a phone does not send a click for an empty area. A drag (moving, resizing, scrolling) is no tap.
  var tapStart = null, lastDrag = 0;
  var KEEP = ".wd-slot, a.wd-addtile, #wd-toggle, .wbar-edit, dialog, a, button, input, select, textarea, label, summary, [role=button]";
  document.addEventListener("pointerdown", function (e) {
    var t = e.target;
    tapStart = grid.classList.contains("editing") && !drag && e.isPrimary && t && t.closest && !t.closest(KEEP)
      ? { x: e.clientX, y: e.clientY, id: e.pointerId, at: Date.now() } : null;
  });
  document.addEventListener("pointerup", function (e) {
    var t = tapStart;
    tapStart = null;
    if (!t || e.pointerId !== t.id || drag || Date.now() - lastDrag < 400 || !grid.classList.contains("editing")) { return; }
    if (Math.abs(e.clientX - t.x) + Math.abs(e.clientY - t.y) > 10 || Date.now() - t.at > 600) { return; }
    leave();
  });
  document.addEventListener("pointercancel", function () { tapStart = null; });  // the browser took the touch over (scrolling)
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && grid.classList.contains("editing") && !document.querySelector("dialog[open]")) { leave(); }
  });

  // coming back from an upload / delete inside the picture window: stay in edit mode and open the window again
  // who may not arrange the start page (the server takes that from administrators only) has no editor - but who may edit the car's passport keeps the way to its
  // picture: the window (rendered only for them) opens instead
  var arrange = !document.body.hasAttribute("data-limited");
  function pictures() {
    var dlg = document.getElementById("pe");
    if (dlg && dlg.showModal && !dlg.open) { dlg.showModal(); }
  }
  if (/[?&]edit=1/.test(location.search)) {
    if (arrange) { enter(); }
    pictures();
    if (history.replaceState) { history.replaceState(null, "", location.pathname); }
  }

  // In edit mode the widgets are not links.
  grid.addEventListener("click", function (e) {
    if (!grid.classList.contains("editing")) { return; }
    var eye = e.target.closest && e.target.closest(".wd-eye");
    if (eye) { e.preventDefault(); eye.closest(".wd-slot").classList.toggle("off"); save(); return; }
    var eb = e.target.closest && e.target.closest(".wd-edit-btn");
    if (eb) { e.preventDefault(); openSettings(eb.closest(".wd-slot")); return; }
    if (e.target.closest && e.target.closest("a.wd-addtile")) { return; }
    if (e.target.closest && e.target.closest("a")) { e.preventDefault(); }
  }, true);

  // Drag to move / drag the edge to resize.
  var drag = null;
  grid.addEventListener("pointerdown", function (e) {
    if (!grid.classList.contains("editing")) { return; }
    var grip = e.target.closest && e.target.closest(".wd-grip");
    var rs = e.target.closest && e.target.closest(".wd-rs");
    if (!grip && !rs) { return; }
    var slot = e.target.closest(".wd-slot");
    if (rs && slot && slot.classList.contains("locked")) { return; }  // Attention, vehicle data and position stay one full row
    e.preventDefault();
    try { e.target.setPointerCapture(e.pointerId); } catch (err) { /* not supported: the document listeners below still work */ }
    drag = { slot: slot, mode: grip ? "move" : "size", x0: e.clientX, y: e.clientY, id: e.pointerId };
    grid.classList.add(grip ? "is-dragging" : "is-resizing");
    if (rs) { slot.classList.add("resizing"); }
    if (grip) {
      var r = slot.getBoundingClientRect(), g = slot.querySelector(".wd").cloneNode(true);
      g.className += " wd-ghost";
      g.style.width = r.width + "px"; g.style.height = r.height + "px";
      g.style.left = r.left + "px"; g.style.top = r.top + "px";
      drag.dx = e.clientX - r.left; drag.dy = e.clientY - r.top;
      document.body.appendChild(g);
      drag.ghost = g;
      slot.classList.add("dragging");
    }
  });

  document.addEventListener("pointermove", function (e) {
    if (!drag || e.pointerId !== drag.id) { return; }
    e.preventDefault();
    if (drag.mode === "size") {
      var dx = e.clientX - drag.x0, isWide = drag.slot.classList.contains("m");
      if (dx > 40 && !isWide) { flip(function () { setSize(drag.slot, "m"); }); drag.x0 = e.clientX; }
      else if (dx < -40 && isWide) { flip(function () { setSize(drag.slot, "s"); }); drag.x0 = e.clientX; }
      return;
    }
    drag.y = e.clientY;
    autoscroll();
    drag.ghost.style.left = e.clientX - drag.dx + "px";
    drag.ghost.style.top = e.clientY - drag.dy + "px";
    var under = document.elementFromPoint(e.clientX, e.clientY), target = under && under.closest && under.closest(".wd-slot");
    if (!target || target === drag.slot) { return; }
    var rect = target.getBoundingClientRect();
    var before = target.classList.contains("m") ? e.clientY < rect.top + rect.height / 2 : e.clientX < rect.left + rect.width / 2;
    flip(function () { grid.insertBefore(drag.slot, before ? target : target.nextSibling); });
  });

  // Long pages: scroll while a widget is held near the top or bottom edge of the screen.
  var scrolling = false;
  function autoscroll() {
    if (scrolling) { return; }
    scrolling = true;
    (function step() {
      if (!drag || drag.mode !== "move") { scrolling = false; return; }
      var edge = 90, speed = 0;
      if (drag.y < edge) { speed = -Math.ceil((edge - drag.y) / 6); }
      else if (drag.y > window.innerHeight - edge) { speed = Math.ceil((drag.y - (window.innerHeight - edge)) / 6); }
      if (speed) { window.scrollBy(0, speed); }
      requestAnimationFrame(step);
    })();
  }

  function finish(e) {
    if (!drag || (e && e.pointerId !== drag.id)) { return; }
    grid.classList.remove("is-dragging", "is-resizing");
    drag.slot.classList.remove("resizing");
    if (drag.ghost) { drag.ghost.parentNode.removeChild(drag.ghost); }
    drag.slot.classList.remove("dragging");
    drag = null;
    lastDrag = Date.now();
    save();
  }
  document.addEventListener("pointerup", finish);
  document.addEventListener("pointercancel", finish);

  // Touch: pressing a widget for half a second opens the editor (like on a phone's home screen) instead of the system's link menu.
  var hold = null, swallow = false;
  function cancelHold() { if (hold) { clearTimeout(hold.timer); hold = null; } }
  grid.addEventListener("pointerdown", function (e) {
    if (e.pointerType === "mouse" || grid.classList.contains("editing") || (!arrange && !document.getElementById("pe"))) { return; }
    if (!(e.target.closest && e.target.closest(".wd-slot"))) { return; }
    cancelHold();
    hold = { x: e.clientX, y: e.clientY, timer: setTimeout(function () {
      hold = null;
      swallow = true;
      if (arrange) { enter(); } else { pictures(); }
      if (navigator.vibrate) { try { navigator.vibrate(12); } catch (err) { /* no haptics */ } }
    }, 500) };
  });
  document.addEventListener("pointermove", function (e) {
    if (hold && Math.abs(e.clientX - hold.x) + Math.abs(e.clientY - hold.y) > 10) { cancelHold(); }
  });
  ["pointerup", "pointercancel", "scroll"].forEach(function (n) { document.addEventListener(n, cancelHold, true); });
  // The release after the long press must not follow the link under the finger.
  grid.addEventListener("click", function (e) {
    if (!swallow) { return; }
    swallow = false;
    e.preventDefault();
    e.stopPropagation();
  }, true);
  grid.addEventListener("pointerdown", function () { swallow = false; }, true);
})();

// The odometer drums: after the roll-in the last three units of distance tick up to the real value (a few text changes, finished with the roll-in).
(function () {
  var el = Array.prototype.filter.call(document.querySelectorAll(".odo-drum[data-odo]"), function (d) { return d.offsetParent !== null && !d.closest(".odo-flip"); })[0];  // the plate rolls by itself (app.js)
  if (!el || (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches)) { return; }
  var n = parseInt(el.getAttribute("data-odo"), 10), cells = el.querySelectorAll("i");
  if (isNaN(n) || n < 3 || String(n - 3).length !== cells.length) { return; }
  function show(v) { var s = String(v); for (var i = 0; i < cells.length; i++) { cells[i].textContent = s.charAt(i); } }
  show(n - 3);
  var step = 0;
  setTimeout(function tick() { step += 1; show(n - 3 + step); if (step < 3) { setTimeout(tick, 330); } }, 300);  // done about when the roll-in has settled
})();
