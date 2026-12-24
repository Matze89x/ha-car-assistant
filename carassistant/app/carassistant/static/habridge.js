// The page of the Home Assistant plugin (habridge_rows.py, docs/home-assistant.md): a list of rows. One row is open at a time: name, entity of Home Assistant,
// what it says, a Jinja correction, what comes out, the channel of the car. Each row is saved by itself; Save waits until nothing is missing.
(function () {
  var page = document.querySelector("[data-hb]");
  if (!page || !window.fetch) { return; }
  var root = page.getAttribute("data-root"), list = page.querySelector("[data-hb-rows]"), panel = page.querySelector("[data-hb-panel]");
  var T = {};
  ["none", "noha", "all", "failed", "new", "pick", "busy", "unsaved", "saved", "ask", "ask-title", "ask-ok"].forEach(function (k) { T[k] = page.getAttribute("data-" + k) || ""; });
  var PICKABLE = "[data-hb-entity]";  // the field that opens the list of entities
  var active = null, showAll = false, typing = null, asking = 0, checking = 0;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) { n.className = cls; }
    if (text !== undefined && text !== null) { n.textContent = text; }
    return n;
  }
  function q(node, sel) { return node.querySelector(sel); }
  function all(node, sel) { return Array.prototype.slice.call(node.querySelectorAll(sel)); }
  function rowOf(node) { return node.closest("[data-hb-row]"); }
  function formOf(row) { return q(row, "[data-hb-edit]"); }
  function body(row) { return new URLSearchParams(new FormData(formOf(row))); }
  function send(url, data) {
    return fetch(root + url, { method: "POST", body: data, credentials: "same-origin", headers: { "Accept": "application/json", "X-Requested-With": "fetch" } })
      .then(function (r) { return r.json(); });
  }
  function get(url, as) {
    return fetch(root + url, { credentials: "same-origin", headers: { "Accept": as ? "text/html" : "application/json" } })
      .then(function (r) { return r.ok ? r[as || "json"]() : null; });
  }

  // ---- the list of channels: written once on the page, put into the select of the row that opens; what another row or plugin has cannot be chosen
  function channels(row) {
    var select = q(row, "[data-hb-channel]"), old = row.getAttribute("data-hb-row"), value = select.value;
    if (select.getAttribute("data-full")) { return; }
    select.textContent = "";
    select.appendChild(q(page, "template[data-hb-channels]").content.cloneNode(true));
    all(select, "option[value]").forEach(function (o) {
      var used = o.getAttribute("data-used"), taken = o.getAttribute("data-taken");
      if (o.value === old) { return; }  // (its own channel stays chosen, whatever else holds it: the app says so)
      if (taken || used) { o.disabled = true; o.title = taken || o.getAttribute("data-by-row") || T.busy; }
    });
    select.value = value;
    select.setAttribute("data-full", "1");
  }

  // a button press and the position have nothing a correction could change
  function jinjaField(row, key) { q(row, "[data-hb-jinjaf]").hidden = key.indexOf("wb_") === 0 || key === "position"; }
  // what stands in the fields under More options, so that another channel keeps what both have
  function typed(holder) {
    var out = {};
    all(holder, "input[name], select[name]").forEach(function (f) { out[f.name] = f.type === "checkbox" ? f.checked : f.value; });
    return out;
  }
  function refill(holder, values) {
    all(holder, "input[name], select[name]").forEach(function (f) {
      if (!(f.name in values)) { return; }
      if (f.type === "checkbox") { f.checked = values[f.name]; return; }
      if (f.tagName === "SELECT" && !Array.prototype.some.call(f.options, function (o) { return o.value === values[f.name]; })) { return; }
      f.value = values[f.name];
    });
  }

  function fill(holder, nodes) {
    holder.textContent = "";
    nodes.forEach(function (n) { holder.appendChild(n); });
  }

  // old fields that have no expression are sent along - until the entity or the correction is another one
  function kept(row) {
    var entity = q(row, "[data-hb-entity]"), jinja = q(row, "input[name=jinja]");
    var other = entity.value !== entity.defaultValue || (!!jinja && jinja.value !== jinja.defaultValue);
    all(row, "[data-hb-keep]").forEach(function (f) { f.disabled = other; });
  }
  // the attributes the entity has, as the expression reads them
  function attributes(row, names) {
    var line = q(row, "[data-hb-attrs]");
    if (!line) { return; }
    if (line.getAttribute("data-names") === (names || []).join(" ")) { return; }  // (the same buttons stay: a keyboard may stand on one)
    line.setAttribute("data-names", (names || []).join(" "));
    line.textContent = "";
    (names || []).forEach(function (n) {
      var b = el("button", "hb-attr-add", "attr['" + n + "']");
      b.type = "button";
      b.setAttribute("data-hb-add-attr", n);
      line.appendChild(b);
    });
    line.hidden = !(names || []).length;
  }

  // ---- one row is open; closing gives up what was not saved
  function close() { panel.hidden = true; active = null; }
  function fold(row, open) {
    row.classList.toggle("is-open", open);
    q(row, ".it-more").setAttribute("aria-expanded", open ? "true" : "false");
  }
  function shut() {
    close();
    all(list, "[data-hb-row].is-open").forEach(function (row) {
      if (!row.getAttribute("data-hb-row")) { row.remove(); return; }
      var channel = q(row, "[data-hb-channel]");
      if (row.hbSaved) { fill(q(row, "[data-hb-opts]"), row.hbSaved); row.hbSaved = null; }  // (before the reset: it puts these fields back, too)
      formOf(row).reset();
      channel.value = row.getAttribute("data-hb-row");
      if (channel._show) { channel._show(); }
      jinjaField(row, channel.value);
      options(q(row, "[data-hb-entity]"));
      kept(row);
      q(row, "[data-hb-title]").textContent = q(row, 'input[name="name"]').value;
      q(row, "[data-hb-save]").disabled = true;
      q(row, "[data-hb-note]").textContent = "";
      fold(row, false);
    });
  }
  function open(row) {
    shut();
    channels(row);
    fold(row, true);
    if (window.carPick) { window.carPick(row); }  // (the list of channels with its icons, static/fields.js)
    row.hbChannel = q(row, "[data-hb-channel]").value;
    row.hbTyped = {};
    row.setAttribute("data-first", body(row).toString());
    check(row);
  }

  // ---- what the open row says
  function check(row) {
    if (!row.isConnected || !row.classList.contains("is-open")) { return; }
    kept(row);
    var mine = ++checking;
    send("/row/preview", body(row)).then(function (data) {
      if (mine !== checking || !data.ok || !row.classList.contains("is-open")) { return; }
      var note = q(page, "[data-hb-noha]");
      if (note) { note.hidden = data.ha !== false; }
      var out = q(row, "[data-hb-out]");
      q(row, "[data-hb-raw]").textContent = data.raw || "–";
      attributes(row, data.attrs);
      out.textContent = (data.result.text || "–") + (data.result.from ? " (" + data.result.from + ")" : "");
      out.setAttribute("data-level", data.result.level);
      var same = body(row).toString() === row.getAttribute("data-first") && row.getAttribute("data-hb-row");
      var empty = !row.getAttribute("data-hb-row") && !q(row, 'input[name="name"]').value.trim() && !q(row, "[data-hb-entity]").value.trim();
      q(row, "[data-hb-save]").disabled = !!(data.wrong || same);
      q(row, "[data-hb-note]").textContent = empty ? "" : (data.wrong || (same ? "" : T.unsaved));
    }).catch(function () { /* the row stays as it is */ });
  }
  function later(row) { row.hbHold = false; clearTimeout(typing); typing = setTimeout(function () { check(row); }, 350); }

  // ---- the list of entities (and of the attributes of the chosen one)
  function ask() {
    if (!active) { return; }
    var mine = ++asking, typed = active.value.trim(), row = rowOf(active), url;
    {  // the likeliest for the channel of the row; a row without a channel gets every entity
      var slot = q(row, "[data-hb-channel]").value.split(".")[0];
      url = "/entities?slot=" + encodeURIComponent(slot) + "&all=" + (showAll ? 1 : 0) + "&q=" + encodeURIComponent(typed === active.defaultValue.trim() ? "" : typed);
    }
    get(url).then(function (data) {
      if (mine !== asking || !data || !active) { return; }
      draw(data.entities, data.ha, typed, !!q(row, "[data-hb-channel]").value);
    }).catch(function () { /* the list stays as it is */ });
  }
  function draw(entries, ha, typed, ranked) {
    panel.textContent = "";
    var box = el("div", "hb-list-opts");
    (entries || []).forEach(function (e) {
      var b = el("button", "hb-opt");
      b.type = "button"; b.setAttribute("role", "option"); b.setAttribute("data-id", e.id);
      var names = el("span", "hb-on");
      names.appendChild(el("b", "", e.name || e.id));
      if (e.name) { names.appendChild(el("small", "", e.id)); }
      var where = [e.device, e.area].filter(function (x, i, a) { return x && a.indexOf(x) === i; }).join(" · ");
      if (where) { names.appendChild(el("small", "hb-ctx", where)); }
      b.appendChild(names);
      b.appendChild(el("i", "", (e.state + (e.unit ? " " + e.unit : "")).trim()));
      box.appendChild(b);
    });
    if (!(entries || []).length) { box.appendChild(el("p", "hint hb-none", ha === false ? T.noha : T.none)); }
    panel.appendChild(box);
    if (!ranked) { return; }
    var foot = el("label", "check hb-all"), tick = document.createElement("input");
    tick.type = "checkbox"; tick.checked = showAll;
    tick.addEventListener("change", function () { showAll = tick.checked; ask(); if (active) { active.focus(); } });
    foot.appendChild(tick);
    foot.appendChild(el("span", "", T.all));
    panel.appendChild(foot);
  }
  function show(input) {
    active = input;
    var holder = input.closest(".hb-fld");
    if (panel.previousElementSibling !== holder) { holder.insertAdjacentElement("afterend", panel); }
    panel.hidden = false;
    ask();
  }
  // the list closes when the person goes elsewhere: by Tab, or with a tap outside the block of the plugin
  page.addEventListener("focusout", function (e) {
    var to = e.relatedTarget;
    if (active && e.target === active && to && !to.closest(".hb-fld, [data-hb-panel]")) { close(); }
  });
  document.addEventListener("click", function (e) { if (active && e.target.isConnected && !page.contains(e.target)) { close(); } });
  function options(input) {
    var more = q(rowOf(input), ".hb-opts");
    if (more) { more.hidden = !q(rowOf(input), "[data-hb-entity]").value.trim(); }
  }

  panel.addEventListener("mousedown", function (e) { e.preventDefault(); });  // choosing must not take the focus from the field first
  panel.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest(".hb-opt");
    if (!b || !active) { return; }
    var input = active, row = rowOf(input);
    e.stopPropagation();
    input.value = b.getAttribute("data-id");
    close();
    options(input);
    check(row);
  });
  page.addEventListener("focusin", function (e) { if (e.target.matches && e.target.matches(PICKABLE) && active !== e.target) { show(e.target); } });
  page.addEventListener("input", function (e) {
    var row = rowOf(e.target);
    if (!row) { return; }
    if (e.target.name === "name") { q(row, "[data-hb-title]").textContent = e.target.value.trim() || T["new"]; }
    if (e.target.matches(PICKABLE)) {
      options(e.target);
      if (active !== e.target) { show(e.target); } else { asking_later(); }
    }
    later(row);
  });
  var listTimer = null;
  function asking_later() { clearTimeout(listTimer); listTimer = setTimeout(ask, 250); }
  page.addEventListener("change", function (e) {
    var row = rowOf(e.target);
    if (e.target.hasAttribute("data-hb-every")) {
      send("/every", new URLSearchParams({ every: e.target.value })).catch(function () { /* stays */ });
      return;
    }
    if (!row) { return; }
    if (e.target.hasAttribute("data-hb-channel")) {  // the fields under More options belong to the channel
      var select = e.target, key = select.value, holder = q(row, "[data-hb-opts]"), from = row.hbChannel;
      if (holder.contains(panel)) { close(); page.appendChild(panel); }  // (the list of attributes must not go with the fields)
      var before = typed(holder);
      Object.keys(before).forEach(function (name) { row.hbTyped[name] = before[name]; });
      var put = function (nodes) {
        var keeps = all(holder, "[data-hb-keep]");  // (what stands for older settings goes with the row to every channel)
        if (!row.hbSaved) { row.hbSaved = Array.prototype.slice.call(holder.childNodes); }  // (the saved channel's fields themselves, kept for the way back)
        fill(holder, nodes);
        keeps.forEach(function (input) {
          var box = q(holder, ".hb-opts");
          if (box && !q(box, '[data-hb-keep][name="' + input.name + '"]')) { box.appendChild(input.cloneNode(true)); }
        });
        refill(holder, row.hbTyped);
        row.hbChannel = key;
        jinjaField(row, key);
        options(q(row, "[data-hb-entity]"));
        check(row);
      };
      if (key === row.getAttribute("data-hb-row") && row.hbSaved) { put(row.hbSaved); return; }
      if (!key) { put([]); return; }
      var failed = function () {  // the channel stays what it was, with its fields
        if (select.value !== key) { return; }
        select.value = from;
        if (select._show) { select._show(); }
        row.hbHold = true;
        q(row, "[data-hb-note]").textContent = T.failed;
      };
      get("/row/options?channel=" + encodeURIComponent(key), "text").then(function (html) {
        if (select.value !== key) { return; }
        if (html === null) { failed(); return; }
        var box = document.createElement("div");
        box.innerHTML = html;
        put(Array.prototype.slice.call(box.childNodes));
      }).catch(failed);
      return;
    }
    later(row);
  });
  page.addEventListener("submit", function (e) {
    e.preventDefault();
    var row = rowOf(e.target), save = q(row, "[data-hb-save]");
    if (save.disabled) { return; }
    save.disabled = true;
    row.hbHold = true;  // (the poll leaves the button and the note alone until the person touches the row again)
    checking += 1;
    send("/row", body(row)).then(function (data) {
      if (data.ok) { location.reload(); return; }
      var first = data.errors && Object.keys(data.errors)[0];
      q(row, "[data-hb-note]").textContent = first ? data.errors[first] : T.failed;
      save.disabled = false;
    }).catch(function () { save.disabled = false; q(row, "[data-hb-note]").textContent = T.failed; });
  });
  page.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && active) { close(); }
    if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); }
    if (e.key === "ArrowDown" && active && e.target === active) { var first = q(panel, ".hb-opt"); if (first) { e.preventDefault(); first.focus(); } }
  });
  panel.addEventListener("keydown", function (e) {
    var cur = document.activeElement;
    if (!cur || !cur.classList.contains("hb-opt")) { return; }
    if (e.key === "ArrowDown" && cur.nextElementSibling) { e.preventDefault(); cur.nextElementSibling.focus(); }
    if (e.key === "ArrowUp") { e.preventDefault(); if (cur.previousElementSibling) { cur.previousElementSibling.focus(); } else if (active) { active.focus(); } }
  });
  page.addEventListener("click", function (e) {
    if (!e.target.closest) { return; }
    var pick = e.target.closest("[data-hb-pick]");
    if (pick) {
      var input = q(pick.closest(".hb-fld"), PICKABLE), was = active === input;
      input.focus();
      if (was) { close(); } else if (active !== input) { show(input); }
      return;
    }
    if (active && !e.target.closest(".hb-fld, [data-hb-panel]")) { close(); }
    if (e.target.closest("[data-hb-head], [data-hb-add]")) { e.stopPropagation(); }  // (static/fields.js listens to these classes on the document)
    if (e.target.closest("[data-hb-head]")) {
      var row = rowOf(e.target);
      if (row.classList.contains("is-open")) { shut(); } else { open(row); }
      return;
    }
    if (e.target.closest("[data-hb-add]")) {
      shut();
      var fresh = q(page, "template[data-hb-new]").content.firstElementChild.cloneNode(true);
      list.appendChild(fresh);
      open(fresh);
      q(fresh, 'input[name="name"]').focus();
      fresh.scrollIntoView({ block: "nearest" });
      return;
    }
    var attr = e.target.closest("[data-hb-add-attr]");
    if (attr) {  // the attribute takes the place of what the expression read so far
      var field = q(rowOf(attr), "input[name=jinja]"), piece = "attr['" + attr.getAttribute("data-hb-add-attr") + "']";
      var had = field.value.trim(), made = had ? had.replace(/attr\['[A-Za-z0-9_]+'\]|\bvalue\b/g, piece) : piece;  // (every place that reads it)
      if (made.length <= field.maxLength) { field.value = made; field.dispatchEvent(new Event("input", { bubbles: true })); }
      return;
    }
    var del = e.target.closest("[data-hb-del]");
    if (del) {
      var gone = rowOf(del), key = gone.getAttribute("data-hb-row");
      var failed = function () { gone.hbHold = true; checking += 1; q(gone, "[data-hb-note]").textContent = T.failed; };
      var really = function () {
        if (!key) { close(); gone.remove(); return; }
        send("/row/delete", new URLSearchParams({ old: key })).then(function (data) { if (data.ok) { location.reload(); } else { failed(); } }).catch(failed);
      };
      if (window.carAsk) { window.carAsk(T.ask, really, T["ask-title"], T["ask-ok"]); } else if (window.confirm(T.ask)) { really(); }
    }
  });

  // ---- the car moves on: the closed rows say what Home Assistant says now, the open one is read again
  setInterval(function () {
    if (document.hidden) { return; }
    var openRow = q(list, "[data-hb-row].is-open");
    if (openRow && !active && !openRow.hbHold) { check(openRow); }
    get("/rows").then(function (data) {
      if (!data) { return; }
      var trip = q(list, "[data-hb-trip]");
      if (trip && data.trip) {
        trip.setAttribute("data-level", data.trip.level);
        q(trip, ".av-dot").className = "av-dot" + (data.trip.level === "idle" ? "" : " " + data.trip.level);
        q(trip, "b").textContent = data.trip.text;
      }
      all(list, "[data-hb-row]").forEach(function (row) {
        var info = data.rows[row.getAttribute("data-hb-row")], line = q(row, ":scope > [data-hb-status]");
        if (!info || !line) { return; }
        line.setAttribute("data-level", info.level);
        q(line, ".av-dot").className = "av-dot" + (info.level === "idle" ? "" : " " + info.level);
        q(line, "b").textContent = info.text;
        var small = q(line, "small");
        if (small) { small.textContent = info.from; } else if (info.from) { line.appendChild(el("small", "", info.from)); }
      });
    }).catch(function () { /* next time */ });
  }, 2000);  // (what the live connection heard is on the page at once)
})();
