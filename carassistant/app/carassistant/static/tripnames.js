// The window of the categories / drivers of the log book (templates/_tripform.html): add, rename and delete the entries a trip's field offers. Everything goes by
// fetch, so what was typed into the form of the trip behind the window stays; the fields are brought up to date in place. An entry is a VALUE (what a trip holds)
// and a name (what it is called; the two differ for the built-in categories only). Deleting only takes an entry off the list: a drive saved with it keeps showing
// it in its field until it is saved with another.
// Each entry has a star: the usual driver / category of the car (one per list; a click on the chosen star takes it back). While drives of the car do not carry it yet,
// the server asks first whether all of them are meant, or only the new ones.
(function () {
  if (!window.fetch) { return; }
  var low = function (s) { return String(s || "").replace(/\s+/g, " ").trim().toLocaleLowerCase(); };  // (as the server does: tripnames.same)
  var find = function (el, sel) { return el && el.closest ? el.closest(sel) : null; };

  function fill(text, name) { return text.split("{name}").join(name); }

  function row(dlg, value, name) {
    var li = dlg.querySelector("template[data-tn-row]").content.firstElementChild.cloneNode(true);
    li.setAttribute("data-value", value);
    li.setAttribute("data-name", name);
    li.querySelector(".nm-t").textContent = name;
    [["[data-tn-rename]", "data-rename"], ["[data-tn-delete]", "data-delete"]].forEach(function (pair) {
      var b = li.querySelector(pair[0]), word = fill(dlg.getAttribute(pair[1]), name);
      b.setAttribute("aria-label", word);
      b.setAttribute("title", word);
    });
    var bin = li.querySelector("[data-tn-delete]"), fixed = [];
    try { fixed = JSON.parse(dlg.getAttribute("data-fixed") || "[]"); } catch (e) { fixed = []; }
    bin.disabled = fixed.indexOf(value) >= 0;  // a user of the app stays on the list
    if (bin.disabled) {
      var why = fill(dlg.getAttribute("data-fixed-one"), name);
      bin.setAttribute("aria-label", why);
      bin.setAttribute("title", why);
    }
    var star = li.querySelector("[data-tn-star]"), on = !!value && low(value) === low(dlg.getAttribute("data-usual"));
    var said = fill(dlg.getAttribute(on ? "data-usual-unset" : "data-usual-set"), name);
    star.setAttribute("aria-pressed", on ? "true" : "false");
    star.setAttribute("aria-label", said);
    star.setAttribute("title", said);
    return li;
  }

  function list(dlg, items) {
    var ul = dlg.querySelector(".tn-list");
    ul.textContent = "";
    items.forEach(function (item) { ul.appendChild(row(dlg, item[0], item[1])); });
    dlg.querySelector(".tn-none").hidden = items.length > 0;
  }

  function listed(dlg) {
    return Array.prototype.map.call(dlg.querySelectorAll(".tn-list > li"), function (li) {
      var input = li.querySelector("input");
      return [li.getAttribute("data-value"), input ? li.getAttribute("data-was") : li.getAttribute("data-name")];
    });
  }

  function say(dlg, text, bad) {
    var p = dlg.querySelector(".tn-msg");
    p.textContent = text || "";
    p.classList.toggle("warn-text", !!bad);
  }

  function option(select, value) {
    return Array.prototype.filter.call(select.options, function (o) { return o.value !== "" && low(o.value) === low(value); })[0];
  }

  // a new option at its place in the order of the list (what is off the list but still shown stays at the end)
  function place(select, value, name, items) {
    var order = items.map(function (item) { return low(item[0]); }), at = order.indexOf(low(value));
    var next = Array.prototype.filter.call(select.options, function (o) { return o.value !== "" && order.indexOf(low(o.value)) > at; })[0];
    select.add(new Option(name, value), next || null);
  }

  // every field of this list on the page: an entry renamed (``old`` = its value before), new, or gone
  function fields(kind, action, a, old) {
    Array.prototype.forEach.call(document.querySelectorAll('select[data-tn="' + kind + '"]'), function (select) {
      var was = select.form && select.form.querySelector('input[name="was_' + kind + '"]');
      var has = option(select, action === "rename" ? old : a.value);
      if (action === "delete") {
        if (!has) { return; }
        if (kind === "driver") {  // (any name may stand on a trip: what is chosen here stays)
          if (!has.selected && !has.defaultSelected) { has.remove(); }
          return;
        }
        if (was && low(was.value) === low(has.value)) { return; }  // (what the drive was saved with stays until another is saved)
        var chosen = has.selected;
        has.remove();
        if (chosen) {
          var back = option(select, was && was.value ? was.value : a["default"]);
          if (back) { back.selected = true; }
        }
        return;
      }
      if (action === "rename" && has) {
        has.value = a.value;
        has.textContent = a.name;
        if (was && low(was.value) === low(old)) { was.value = a.value; }  // (the trips are renamed already: the untouched field stays untouched)
      }
      if (!option(select, a.value)) { place(select, a.value, a.name, a.items); }
    });
  }

  function choose(dlg, value) {
    var select = document.getElementById(dlg.__opener || "");
    if (!select) { return; }
    var found = option(select, value);
    if (found) { found.selected = true; select.dispatchEvent(new Event("change", { bubbles: true })); }
  }

  function post(dlg, url, data, done) {
    if (dlg.__busy) { return; }
    dlg.__busy = true;
    fetch(url, { method: "POST", body: new URLSearchParams(data), credentials: "same-origin" })
      .then(function (r) { return r.json().then(function (a) { return { ok: r.ok, a: a }; }); })
      .then(function (got) {
        dlg.__busy = false;
        if (!got.ok) { say(dlg, got.a.message || dlg.getAttribute("data-failed"), true); return; }
        done(got.a);
      })
      .catch(function () { dlg.__busy = false; say(dlg, dlg.getAttribute("data-failed"), true); });
  }

  function send(dlg, data, done) {
    post(dlg, dlg.getAttribute("data-post"), data, function (a) {
      var usual = dlg.getAttribute("data-usual");  // (the usual one is renamed or taken off with its entry)
      if (usual && data.action === "rename" && low(data.old) === low(usual)) { dlg.setAttribute("data-usual", a.value); }
      if (usual && data.action === "delete" && low(data.name) === low(usual)) { dlg.setAttribute("data-usual", ""); }
      if (a["default"] && dlg.getAttribute("data-usual")) { a["default"] = dlg.getAttribute("data-usual"); }  // (what a field falls back to on this car)
      dlg.setAttribute("data-fixed", JSON.stringify(a.fixed || []));
      list(dlg, a.items);
      say(dlg, a.message);
      done(a);
    });
  }

  // nothing was typed or chosen in this field of the trip since the page was drawn
  function untouched(el) {
    if (el.tagName === "SELECT") {
      var drawn = Array.prototype.some.call(el.options, function (o) { return o.defaultSelected; });
      return drawn ? el.options[el.selectedIndex].defaultSelected : el.selectedIndex <= 0;
    }
    if (el.type === "checkbox" || el.type === "radio") { return el.checked === el.defaultChecked; }
    return el.type === "hidden" || el.type === "submit" || el.type === "button" || el.value === el.defaultValue;
  }

  // the fields follow the choice of the usual one: a new drive takes it, a drive there is only when all of them were written
  // (``former`` given: the usual one was taken back, only a field that shows it goes back to ``value``, which may be nobody)
  function usualField(kind, value, all, former) {
    Array.prototype.forEach.call(document.querySelectorAll('select[data-tn="' + kind + '"]'), function (select) {
      var was = select.form && select.form.querySelector('input[name="was_' + kind + '"]');
      var found = value ? option(select, value) : select.querySelector('option[value=""]');
      if (former !== undefined && low(select.value) !== low(former)) { return; }
      if (!found || (was && !all) || !untouched(select)) { return; }
      Array.prototype.forEach.call(select.options, function (o) { o.defaultSelected = o === found; });
      found.selected = true;
      if (was) { was.value = found.value; was.defaultValue = found.value; }
    });
  }

  function usual(dlg, value, past, row, keys) {
    post(dlg, dlg.getAttribute("data-usual-post"), { name: value, past: past }, function (a) {
      if (a.ask) {
        var all = function () { usual(dlg, value, "all", row, keys); }, fresh = function () { usual(dlg, value, "new", row, keys); };
        if (window.carAsk) { window.carAsk(a.ask, all, a.title, a.yes, { label: a.no, done: fresh }); } else { (window.confirm(a.ask) ? all : fresh)(); }
        return;
      }
      dlg.setAttribute("data-usual", a.value);
      list(dlg, listed(dlg));
      say(dlg, a.message);
      var kind = dlg.getAttribute("data-tn-dlg");
      if (a.value) { usualField(kind, a.value, past === "all"); } else if (a.former) { usualField(kind, a.fallback, false, a.former); }
      if (a.changed) { dlg.__stale = true; }  // (the page behind shows the names of before: it is drawn anew when the window closes)
      var li = shown(dlg, row);
      if (li && keys) { li.querySelector("[data-tn-star]").focus(); }  // (a finger needs no ring around the star)
    });
  }

  document.addEventListener("close", function (e) {  // (does not bubble: heard on the way down)
    var dlg = e.target;
    if (!dlg || !dlg.__stale) { return; }
    dlg.__stale = false;
    var typed = Array.prototype.some.call(document.querySelectorAll("form.tp-form"), function (form) {
      return !Array.prototype.every.call(form.elements, untouched);
    });
    if (typed) { return; }  // what was typed counts more than the list behind being up to date
    var add = document.getElementById("trip-add");
    if (add && !add.hidden) { location.hash = "trip-add"; }  // (the open form of a new drive opens again)
    location.reload();
  }, true);

  function shown(dlg, value) { return dlg.querySelector('li[data-value="' + CSS.escape(value) + '"]'); }

  function restore(li) {
    var dlg = find(li, "dialog"), fresh = row(dlg, li.getAttribute("data-value"), li.getAttribute("data-was"));
    li.replaceWith(fresh);
    fresh.querySelector("[data-tn-rename]").focus();
  }

  document.addEventListener("click", function (e) {
    var opener = find(e.target, "[data-tn-open]");
    if (opener) {
      var win = document.getElementById(opener.getAttribute("data-open"));
      if (win) {
        win.__opener = opener.getAttribute("data-tn-open");
        list(win, listed(win));  // (an edit left open is closed)
        say(win, "");
        win.querySelector(".tn-add").reset();
      }
      return;
    }
    var dlg = find(e.target, "dialog[data-tn-dlg]");
    if (!dlg) { return; }
    var kind = dlg.getAttribute("data-tn-dlg"), li = find(e.target, "li[data-value]");
    if (find(e.target, "[data-tn-rename]")) {
      var value = li.getAttribute("data-value");
      Array.prototype.forEach.call(dlg.querySelectorAll(".tn-edit"), function (f) { restore(f.closest("li")); });
      li = shown(dlg, value);
      var edit = dlg.querySelector("template[data-tn-edit]").content.firstElementChild.cloneNode(true), name = li.getAttribute("data-name");
      edit.setAttribute("data-value", value);
      edit.setAttribute("data-was", name);
      var input = edit.querySelector("input");
      input.value = name;
      input.setAttribute("aria-label", fill(dlg.getAttribute("data-rename"), name));
      li.replaceWith(edit);
      input.focus();
      input.select();
      say(dlg, "");
    } else if (find(e.target, "[data-tn-star]")) {
      var chosen = find(e.target, "[data-tn-star]").getAttribute("aria-pressed") === "true";
      usual(dlg, chosen ? "" : li.getAttribute("data-value"), "", li.getAttribute("data-value"), e.detail === 0);
    } else if (find(e.target, "[data-tn-cancel]")) {
      restore(li);
    } else if (find(e.target, "[data-tn-delete]")) {
      var gone = li.getAttribute("data-value");
      var go = function () {
        send(dlg, { action: "delete", name: gone }, function (a) {
          fields(kind, "delete", a);
          dlg.querySelector(".tn-add input[name=name]").focus();
        });
      };
      if (window.carAsk) { window.carAsk(fill(dlg.getAttribute("data-ask"), li.getAttribute("data-name")), go, null, dlg.getAttribute("data-yes")); } else { go(); }
    }
  });

  document.addEventListener("keydown", function (e) {  // Escape in a name that is being changed: only the change is given up, not the whole window
    var form = e.key === "Escape" && find(e.target, ".tn-edit");
    if (form) { e.preventDefault(); e.stopPropagation(); restore(form.closest("li")); }
  });

  document.addEventListener("submit", function (e) {
    var form = e.target, dlg = find(form, "dialog[data-tn-dlg]");
    if (!dlg) { return; }
    e.preventDefault();
    var kind = dlg.getAttribute("data-tn-dlg"), input = form.querySelector("input[name=name]");
    if (form.classList.contains("tn-edit")) {
      var old = form.closest("li").getAttribute("data-value");
      send(dlg, { action: "rename", old: old, name: input.value }, function (a) {
        fields(kind, "rename", a, old);
        var li = shown(dlg, a.value);
        if (li) { li.querySelector("[data-tn-rename]").focus(); }
      });
    } else {
      send(dlg, { action: "add", name: input.value }, function (a) {
        form.reset();
        fields(kind, "add", a);
        choose(dlg, a.value);
      });
    }
  });
})();
