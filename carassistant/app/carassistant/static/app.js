// Confirmation dialog for destructive forms (inline handlers are blocked by the CSP): an in-app dialog, the browser's confirm() as fallback.
(function () {
  // Registered ONCE and kept over instant page changes (softnav.js): after one the page scripts run again only when they have loaded, and a delete button tapped
  // before that was sent without its question.
  if (window.__caAsks) { return; }
  window.__caAsks = true;
  var ca = window.__ca, kept = ca && ca.keep;
  if (ca) { ca.keep = true; }
  var pending = null;
  // "Done at 187.108 km on 22.12.2026? Then due again at 202.108 km or on 22.12.2027." - the words come from the page, the numbers from the field and today
  function doneMessage(form) {
    var t = {}, lang = document.documentElement.lang || undefined, now = new Date();
    try { t = JSON.parse(form.getAttribute("data-done-tpl") || "{}"); } catch (e) { return ""; }
    var km = parseInt(String(form.elements.km ? form.elements.km.value : "").replace(/[^0-9]/g, ""), 10), day = now.toLocaleDateString(lang);
    var fill = function (text, vars) { return String(text).replace(/\{(\w+)\}/g, function (m, k) { return vars[k] == null ? "" : vars[k]; }); };
    var head = isNaN(km) ? fill(t.head_none, { date: day }) : fill(t.head, { km: km.toLocaleString(lang), u: t.unit || "", date: day });
    var next = [];
    if (t.interval_km && !isNaN(km)) { next.push(fill(t.next_km, { km: (km + t.interval_km).toLocaleString(lang), u: t.unit || "" })); }
    if (t.interval_months) {  // the day of the server (summary.add_months): 31 August and six months is the last of February, not 3 March
      var due = new Date(now.getFullYear(), now.getMonth() + t.interval_months, 1);
      due.setDate(Math.min(now.getDate(), new Date(due.getFullYear(), due.getMonth() + 1, 0).getDate()));
      next.push(fill(t.next_date, { date: due.toLocaleDateString(lang) }));
    }
    return head + (next.length ? " " + fill(t.next, { parts: next.join(t.or || " or ") }) : "");
  }
  document.addEventListener("submit", function (event) {
    var form = event.target, sub = event.submitter, message = (sub && sub.getAttribute && sub.getAttribute("data-confirm")) || (form && form.getAttribute && form.getAttribute("data-confirm"));
    if (form && form.hasAttribute && form.hasAttribute("data-done-tpl")) { message = doneMessage(form); }  // a job is marked done: the question says what that resets, from the km in the field
    if (!message) { return; }
    if (form.__confirmed) { form.__confirmed = false; return; }
    event.preventDefault();
    var dlg = document.getElementById("cdlg");
    if (!dlg || !dlg.showModal) {
      if (window.confirm(message)) { form.__confirmed = true; form.submit(); }
      return;
    }
    var ok = document.getElementById("cdlg-ok"), danger = form.getAttribute("data-confirm-ok");
    document.getElementById("cdlg-m").textContent = message;
    var heading = document.getElementById("cdlg-title");
    if (heading) { heading.textContent = form.getAttribute("data-confirm-title") || heading.getAttribute("data-default"); }
    ok.textContent = danger || ok.getAttribute("data-default");
    ok.classList.toggle("danger", !!danger);
    second(null);
    pending = { form: form, submitter: event.submitter || null };
    dlg.showModal();
    ok.focus();
  });
  function second(other) {  // a second answer beside OK and Cancel (``{label, done}``), there only when a question has one
    var no = document.getElementById("cdlg-no");
    if (no) { no.hidden = !other; no.textContent = other ? other.label : ""; }
  }
  window.carAsk = function (message, done, title, danger, other) {  // the same window for a button that is no form (an own row of a list)
    var dlg = document.getElementById("cdlg");
    if (!dlg || !dlg.showModal) { if (window.confirm(message)) { done(); } return; }
    var ok = document.getElementById("cdlg-ok"), heading = document.getElementById("cdlg-title");
    document.getElementById("cdlg-m").textContent = message;
    if (heading) { heading.textContent = title || heading.getAttribute("data-default"); }
    ok.textContent = danger || ok.getAttribute("data-default"); ok.classList.toggle("danger", !!danger);
    second(other);
    pending = { done: done, other: other && other.done };
    dlg.showModal(); (other ? document.getElementById("cdlg-no") || ok : ok).focus();  // (a repeated Enter must not take the answer that writes)
  };
  document.addEventListener("change", function (event) {  // a switch that asks before it goes OFF (``confirm_off`` of a setting)
    var box = event.target;
    if (!box || !box.getAttribute || box.type !== "checkbox" || box.checked || !box.getAttribute("data-confirm-off")) { return; }
    if (box.__off) { box.__off = false; return; }
    event.stopImmediatePropagation();  // nobody else hears of it before the person has said yes
    box.checked = true;  // stays on until the person says yes
    window.carAsk(box.getAttribute("data-confirm-off"), function () {
      box.__off = true; box.checked = false;
      box.dispatchEvent(new Event("change", { bubbles: true }));
    }, null, null);
  }, true);
  document.addEventListener("click", function (event) {
    var dlg = document.getElementById("cdlg");
    if (!dlg || !event.target) { return; }
    if (event.target === dlg || (event.target.closest && event.target.closest("#cdlg [data-cancel]"))) { dlg.close(); pending = null; return; }
    if (event.target.id === "cdlg-no" && pending && pending.other) { var no = pending.other; pending = null; dlg.close(); no(); return; }
    if (event.target.id === "cdlg-ok" && pending) {
      var p = pending; pending = null; dlg.close();
      if (p.done) { p.done(); return; }
      p.form.__confirmed = true;
      if (p.form.requestSubmit) { p.form.requestSubmit(p.submitter); } else { p.form.submit(); }
    }
  });
  if (ca) { ca.keep = kept; }
})();

// The warning before the fault memory of a control unit is cleared (a form with data-cmd-dialog, Diagnosis tab): a window that names the unit and its codes, and the button that
// does it counts 3, 2, 1 before it can be pressed - "Cancel" has the focus. The window is the QUESTION OF THE SERVER (the same one it asks on a page without scripting, fetched with
// ?fragment=1; the server checks the unit again when the command comes). Anything unexpected falls back to that page: the form is simply sent.
(function () {
  var timer = null, form = null;
  function stop() { if (timer) { window.clearInterval(timer); timer = null; } }
  function button(text, cls) {
    var b = document.createElement("button");
    b.type = "button"; b.className = cls; b.textContent = text;
    return b;
  }
  function open(source, html) {
    var dlg = document.getElementById("cmdlg");
    if (!dlg) {
      dlg = document.createElement("dialog");
      dlg.id = "cmdlg"; dlg.className = "vsw cdlg cmdlg"; dlg.setAttribute("aria-labelledby", "cmdlg-t");
      dlg.addEventListener("close", function () { stop(); form = null; });
      document.body.appendChild(dlg);
    }
    var card = document.createElement("div");
    card.className = "cdlg-card";
    card.innerHTML = html;  // the server's own markup (escaped there), never a page of anybody else
    var q = card.querySelector(".cmd-q");
    if (!q) { throw new Error("no question"); }
    var actions = document.createElement("div");
    actions.className = "cdlg-actions";
    var cancel = button(q.getAttribute("data-cancel-label") || "OK", "button");
    cancel.setAttribute("data-cancel", "");
    actions.appendChild(cancel);
    var label = q.getAttribute("data-ok"), yes = null, left = parseInt(q.getAttribute("data-wait"), 10) || 3;
    if (label) {
      yes = button(label, "button primary danger");
      yes.setAttribute("data-yes", ""); yes.disabled = true;
      actions.appendChild(yes);
    }
    card.appendChild(actions);
    dlg.textContent = "";
    dlg.appendChild(card);
    stop(); form = source;
    dlg.showModal();
    cancel.focus();
    if (yes) {
      var show = function () { yes.textContent = left > 0 ? label + " (" + left + ")" : label; yes.disabled = left > 0; };
      show();
      yes.style.minWidth = yes.offsetWidth + "px";  // (the button does not change its width while it counts)
      timer = window.setInterval(function () { left -= 1; show(); if (left <= 0) { stop(); } }, 1000);
    }
  }
  document.addEventListener("submit", function (event) {
    var f = event.target;
    if (!f || !f.hasAttribute || !f.hasAttribute("data-cmd-dialog")) { return; }
    if (f.__confirmed) { f.__confirmed = false; return; }
    if (!window.fetch || !window.HTMLDialogElement || !document.body.appendChild) { return; }  // the page of the server asks
    event.preventDefault();
    var url = new URL(f.getAttribute("action"), window.location.href);
    new FormData(f).forEach(function (value, key) { if (key !== "confirmed") { url.searchParams.set(key, value); } });
    url.searchParams.set("fragment", "1");
    window.fetch(url.toString(), { credentials: "same-origin", headers: { "X-Requested-With": "fetch" } })
      .then(function (r) { if (!r.ok) { throw new Error(String(r.status)); } return r.text(); })
      .then(function (html) { open(f, html); })
      .catch(function () { f.submit(); });  // (no event, no loop: the server answers with its own page of the question)
  });
  document.addEventListener("click", function (event) {
    var dlg = document.getElementById("cmdlg"), t = event.target;
    if (!dlg || !dlg.open || !t) { return; }
    if (t === dlg || (t.closest && t.closest("#cmdlg [data-cancel]"))) { dlg.close(); return; }
    var yes = t.closest && t.closest("#cmdlg [data-yes]");
    if (yes && !yes.disabled && form) {
      var f = form, said = document.createElement("input");
      dlg.close();
      said.type = "hidden"; said.name = "confirmed"; said.value = "1";
      f.appendChild(said);
      f.__confirmed = true;
      if (f.requestSubmit) { f.requestSubmit(); } else { f.submit(); }
    }
  });
})();

// Switches (modules): submit the surrounding form as soon as the checkbox changes (inline handlers are blocked by the CSP).
document.addEventListener("change", function (event) {
  var form = event.target && event.target.closest && event.target.closest("form[data-autosubmit]");
  if (form) {
    var hidden = form.querySelector("input[name=enabled]");
    if (hidden) { hidden.value = event.target.checked ? "1" : "0"; }
    var plain = window.fetch && (form.getAttribute("method") || "get").toLowerCase() === "post" && !form.querySelector("input[type=file]");
    if (plain) { window.caSend(form, true); } else { form.submit(); }  // a switch or a choice: saved in the background with the shared "Saved" notice (the page then reads itself again); files and searches go the old way
  }
});

// ONE way to save without a page of its own (docs/design.md, "Saving"): send the form in the background, say "Saved" or "Not saved" in the same toast everywhere.
// A failure (or an answer that says error) shows the error and reads the page again, so the control shows what is really stored. reload = read the page again after a
// success (the toast is shown again after the reload). Resolves to the answer of the server when it was saved (for a caller that wants to read it), else to false.
window.caSend = function (form, reload) {
  var say = function (ok) { if (window.caSaved) { window.caSaved(ok); } };
  var url = form.getAttribute("action"), data = new FormData(form);
  // a form that says what it showed (hidden was-x / was_x beside the control x): from this send on, what it showed is what was just sent - else putting a choice back is taken as "not touched"
  Array.prototype.forEach.call(form.querySelectorAll('input[type=hidden][name^="was-"], input[type=hidden][name^="was_"]'), function (was) {
    var control = form.elements[was.name.slice(4)];
    if (control) { was.value = control.type === "checkbox" ? (control.checked ? "1" : "0") : control.value; }
  });
  var send = function () { return fetch(url, { method: "POST", body: data, credentials: "same-origin" }); };
  // one after the other: two quick choices in the same form must arrive in their order, or the older one is stored last
  var job = form.__sending ? form.__sending.then(send, send) : send();
  form.__sending = job;
  return job.then(function (r) {
    var ok = r.ok && !/[?&]m=(err\.|acct\.|[a-z_.]*\.err_)/.test(r.url || "");
    if (ok && reload) {
      if (form.__sending !== job) { return ok; }  // a later change is still on its way: that one reads the page again
      try { sessionStorage.setItem("ca.saved", "1"); } catch (e) { /* no memory for it: no toast after the reload */ }
      // (a message in the address of the page - "Not saved: ..." of an earlier visit - must not come back after this success)
      var here = new URL(location.href); if (here.searchParams.has("m")) { here.searchParams.delete("m"); history.replaceState(null, "", here.href); }
      location.reload(); return ok;
    }
    say(ok);
    if (!ok) { setTimeout(function () { if (/[?&]m=acct\./.test(r.url || "")) { location.assign(r.url); } else { location.reload(); } }, 1600); }  // (an account says WHY not: that page)
    return ok && r;
  }, function () { say(false); setTimeout(function () { location.reload(); }, 1600); return false; });
};

// A button on a row of a table (a form with data-inline): the answer of the plugin comes as a small message, the page stays where it is (scroll, tab, search),
// then the table is read again in place. Without this script the form is sent as usual and the answer has a page of its own.
(function () {
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (event.defaultPrevented || !form || !form.hasAttribute || !form.hasAttribute("data-inline") || !window.fetch) { return; }
    event.preventDefault();
    var data = new FormData(form); data.append("inline", "1");
    var say = function (ok, text, level) { if (window.caSaved) { window.caSaved(ok, text, level); } };
    fetch(form.getAttribute("action"), { method: "POST", body: data, credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (a) {
      say(!!a.ok, a.message, a.level === "error" ? "err" : a.level === "warn" ? "warn" : a.level === "info" ? "info" : "ok");
      return fetch(location.href, { credentials: "same-origin" }).then(function (r) { return r.text(); }).then(function (html) {
        var doc = new DOMParser().parseFromString(html, "text/html"), fresh = doc.querySelector("[data-reload]"), old = document.querySelector("[data-reload]");
        if (fresh && old) { old.replaceWith(fresh); }
      });
    }).catch(function () { say(false); });
  });
})();

// A long table page comes in pieces: the button *Load more* fetches the next rows and puts them in place of itself (without the script it is a plain link to a longer page).
(function () {
  document.addEventListener("click", function (event) {
    var link = event.target.closest ? event.target.closest("a[data-more]") : null;
    if (!link || !window.fetch || event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey) { return; }
    event.preventDefault();
    if (link.getAttribute("aria-busy")) { return; }
    link.setAttribute("aria-busy", "true");
    fetch(link.getAttribute("data-more"), { credentials: "same-origin" }).then(function (r) { if (!r.ok) { throw new Error(r.status); } return r.text(); }).then(function (html) {
      var row = link.closest("tr"), body = row.parentNode;
      row.remove();
      body.insertAdjacentHTML("beforeend", html);
    }).catch(function () { link.removeAttribute("aria-busy"); if (window.caSaved) { window.caSaved(false); } });
  });
})();

// Table rows: a row with ``data-href`` opens its page; a row with ``data-series`` unfolds a small curve of its values under it (a second press folds it away).
(function () {
  function curve(values, w, h) {
    var lo = Math.min.apply(null, values), hi = Math.max.apply(null, values), span = (hi - lo) || 1, pad = 6, pts = [];
    for (var i = 0; i < values.length; i++) {
      pts.push((pad + (w - 2 * pad) * i / (values.length - 1)).toFixed(1) + "," + (h - pad - (h - 2 * pad) * (values[i] - lo) / span).toFixed(1));
    }
    return '<svg class="tbl-curve-svg" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="' + lo + ' - ' + hi + '"><polyline fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="' + pts.join(" ") + '"/></svg>' +
      '<span class="tbl-curve-r"><b>' + hi + '</b><b>' + lo + '</b></span>';
  }
  document.addEventListener("click", function (event) {
    var row = event.target.closest ? event.target.closest("tr[data-href], tr[data-series]") : null;
    if (!row || event.target.closest("a, button, form, input, select, label") || event.defaultPrevented) { return; }
    if (row.hasAttribute("data-href")) { window.location.href = row.getAttribute("data-href"); return; }
    var next = row.nextElementSibling;
    if (next && next.classList.contains("tbl-curve-row")) { next.remove(); return; }
    var values = row.getAttribute("data-series").split(",").map(Number).filter(function (v) { return isFinite(v); });
    if (values.length < 2) { return; }
    var tr = document.createElement("tr"), td = document.createElement("td");
    tr.className = "tbl-curve-row"; td.colSpan = parseInt(row.getAttribute("data-cols"), 10) || 1; td.innerHTML = curve(values, 320, 70);
    tr.appendChild(td); row.parentNode.insertBefore(tr, row.nextSibling);
  });
})();

// A switch on a table row (``row_switch``): the change goes to the app at once; on a refusal the switch goes back to where it was.
(function () {
  document.addEventListener("change", function (event) {
    var box = event.target, form = box && box.closest ? box.closest("form[data-rowswitch]") : null;
    if (!form || !window.fetch) { return; }
    var data = new FormData(form); if (!box.checked) { data.delete("on"); } data.append("inline", "1");
    box.disabled = true;
    fetch(form.getAttribute("action"), { method: "POST", body: data, credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (a) {
      if (!a.ok) { box.checked = !box.checked; }
      if (window.caSaved) { window.caSaved(!!a.ok, a.message, a.ok ? "ok" : "err"); }
    }).catch(function () { box.checked = !box.checked; if (window.caSaved) { window.caSaved(false); } }).then(function () { box.disabled = false; });
  });
})();

// Gliding marker of the navigation: start at the previously active entry, then slide to the current one.
(function () {
  var bar = document.getElementById("tabbar");
  if (!bar) { return; }
  var cur = parseInt(bar.getAttribute("data-i"), 10) || 0, prev = null;
  try { prev = sessionStorage.getItem("ca.nav"); sessionStorage.setItem("ca.nav", String(cur)); sessionStorage.setItem("ca.navd", bar.getAttribute("data-d") || String(cur)); } catch (e) { prev = null; }
  if (bar.hasAttribute("data-kept")) { return; }  // the bar stayed in the page: it glides by itself (softnav.js)
  if (prev === null || parseInt(prev, 10) === cur) { return; }
  var ind = bar.querySelector(".tab-ind");
  var pd = prev; try { pd = sessionStorage.getItem("ca.navd") || prev; } catch (e) { pd = prev; }
  ind.style.transition = "none"; bar.style.setProperty("--i", prev); bar.style.setProperty("--id", pd);
  void ind.offsetWidth;
  ind.style.transition = ""; bar.style.setProperty("--i", cur); bar.style.setProperty("--id", bar.getAttribute("data-d") || cur);
})();

// Settings: sortable navigation. Drag the handle (or use the arrow keys); the first four rows are the bar, the rest moves to More.
(function () {
  var list = document.getElementById("navlist");
  if (!list) { return; }
  var LIMIT = 4;
  var label = list.getAttribute("data-more") || "";
  function rows() { return Array.prototype.slice.call(list.querySelectorAll(".navrow:not(.fixed)")); }  /* the vehicle passport row is fixed: not sortable */
  function refresh() {
    var div = list.querySelector(".navdiv");
    if (!div) {
      div = document.createElement("li"); div.className = "navdiv"; div.textContent = label;
    }
    rows().forEach(function (r, n) { r.classList.toggle("inmore", n >= LIMIT); });
    var all = rows();
    if (all.length > LIMIT) { list.insertBefore(div, all[LIMIT]); } else if (div.parentNode) { div.parentNode.removeChild(div); }
    var pass = list.querySelector(".navpass");  /* the vehicle passport is always the FIRST entry of More, fixed */
    if (pass) { if (div.parentNode) { div.parentNode.insertBefore(pass, div.nextSibling); } else { list.appendChild(pass); } }
  }
  list.addEventListener("sortchange", refresh);  // the handle (SORTING above) moved a row: the first four are the bar, the rest is More
  // the icon choices are cloned from one shared template when a picker is opened (11 rows x 40 icons were a heavy page)
  list.addEventListener("toggle", function (e) {
    var d = e.target, g = d.querySelector && d.querySelector(".pickgrid"), tpl = document.getElementById("pk-tpl");
    if (!d.open || !g || g.firstChild || !tpl) { return; }
    g.appendChild(tpl.content.cloneNode(true));
    Array.prototype.forEach.call(g.querySelectorAll("input"), function (i) {
      i.name = "pick-" + g.getAttribute("data-key");
      if (i.value === g.getAttribute("data-cur")) { i.checked = true; }
    });
  }, true);
  list.addEventListener("change", function (e) {
    var r = e.target.closest && e.target.closest(".navrow");
    if (r && e.target.type === "radio") {
      r.querySelector("input[name=i]").value = e.target.value;
      var ic = e.target.nextElementSibling.cloneNode(true);
      var chip = r.querySelector("summary .mi-ic");
      chip.innerHTML = ""; chip.appendChild(ic.firstElementChild || ic);
      var d = r.querySelector("details"); if (d) { d.open = false; }
    }
  });
  refresh();
})();

// Vehicle switcher: a dark overlay (<dialog>) with all cars; closes with the x, a click outside or Escape.
// "Outside" is outside the window's box: its own padding and the gaps between its parts are the dialog element too, and a tap there is no wish to close (what
// was chosen in it would be gone). A press that began inside and is let go beside the window (a list dragged, a text marked) is none either.
var pressedIn = null;
function beside(dialog, event) {
  var r = dialog.getBoundingClientRect();
  return event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom;
}
document.addEventListener("pointerdown", function (event) {
  var dialog = event.target.closest && event.target.closest("dialog.vsw");
  pressedIn = dialog && !beside(dialog, event) ? dialog : null;
}, true);
document.addEventListener("click", function (event) {
  var opener = event.target.closest && event.target.closest("[data-open]");
  if (opener) {
    event.preventDefault();  // the sidebar switch sits inside the logo link
    var dlg = document.getElementById(opener.getAttribute("data-open"));
    if (dlg && dlg.showModal) { dlg.showModal(); }
    return;
  }
  var dialog = event.target.closest && event.target.closest("dialog.vsw");
  if ((event.target.closest && event.target.closest("[data-close]")) || (dialog && event.target === dialog && pressedIn !== dialog && beside(dialog, event))) {
    (dialog || document.querySelector("dialog.vsw[open]")).close();
  }
});

// A window another page links to (``#vbackup-dlg`` from the page Vehicles) opens with the page; the address keeps no mark, so a reload does not open it again.
(function () {
  var dlg = location.hash && document.getElementById(location.hash.slice(1));
  if (!dlg || !dlg.hasAttribute("data-from-link") || !dlg.showModal) { return; }
  var opener = document.querySelector('[data-open="' + dlg.id + '"]');
  if (opener) { opener.scrollIntoView({ block: "center", behavior: "instant" }); }  // under the window: the part of the page it belongs to
  history.replaceState(null, "", location.pathname + location.search);
  dlg.showModal();
})();

// A form whose answer is a file (the backup) leaves the page where it is: its window closes by itself and keeps no passphrase.
document.addEventListener("submit", function (event) {
  var form = event.target;
  if (!form || !form.hasAttribute || !form.hasAttribute("data-close-on-submit")) { return; }
  window.setTimeout(function () {  // after the browser has taken the values along
    if (event.defaultPrevented) { return; }
    var dlg = form.closest("dialog");
    if (dlg && dlg.open) { dlg.close(); }
    form.reset();
  }, 0);
});

// The update window of a package (Integrations / Plugins): its changelog is read from the source of the package when the window opens - once; again the next
// time only if it failed. The answer is a piece of a page the server wrote with every text escaped; it is put in element by element, never as one string.
document.addEventListener("click", function (event) {
  var opener = event.target.closest && event.target.closest("[data-open]");
  var dlg = opener && document.getElementById(opener.getAttribute("data-open"));
  var box = dlg && dlg.querySelector && dlg.querySelector("[data-changelog]");
  if (!box || !window.fetch || !window.DOMParser || box.getAttribute("data-state")) { return; }
  box.setAttribute("data-state", "loading");
  box.setAttribute("aria-busy", "true");
  fetch(box.getAttribute("data-changelog"), { credentials: "same-origin", cache: "no-store" })
    .then(function (r) { if (!r.ok) { throw new Error("status " + r.status); } return r.text(); })
    .then(function (html) {
      var doc = new DOMParser().parseFromString(html, "text/html");
      while (box.firstChild) { box.removeChild(box.firstChild); }
      Array.prototype.forEach.call(doc.body.children, function (el) { box.appendChild(document.importNode(el, true)); });
      if (box.querySelector(".upd-none[data-state=error]")) { box.removeAttribute("data-state"); } else { box.setAttribute("data-state", "done"); }
    })
    .catch(function () {
      var line = box.querySelector("p"), text = line && line.lastChild;
      if (text && text.nodeType === 3) { text.nodeValue = " " + box.getAttribute("data-error"); }
      box.removeAttribute("data-state");
    })
    .then(function () { box.removeAttribute("aria-busy"); });
});

// The update window: *Update now* stays on the page. The update runs in the request of the button; a bar says how far it is - what the update says about itself (the
// stage it is in and the bytes that have come), asked of the server every moment - and when it is over the page is read again, with its message. Without fetch the form
// posts as it always did.
document.addEventListener("submit", function (event) {
  var form = event.target, dlg = form.closest && form.closest("dialog.upd-dlg"), box = dlg && dlg.querySelector("[data-progress]");
  if (!box || !window.fetch || !window.FormData) { return; }
  event.preventDefault();
  if (dlg.hasAttribute("data-busy")) { return; }
  var mark = "w" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);  // this press only hears about its own update
  var url = box.getAttribute("data-progress") + "?run=" + mark, meter = box.querySelector("[role=progressbar]"), fill = box.querySelector(".bar-fill");
  var label = box.querySelector(".upd-prog-label"), pct = box.querySelector(".upd-prog-pct"), detail = box.querySelector(".upd-prog-detail");
  var over = false;
  function show(d) {
    if (!d || typeof d.pct !== "number") { return; }
    fill.style.width = d.pct + "%";
    meter.setAttribute("aria-valuenow", String(d.pct));
    pct.textContent = d.pct + " %";
    if (d.label) { label.textContent = d.label; }
    detail.textContent = d.detail || "";
  }
  function ask() {
    return fetch(url, { credentials: "same-origin", cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (!over) { show(d); } return d; })
      .catch(function () { return null; });  // the next time
  }
  dlg.setAttribute("data-busy", "1");
  dlg.addEventListener("cancel", function (e) { e.preventDefault(); });  // Escape does not close the window while it works ...
  dlg.addEventListener("close", function () { if (dlg.hasAttribute("data-busy") && !dlg.open && dlg.showModal) { dlg.showModal(); } });  // ... and where a browser does not let it be refused, the window comes back
  box.hidden = false;
  box.setAttribute("data-live", "1");  // a light runs over the bar while the update works, also in a stage that has no number to say (checking, saving, restarting)
  var timer = setInterval(ask, 400);
  ask();
  fetch(form.getAttribute("action"), { method: "POST", body: new FormData(form), credentials: "same-origin", headers: { "X-Requested-With": "fetch", "X-Update-Run": mark } })
    .then(function (r) { return r.json(); })
    .then(function (answer) {
      clearInterval(timer);
      over = true;
      box.removeAttribute("data-live");
      return fetch(url, { credentials: "same-origin", cache: "no-store" })  // the last word of the update: done (100 %) or not
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) {
          show(d);
          if (!answer.ok) { box.setAttribute("data-state", "failed"); }
          setTimeout(function () { window.location.assign(answer.to); }, answer.ok ? 500 : 1200);
        });
    })
    .catch(function () { clearInterval(timer); window.location.reload(); });
});

// A link ending in #upd-<id> (side bar, System > Updates) opens the update window of that package at once: its own button is pressed, so the changelog loads as usual.
(function () {
  var m = /^#upd-(\d+)$/.exec(location.hash || "");
  if (!m) { return; }
  var button = document.querySelector('[data-open="upd-' + m[1] + '"]');
  if (button) { button.scrollIntoView({ block: "center" }); button.click(); }
})();

// System > Updates: *Install updates* takes the listed packages one after the other, each through the same request as its own *Update* button. A row says how it went.
// Car Assistant itself comes LAST and only when every package went well AND the server says that nothing is being set up any more (asked twice in a row). Home
// Assistant installs it, the app restarts, and the page is read again as soon as another version answers. When a package failed, the app is not touched.
document.addEventListener("click", function (event) {
  var button = event.target.closest && event.target.closest("button[data-update-all]");
  if (!button || button.disabled || !window.fetch) { return; }
  var rows = Array.prototype.slice.call(button.closest("section").querySelectorAll("li[data-update]"));
  var label = button.querySelector("span"), stateUrl = button.getAttribute("data-state-url"), appUrl = button.getAttribute("data-app-url");
  var failed = 0, done = 0, ids = [];
  function text(name) { return button.getAttribute("data-" + name + "-text"); }
  function leave(e) { e.preventDefault(); e.returnValue = ""; }
  function stop(message) { window.removeEventListener("beforeunload", leave); label.textContent = message; }
  function reload() { window.removeEventListener("beforeunload", leave); window.location.reload(); }
  function state() {
    return fetch(stateUrl, { credentials: "same-origin", cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function later(fn) { setTimeout(fn, 3000); }
  function settle(quiet, tries) {  // every package is set up: asked every 3 seconds, at most 15 minutes
    state().then(function (s) {
      var bad = s ? s.failed.filter(function (id) { return ids.indexOf(id) !== -1; }).length : 0;
      if (bad) { stop(text("failed").replace("{n}", String(bad))); return; }
      quiet = s && !s.busy ? quiet + 1 : 0;
      if (quiet >= 2) { if (appUrl) { app(s.version); } else { reload(); } return; }
      if (tries > 300) { stop(text("app-failed")); return; }
      later(function () { settle(quiet, tries + 1); });
    });
  }
  function app(before) {
    label.textContent = text("app");
    fetch(appUrl, { method: "POST", credentials: "same-origin", headers: { "X-Requested-With": "fetch" } })
      .then(function (r) { return r.json(); })
      .then(function (answer) { if (!answer.ok) { stop(text("app-failed")); return; } back(before, 0); })
      .catch(function () { back(before, 0); });  // the app may be gone already
  }
  function back(before, tries) {  // the app restarts: wait until another version answers (at most 30 minutes, the backup comes first)
    state().then(function (s) {
      if (s && s.version !== before) { reload(); return; }
      if (tries > 600) { stop(text("app-failed")); return; }
      later(function () { back(before, tries + 1); });
    });
  }
  button.disabled = true;
  window.addEventListener("beforeunload", leave);
  function next() {
    var row = rows[done];
    if (!row) {
      if (failed) { stop(text("failed").replace("{n}", String(failed))); return; }
      if (rows.length) { label.textContent = text("wait"); }
      settle(0, 0);
      return;
    }
    label.textContent = text("busy").replace("{i}", String(done + 1)).replace("{n}", String(rows.length));
    row.setAttribute("data-state", "busy");
    var url = row.getAttribute("data-update");
    ids.push(Number(url.split("/").slice(-2)[0]));
    fetch(url, { method: "POST", credentials: "same-origin", headers: { "X-Requested-With": "fetch" } })
      .then(function (r) { return r.json(); })
      .then(function (answer) { return !!answer.ok; })
      .catch(function () { return false; })
      .then(function (ok) {
        if (!ok) { failed += 1; }
        row.setAttribute("data-state", ok ? "done" : "failed");
        done += 1;
        next();
      });
  }
  next();
});

// First-start language page: choosing a language reloads the page in that language (inline handlers are blocked by the CSP).
document.addEventListener("change", function (event) {
  var sel = event.target && event.target.getAttribute && event.target.getAttribute("data-lang-switch");
  if (sel) { window.location.href = sel + "?lang=" + encodeURIComponent(event.target.value); }
});

// Pressing and holding a link (navigation, widget, list row) must never open the system's link preview or menu - in the Home Assistant
// app that preview loads the page outside the signed-in session ("401 Unauthorized"). Touch only: a mouse keeps its right-click menu.
(function () {
  document.addEventListener("contextmenu", function (e) {
    var touch = window.matchMedia && window.matchMedia("(pointer: coarse)").matches;
    if (touch && e.target.closest && e.target.closest("a, .tabbar, .side, .wd, .mgroup")) { e.preventDefault(); }
  });
})();

// The Get started list on Home: a row leaves for good the moment it is opened (a click, a middle click, Enter). The server is told on the way - POST /v/<car>/start/<key>,
// sent so that it survives the page being left - and the row is taken off the page at once, which matters for the two rows that open the manual in a new window (this
// page stays). The whole list goes with its last step: the two rows that teach never keep it alive.
(function () {
  function opened(event) {
    var row = event.target.closest && event.target.closest(".wd-start a.mi[data-start]");
    if (!row || (event.type === "auxclick" && event.button !== 1)) { return; }
    var list = row.closest(".wd-start"), url = row.closest("[data-start-url]").getAttribute("data-start-url");
    if (window.fetch) {
      fetch(url + encodeURIComponent(row.getAttribute("data-start")), { method: "POST", credentials: "same-origin", keepalive: true }).catch(function () {});
    }
    setTimeout(function () {  /* the click is handled first: the link is followed all the same; and a page that is left and comes back from the cache has the row gone */
      row.remove();
      if (!list.querySelector("a.mi[data-start]:not([data-start-more])")) { list.remove(); }
    }, 0);
  }
  document.addEventListener("click", opened);
  document.addEventListener("auxclick", opened);
  window.addEventListener("pageshow", function (event) {  /* a page that comes back from the memory of the browser (back button of a phone app) shows the list as it was: ask again */
    if (event.persisted && document.querySelector(".wd-start")) { location.reload(); }
  });
})();

// Live saving without a reload (the page keeps its scroll position): the navigation editor of a vehicle and the on/off switches of its fixed integrations.
(function () {
  var timer = null;
  function post(url, data) { return fetch(url, { method: "POST", body: data, credentials: "same-origin" }); }
  var navset = document.getElementById("navset");
  // after a change the real navigation (bar / sidebar and the More list) is rebuilt right away from the server's answer
  function refreshBar(withList, withNav) {
    fetch(location.pathname, { credentials: "same-origin", cache: "no-store" }).then(function (r) { return r.text(); }).then(function (html) {
      var doc = new DOMParser().parseFromString(html, "text/html");
      var bar = document.getElementById("tabbar"), fresh = doc.getElementById("tabbar");
      if (bar && fresh) { bar.outerHTML = fresh.outerHTML; }
      var pane = document.querySelector(".more-pane"), freshPane = doc.querySelector(".more-pane");
      if (pane && freshPane) { pane.innerHTML = freshPane.innerHTML; }
      // the list of fixed integrations below follows the same order
      var fl = document.querySelector(".fn-list"), freshFl = doc.querySelector(".fn-list");
      if (withList === true && fl && freshFl) { fl.innerHTML = freshFl.innerHTML; }
      // switching a fixed integration on or off adds or removes its page in the navigation editor above
      var nl = document.getElementById("navlist"), freshNl = doc.getElementById("navlist");
      if (withNav === true && nl && freshNl) { nl.innerHTML = freshNl.innerHTML; }
    });
  }
  if (navset && navset.getAttribute("data-live") && window.fetch) {
    var save = function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        var fd = new FormData(navset); fd.append("ajax", "1");
        post(navset.getAttribute("action"), fd).then(function (r) { if (window.caSaved) { window.caSaved(r.ok); } refreshBar(true); });
      }, 300);
    };
    navset.addEventListener("sortchange", function () { setTimeout(save, 0); });
    navset.addEventListener("change", function () { setTimeout(save, 0); });
    var lastKeys = "";
    setInterval(function () {
      var keys = Array.prototype.map.call(navset.querySelectorAll(".navrow[data-key] input[name=m]"), function (i) { return i.value; }).join(",");
      if (lastKeys && keys !== lastKeys) { save(); }
      lastKeys = keys;
    }, 600);
  }
  // switches (delegated, so rows rebuilt after a reorder keep working)
  document.addEventListener("change", function (e) {
    var sw = e.target;
    if (sw && sw.getAttribute && sw.getAttribute("data-fn") && window.fetch) {  // a switch inside the navigation editor
      var data = new FormData(); data.set("enabled", sw.checked ? "1" : "0"); data.set("ajax", "1");
      var line = sw.closest(".navrow"); if (line) { line.classList.toggle("off-row", !sw.checked); }
      post(sw.getAttribute("data-fn"), data).then(function (r) {
        if (!r.ok) { if (window.caSaved) { window.caSaved(false); } setTimeout(function () { window.location.reload(); }, 1600); return; }
        if (sw.getAttribute("data-stay")) { if (window.caSaved) { window.caSaved(true); } refreshBar(false, true); } else { try { sessionStorage.setItem("ca.saved", "1"); } catch (e) { /* no toast */ } window.location.reload(); }
      });
      return;
    }
    var box = e.target, form = box && box.closest && box.closest("form[data-ajax]");
    if (!form || !window.fetch || box.type !== "checkbox") { return; }
    var fd = new FormData(form); fd.set("enabled", box.checked ? "1" : "0"); fd.set("ajax", "1");
    var row = form.closest(".fn-row");
    if (row) { row.classList.toggle("off", !box.checked); }
    post(form.getAttribute("action"), fd).then(function (r) { if (window.caSaved) { window.caSaved(r.ok); } refreshBar(false, true); });
  });
})();

// Settings that apply at once (no Save button): the design (switches live with a soft fade), and every form marked data-live (saved in the background;
// data-reload reloads afterwards, for example when the language changes).
document.addEventListener("focusin", function (e) { var t = e.target; if (t && t.matches && t.matches("input[readonly][data-select]")) { t.select(); } });  // a value to copy: one tap selects it all
(function () {  // a "Copy" button copies what its data-copy holds (the access key page)
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-copy]"); if (!b) { return; }
    var text = b.getAttribute("data-copy"), label = b.querySelector("span");
    function done() { if (label) { var old = label.textContent; label.textContent = b.getAttribute("data-done") || old; setTimeout(function () { label.textContent = old; }, 1500); } }
    if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).then(done, function () { /* the field stays selectable */ }); }
  });
})();
(function () {
  function post(form) { return fetch(form.getAttribute("action"), { method: "POST", body: new FormData(form), credentials: "same-origin" }); }

  // The colour of the designs "dark / light + your colour": the server works out the whole family from one colour (one place for the maths); the
  // wheel only shows it live (fetch of the CSS) and saves it a moment after the last move.
  var accentTag = function () { return document.getElementById("accent-custom"); };
  var accentBox = document.getElementById("accent-pick");
  function accentFetch(hex, scheme) {
    var url = accentBox.getAttribute("data-preview") + "?c=" + encodeURIComponent(hex) + "&s=" + scheme;
    return fetch(url, { credentials: "same-origin" }).then(function (r) { return r.ok ? r.text() : ""; });
  }
  function currentScheme() {
    var radio = document.querySelector("form[data-theme-live] input[name=theme]:checked");
    var s = radio ? radio.getAttribute("data-scheme") : "dark";
    return s === "light" || s === "auto" ? s : "dark";
  }
  function setAccent(scheme) {
    var tag = accentTag(); if (!tag) { return; }
    if (!scheme || !accentBox) { tag.textContent = ""; return; }
    var hex = accentBox.querySelector(".ac-hex").value;
    accentFetch(hex, scheme).then(function (css) { tag.textContent = css; });
  }
  if (accentBox && window.fetch) {
    var cv = accentBox.querySelector(".ac-wheel"), c2 = cv.getContext("2d"), dot = accentBox.querySelector(".ac-dot");
    var hexIn = accentBox.querySelector(".ac-hex"), size = cv.width, half = size / 2, timer = null, saveTimer = null;
    var valIn = accentBox.querySelector(".ac-val"), bright = 1;  // the brightness of the colour (the wheel itself only chooses hue and strength)
    function hsv(h, s, v) {
      var i = Math.floor(h * 6), f = h * 6 - i, p = v * (1 - s), q = v * (1 - f * s), t2 = v * (1 - (1 - f) * s), m = i % 6;
      var r = [v, q, p, p, t2, v][m], g = [t2, v, v, q, p, p][m], b = [p, p, t2, v, v, q][m];
      return [Math.round(r * 255), Math.round(g * 255), Math.round(b * 255)];
    }
    function toHex(rgb) { return "#" + rgb.map(function (n) { return ("0" + n.toString(16)).slice(-2); }).join(""); }
    function fromHex(hex) {
      var n = parseInt(hex.slice(1), 16), r = (n >> 16) / 255, g = ((n >> 8) & 255) / 255, b = (n & 255) / 255;
      var max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min, h = 0;
      if (d) { h = max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4; h /= 6; }
      return { h: h, s: max ? d / max : 0, v: max };
    }
    (function drawWheel() {
      var img = c2.createImageData(size, size);
      for (var y = 0; y < size; y++) { for (var x = 0; x < size; x++) {
        var dx = x - half + 0.5, dy = y - half + 0.5, dist = Math.sqrt(dx * dx + dy * dy), k = (y * size + x) * 4;
        if (dist > half) { img.data[k + 3] = 0; continue; }
        var rgb = hsv((Math.atan2(dy, dx) / (2 * Math.PI) + 1) % 1, dist / half, 1);
        img.data[k] = rgb[0]; img.data[k + 1] = rgb[1]; img.data[k + 2] = rgb[2]; img.data[k + 3] = 255;
      } }
      c2.putImageData(img, 0, 0);
    })();
    function place(hex) {
      var c = fromHex(hex), ang = c.h * 2 * Math.PI, rad = c.s * 100;  // percent of the box
      dot.style.left = (50 + Math.cos(ang) * rad / 2) + "%"; dot.style.top = (50 + Math.sin(ang) * rad / 2) + "%";
    }
    function track(hex) {  // the slider's track runs from dark to the chosen colour at full brightness
      var c = fromHex(hex); accentBox.style.setProperty("--ac-c", toHex(hsv(c.h, c.s, 1)));
    }
    function apply(hex, save) {
      hexIn.value = hex; place(hex); track(hex);
      var v = fromHex(hex).v; bright = v; if (valIn) { valIn.value = Math.round(v * 100); }
      clearTimeout(timer);
      timer = setTimeout(function () { var tag = accentTag(); accentFetch(hex, currentScheme()).then(function (css) { if (tag) { tag.textContent = css; } }); }, 40);
      if (save) {
        clearTimeout(saveTimer);
        saveTimer = setTimeout(function () {
          var body = new FormData(); body.append("accent", hex); body.append("ajax", "1");
          fetch(accentBox.getAttribute("data-save"), { method: "POST", body: body, credentials: "same-origin" }).then(function (r) { if (window.caSaved) { window.caSaved(r.ok); } });
        }, 250);
      }
    }
    function pick(e, save) {
      var r = cv.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2), rad = r.width / 2;
      var dist = Math.min(Math.sqrt(dx * dx + dy * dy), rad);
      apply(toHex(hsv((Math.atan2(dy, dx) / (2 * Math.PI) + 1) % 1, dist / rad, bright)), save);
    }
    if (valIn) {
      var vStop = function (save) { var c = fromHex(hexIn.value); apply(toHex(hsv(c.h, c.s, valIn.value / 100)), save); };
      valIn.addEventListener("input", function () { vStop(false); });
      valIn.addEventListener("change", function () { vStop(true); });
    }
    var down = false;
    cv.addEventListener("pointerdown", function (e) { down = true; cv.setPointerCapture(e.pointerId); pick(e, false); });
    cv.addEventListener("pointermove", function (e) { if (down) { pick(e, false); } });
    cv.addEventListener("pointerup", function (e) { if (down) { down = false; pick(e, true); } });
    hexIn.addEventListener("input", function () { var v = hexIn.value.trim().toLowerCase(); if (v[0] !== "#") { v = "#" + v; } if (/^#[0-9a-f]{6}$/.test(v)) { apply(v, true); } });
    Array.prototype.forEach.call(accentBox.querySelectorAll(".ac-sw"), function (b) { b.style.background = b.getAttribute("data-hex"); b.addEventListener("click", function () { apply(b.getAttribute("data-hex"), true); }); });
    place(hexIn.value); track(hexIn.value); bright = fromHex(hexIn.value).v; if (valIn) { valIn.value = Math.round(bright * 100); }
  }

  var themeForm = document.querySelector("form[data-theme-live]");
  if (themeForm && window.fetch) {
    var base = (document.querySelector("link[href*='/static/app.css']") || {}).href || "";
    var root = document.documentElement;
    var dir = base.replace(/app\.css.*$/, "themes/");
    var version = (base.match(/\?v=([^&]*)/) || [])[1] || "";
    function paint(name, scheme, bg, attr, custom) {
      var light = scheme === "light";
      var css = ":root{color-scheme:" + (scheme === "auto" ? "light dark" : scheme) + "}html,body{background:" + bg + ";color:" + (light ? "#151922" : "#e8eaf0") + "}";
      if (scheme === "auto") { css += "@media (prefers-color-scheme: light){html,body{background:#eef0f4;color:#151922}}"; }
      var tag = document.getElementById("theme-live");
      if (!tag) { tag = document.createElement("style"); tag.id = "theme-live"; document.head.appendChild(tag); }
      tag.textContent = css;
      Array.prototype.forEach.call(document.querySelectorAll("meta[name=color-scheme]"), function (m) { m.setAttribute("content", scheme === "auto" ? "light dark" : scheme); });
      Array.prototype.forEach.call(document.querySelectorAll("meta[name=theme-color]"), function (m) { m.setAttribute("content", bg); m.removeAttribute("media"); });
      if (!attr) { root.removeAttribute("data-theme"); } else { root.setAttribute("data-theme", attr); }
      setAccent(custom ? scheme : "");
    }
    themeForm.addEventListener("change", function (e) {
      var radio = e.target; if (!radio || radio.name !== "theme") { return; }
      var name = radio.getAttribute("data-name") || radio.value, olds = Array.prototype.slice.call(document.querySelectorAll("link[href*='/static/themes/']"));  // "like the system" (a car) shows the system's design
      var custom = name.indexOf("custom-") === 0, file = radio.getAttribute("data-file") || "";  // (by the design that is SHOWN: "like the system" of a car is the system's one, its value is empty)
      var pick = document.getElementById("accent-pick"); if (pick) { pick.hidden = !custom; }
      function apply() {
        var same = (root.getAttribute("data-theme") || "") === (radio.getAttribute("data-attr") || "");  // the same design as the one shown (light -> "like the system" that is light): no fade, no flash
        if (!same) { root.classList.add("theme-fade"); }
        paint(name, radio.getAttribute("data-scheme") || "dark", radio.getAttribute("data-bg") || "#0d1016", radio.getAttribute("data-attr") || "", custom);
        olds.forEach(function (l) { if (l !== fresh && l.parentNode) { l.parentNode.removeChild(l); } });
        setTimeout(function () { root.classList.remove("theme-fade"); }, 700);
      }
      var fresh = null;
      if (name !== "default" && (file || !custom)) {
        var auto = radio.getAttribute("data-attr") === "auto";
        var href = dir + (auto ? "light" : (custom ? file : name)) + ".css?v=" + version;
        var have = olds.filter(function (l) { return l.href === href; })[0];  // the file of this design is loaded already: keep it - replacing it flashed
        if (have) { fresh = have; apply(); } else {
          fresh = document.createElement("link"); fresh.rel = "stylesheet";
          fresh.href = href;
          if (auto) { fresh.media = "(prefers-color-scheme: light)"; }
          fresh.onload = apply; fresh.onerror = apply;
          document.head.appendChild(fresh);
        }
      } else { apply(); }
      post(themeForm).then(function (r) { if (window.caSaved) { window.caSaved(r.ok); } });
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll("form[data-live]:not(#navset)"), function (form) {
    form.addEventListener("change", function (event) {
      var gate = event.target && event.target.getAttribute && event.target.getAttribute("data-live-when"), on = gate && form.querySelector(gate);
      if (gate && !(on && on.checked)) { return; }  // a choice that only counts while its switch is on stays in the form until then
      if (!window.fetch) { form.submit(); return; }
      var pick = event.target, value = pick.value;
      if (pick.name && value && value !== form.getAttribute("data-ask-not") && pick.name === form.getAttribute("data-ask-when")) {  // ONE choice of the form asks first: it shows the old value until the person has said yes ("None", and the person it belonged to, take nothing away and ask nothing)
        Array.prototype.forEach.call(pick.options, function (o) { o.selected = o.defaultSelected; });
        window.carAsk(form.getAttribute("data-ask"), function () { pick.value = value; window.caSend(form, form.hasAttribute("data-reload")); });
        return;
      }
      window.caSend(form, form.hasAttribute("data-reload"));
    });
  });

  // The zoom switch (Settings -> User) works at once: the lock is a mark on the page (body[data-nozoom], app.css and embed.js read it) and a part of the viewport tag,
  // so the page you are on follows without a reload; the next page comes from the server with the same state (softnav.js copies the tag over).
  Array.prototype.forEach.call(document.querySelectorAll('form[data-live] input[name="zoom"]'), function (box) {
    box.addEventListener("change", function () {
      var lock = ", minimum-scale=1, maximum-scale=1, user-scalable=no", meta = document.querySelector('meta[name="viewport"]');
      if (box.checked) { document.body.removeAttribute("data-nozoom"); } else { document.body.setAttribute("data-nozoom", "1"); }
      if (meta) { var c = (meta.getAttribute("content") || "").replace(lock, ""); meta.setAttribute("content", box.checked ? c : c.replace(", viewport-fit", lock + ", viewport-fit")); }
    });
  });

  // Soft tap on iPhone: a real, invisible system switch lies over the tab, so the finger itself toggles it (iOS gives the haptic click only for
  // real touches on such a switch; clicking it from script no longer works on the newest iOS). The tap then opens the page as usual.
  var ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  if (ios && document.body.getAttribute("data-haptics") === "1") {
    Array.prototype.forEach.call(document.querySelectorAll("#tabbar .tab, [data-haptic-test]"), function (host) {
      if (host.classList.contains("hx-host")) { return; }
      var sw = document.createElement("input");
      sw.type = "checkbox"; sw.setAttribute("switch", ""); sw.className = "hx"; sw.tabIndex = -1; sw.setAttribute("aria-hidden", "true");
      host.classList.add("hx-host"); host.appendChild(sw);
      sw.addEventListener("change", function () {
        sw.checked = false;
        if (host.tagName === "A") { window.location.assign(host.href); }
      });
    });
  }
  // the button that tries the soft tap: the tap is SEEN (the symbol shakes) and felt where the device can - on an iPhone through the switch over it (above)
  Array.prototype.forEach.call(document.querySelectorAll("[data-haptic-test]"), function (host) {
    function seen() { host.classList.remove("hx-buzz"); void host.offsetWidth; host.classList.add("hx-buzz"); }
    // the switch over the button is no setting: its events end here, or the form around the button saved itself with every try
    host.addEventListener("input", function (e) { e.stopPropagation(); });
    host.addEventListener("change", function (e) { e.stopPropagation(); seen(); });
    if (!ios) { host.addEventListener("click", function () { if (navigator.vibrate) { try { navigator.vibrate(12); } catch (e) { /* no haptics */ } } seen(); }); }
  });

  // Long lists load the next batch while you scroll (the Next button stays as the fallback without script). The end of the list is found by its position on the
  // screen - an observer alone does not see a list that is still a screen away inside the frame of Home Assistant, and there the list stopped after every batch.
  Array.prototype.forEach.call(document.querySelectorAll("nav.pager[data-more]"), function (nav) {
    if (!window.fetch) { return; }
    nav.classList.add("live");
    var AHEAD = 900;  /* the next batch is fetched while the end of the list is still this many pixels below the screen */
    var into = nav.getAttribute("data-into");
    var busy = false, queued = false, timer = 0;
    var near = function () {
      var r = nav.getBoundingClientRect();
      if (!r.width && !r.height) { return false; }  /* not shown (a closed part of the page): nothing to load yet */
      return r.top < (window.innerHeight || document.documentElement.clientHeight) + AHEAD;
    };
    var load, soon;
    var stop = function () {
      document.removeEventListener("scroll", soon, true); window.removeEventListener("resize", soon);
      if (timer) { window.clearInterval(timer); timer = 0; }
    };
    var check = function () { if (!busy && nav.getAttribute("data-more") && near()) { load(); } };
    soon = function () {  /* look at the position once per frame, however many scroll events come */
      if (queued) { return; }
      queued = true;
      (window.requestAnimationFrame || window.setTimeout)(function () { queued = false; check(); });
    };
    load = function () {
      var url = nav.getAttribute("data-more");
      if (busy || !url) { return; }
      busy = true; nav.classList.add("busy");
      var ctl = window.AbortController ? new AbortController() : null;
      var giveUp = ctl ? window.setTimeout(function () { ctl.abort(); }, 30000) : 0;  /* a request that hangs must not hold the list for ever */
      fetch(url, { credentials: "same-origin", signal: ctl ? ctl.signal : undefined }).then(function (r) {
        if (giveUp) { window.clearTimeout(giveUp); }
        if (!r.ok) { throw new Error("status " + r.status); }
        return r.text();
      }).then(function (html) {
        var doc = new DOMParser().parseFromString(html, "text/html");
        var list = document.querySelector(into);
        var from = doc.querySelector(into);
        var fresh = doc.querySelector('nav.pager[data-into="' + into + '"]');  /* (the pager of the same list: a page can have two) */
        if (!list || !from) { throw new Error("no list"); }
        Array.prototype.forEach.call(from.children, function (el) { list.appendChild(document.importNode(el, true)); });
        var count = nav.querySelector(".pg-count"), said = fresh && fresh.querySelector(".pg-count");
        if (count && said) { count.textContent = said.textContent; }  /* (the server counts the entries; the headings between them are not entries) */
        var more = fresh && fresh.getAttribute("data-more");
        busy = false; nav.classList.remove("busy");
        if (more) { nav.setAttribute("data-more", more); soon(); }  /* (and look at once whether the end is still close) */
        else { nav.removeAttribute("data-more"); stop(); }
      }).catch(function () { if (giveUp) { window.clearTimeout(giveUp); } nav.classList.remove("live", "busy"); stop(); });
    };
    document.addEventListener("scroll", soon, { capture: true, passive: true });  /* (capture: any box that scrolls counts, the page or a frame) */
    window.addEventListener("resize", soon);
    timer = window.setInterval(check, 1200);  /* a safety net: a layout that settles late (pictures, fonts) and a frame that does not report scrolling */
    soon();
  });
})();

// A file chosen behind a page-header button (documents): the upload starts at once.
document.addEventListener("change", function (event) {
  var input = event.target;
  if (!input || !input.matches || !input.matches("input[type=file][data-send]") || !input.form || !input.files || !input.files.length) { return; }
  input.closest("label").classList.add("busy");
  if (input.form.requestSubmit) { input.form.requestSubmit(); } else { input.form.submit(); }
});

// The cursor goes to the first field of a form that has just been opened - only on a screen with a mouse, and never into a date / time field.
// On a phone the keyboard or the system's date sheet would jump up over the form before the person has even looked at it (and a tap on a card
// to see its details would open the date picker).
function focusFirstField(root) {
  if (!root || (window.matchMedia && window.matchMedia("(pointer: coarse)").matches)) { return; }
  var f = root.querySelector("input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=date]):not([type=month]):not([type=time]):not([type=datetime-local]):not([type=file]):not([type=range]):not([type=color]), textarea");
  if (f && f.focus) { try { f.focus({ preventScroll: true }); } catch (e) { f.focus(); } }
}

// The add button in the page header opens / closes the add form of the page and brings it into view.
document.addEventListener("click", function (event) {
  var btn = event.target.closest && event.target.closest("[data-add-toggle]");
  if (!btn) { return; }
  var card = document.getElementById(btn.getAttribute("data-add-toggle"));
  if (!card) { return; }
  card.open = !card.open;
  if (card.open) {
    card.scrollIntoView({ block: "nearest", behavior: "smooth" });
    focusFirstField(card);
  }
});

// Pages of integrations: search, "only changed", and the bits of a tapped byte (old value above, new value below, differing bits marked).
(function () {
  var list = document.getElementById("pm-list");
  if (!list) { return; }
  var q = document.getElementById("pm-q"), only = document.getElementById("pm-only");
  function apply() {
    var needle = q ? q.value.trim().toLowerCase() : "", changed = only && only.getAttribute("aria-pressed") === "true";
    Array.prototype.forEach.call(list.children, function (card) {
      var ok = (!needle || (card.getAttribute("data-q") || "").indexOf(needle) !== -1) && (!changed || card.getAttribute("data-changed") === "1");
      card.hidden = !ok;
    });
  }
  if (q) { q.addEventListener("input", apply); }
  if (only) { only.addEventListener("click", function () { only.setAttribute("aria-pressed", only.getAttribute("aria-pressed") === "true" ? "false" : "true"); only.classList.toggle("on"); apply(); }); }
  function bin(hex) { var n = parseInt(hex, 16); if (isNaN(n)) { return null; } var s = n.toString(2); while (s.length < 8) { s = "0" + s; } return s; }
  function two(n) { var s = n.toString(16).toUpperCase(); return s.length < 2 ? "0" + s : s; }
  function codeOf(el) { return el.closest(".pm-code"); }
  function cardOf(code) { return code.closest(".pm-unit"); }
  function selOf(code) { return code.querySelector(".pm-sel"); }
  function hexField(code) { var sel = selOf(code), card = cardOf(code); return card && sel ? card.querySelector('input[name="' + sel.getAttribute("data-field") + '"]') : null; }
  function cells(code) { return Array.prototype.slice.call(code.querySelectorAll(".pm-byte")); }
  function curCell(code) { return code.querySelector(".pm-byte.sel"); }
  function curIdx(code) { var c = curCell(code); return c ? cells(code).indexOf(c) : -1; }
  function J(inp) { try { return (inp && inp.value && JSON.parse(inp.value)) || {}; } catch (err) { return {}; } }
  function store(code, name) {  // the notes / groups of THIS hex field: read from the hidden field of the form, written back as text
    var sel = selOf(code), card = cardOf(code), inp = card.querySelector('input[name="' + name + '"]'), field = sel.getAttribute("data-field");
    return { get: function () { return J(inp)[field] || {}; }, set: function (v) { var all = J(inp); all[field] = v; inp.value = JSON.stringify(all); } };
  }
  function notes(code) { return store(code, "bitnotes"); }
  function groups(code) { return store(code, "bitgroups"); }
  function bitsOf(mask) { var out = []; for (var i = 0; i < 8; i++) { if ((mask >> i) & 1) { out.push(i); } } return out; }
  function gValue(byte, mask) { var r = 0, bs = bitsOf(mask); for (var n = 0; n < bs.length; n++) { r |= ((byte >> bs[n]) & 1) << n; } return r; }
  function gSet(byte, mask, val) { var bs = bitsOf(mask), v = byte; for (var n = 0; n < bs.length; n++) { v = ((val >> n) & 1) ? (v | (1 << bs[n])) : (v & ~(1 << bs[n])); } return v & 255; }
  function bitLabel(sel, bs) {  // "Bit 1+2" for two or not-adjacent bits, "Bit 0–3" for a run of three or more
    var run = bs.length > 2, i;
    for (i = 1; i < bs.length; i++) { if (bs[i] !== bs[i - 1] + 1) { run = false; } }
    return sel.getAttribute("data-bit") + " " + (run ? bs[0] + "–" + bs[bs.length - 1] : bs.join("+"));
  }
  function newByte(cell) { var n = parseInt(cell.getAttribute("data-new") || cell.getAttribute("data-old"), 16); return isNaN(n) ? 0 : n; }
  function markCells(code) {  // a dot on every byte that has a note or a group
    var n = notes(code).get(), g = groups(code).get();
    cells(code).forEach(function (c, i) {
      var has = !!(g[String(i)] && g[String(i)].length);
      Object.keys(n).forEach(function (k) { if (k.split(".")[0] === String(i) && n[k]) { has = true; } });
      var dot = c.querySelector(".dot"); if (dot) { dot.hidden = !has; }
    });
  }
  function chips(code, idx) {  // the round bit buttons: a bit that stands in a group cannot be chosen again
    var sel = selOf(code), g = (groups(code).get()[String(idx)] || []);
    Array.prototype.forEach.call(sel.querySelectorAll(".pm-gchip"), function (chip) {
      var b = parseInt(chip.getAttribute("data-bit"), 10), taken = g.some(function (gr) { return (gr.m >> b) & 1; });
      chip.disabled = taken; if (taken) { chip.setAttribute("aria-pressed", "false"); }
    });
  }
  function blocks(g) {  // the rows from top to bottom: a single bit, or the bits of one group (together, at the place of the lowest of them)
    var out = [], done = {}, b, gr, bs;
    for (b = 0; b < 8; b++) {
      if (done[b]) { continue; }
      gr = g.filter(function (x) { return (x.m >> b) & 1; })[0];
      bs = gr ? bitsOf(gr.m) : [b];
      bs.forEach(function (x) { done[x] = true; });
      out.push({ bits: bs, g: gr || null, gi: gr ? g.indexOf(gr) : -1 });
    }
    return out;
  }
  function span(el, row, n) { el.style.gridRow = n > 1 ? row + " / span " + n : String(row); }
  function paint(code) {  // the selected byte: original (one line), new (bits), the bit rows with their notes, the groups, the count
    var cell = curCell(code), sel = selOf(code);
    if (!cell) { return; }
    var o = bin(cell.getAttribute("data-old")), n = bin(cell.getAttribute("data-new")), idx = curIdx(code), g = groups(code).get()[String(idx)] || [], nt = notes(code).get();
    var ul = sel.querySelector(".pm-bitrows"), lis = {}, row = 2;  // row 1 is the heading
    sel.querySelector(".pm-bn").textContent = sel.getAttribute("data-byte") + " " + idx;
    var bo = sel.querySelector(".pm-bo"); if (bo) { bo.textContent = o || "--------"; }
    var inp = sel.querySelector(".pm-bi"); if (document.activeElement !== inp) { inp.value = n || ""; }
    Array.prototype.forEach.call(ul.querySelectorAll("li[data-bit]"), function (li) { lis[li.getAttribute("data-bit")] = li; });
    var all = blocks(g);
    all.forEach(function (bl, bi) {
      var cnt = bl.bits.length, anyCh = false;
      bl.bits.forEach(function (k, j) {  // one row per bit: its two boxes; label and note stand once over all rows of a group
        var li = lis[String(k)], lab = li.querySelector(".pm-bl"), cO = li.querySelector(".pm-bk-o"), cN = li.querySelector(".pm-bk-n"), w = li.querySelector(".pm-bnw"), note = li.querySelector(".pm-bnote"), gx = li.querySelector(".pm-gx");
        ul.appendChild(li);
        var ch = !!o && !!n && o.charAt(7 - k) !== n.charAt(7 - k); anyCh = anyCh || ch;
        cO.checked = !!o && o.charAt(7 - k) === "1"; cN.checked = !!n && n.charAt(7 - k) === "1";
        li.classList.toggle("ch", ch); li.classList.toggle("gm", cnt > 1 && j < cnt - 1);
        Array.prototype.forEach.call(li.querySelectorAll(".pm-bd"), function (c) { span(c, row + j, 1); });
        lab.hidden = w.hidden = j > 0;
        if (j > 0) { w.removeAttribute("data-g"); return; }
        span(lab, row, cnt); span(w, row, cnt);
        lab.textContent = cnt > 1 ? bitLabel(sel, bl.bits) : sel.getAttribute("data-bit") + " " + k;
        if (!note.hasAttribute("data-ph")) { note.setAttribute("data-ph", note.placeholder); note.setAttribute("data-al", note.getAttribute("aria-label") || ""); }
        if (bl.g) {  // a group: ONE note (its name), its value as a number, dissolve
          w.setAttribute("data-g", String(bl.gi)); gx.hidden = false;
          if (document.activeElement !== note) { note.value = bl.g.l || ""; }
          note.placeholder = sel.getAttribute("data-t-name"); note.setAttribute("aria-label", sel.getAttribute("data-t-name"));
          var max = (1 << cnt) - 1, vl = gx.querySelector(".pm-gval");
          vl.max = String(max); vl.setAttribute("aria-label", sel.getAttribute("data-t-value") + " 0–" + max);
          if (document.activeElement !== vl) { vl.value = String(gValue(newByte(cell), bl.g.m)); }
        } else {
          w.removeAttribute("data-g"); gx.hidden = true;
          if (document.activeElement !== note) { note.value = nt[idx + "." + k] || ""; }
          note.placeholder = note.getAttribute("data-ph"); note.setAttribute("aria-label", note.getAttribute("data-al"));  // a bit's own note again (it had been the name of a group)
        }
      });
      bl.bits.forEach(function (k) { var li = lis[String(k)]; li.querySelector(".pm-bl").classList.toggle("ch", anyCh); li.classList.toggle("lb", bi === all.length - 1); });
      row += cnt;
    });
    chips(code, idx); markCells(code);
    sel.hidden = false;
    var card = cardOf(code), cnt2 = card && card.querySelector(".pm-cnt");
    if (cnt2) { var c = code.querySelectorAll(".pm-byte.ch").length; cnt2.textContent = c + " B"; cnt2.classList.toggle("on", c > 0); }
    dirty(card);
  }
  function refreshCell(c, v) {  // a byte of the new value: its text, whether it differs from the original, the small "was ..."
    c.setAttribute("data-new", v);
    var nEl = c.querySelector(".n"); if (nEl) { nEl.textContent = v || "–"; }
    var ch = (c.getAttribute("data-old") || "") !== v; c.classList.toggle("ch", ch);
    var was = c.querySelector(".was"); if (was) { was.hidden = !ch; }
  }
  function write(code, idx, value) {  // one byte of the NEW value changed: the cell, the field of the form
    var cs = cells(code), f = hexField(code), vals = cs.map(function (c) { return c.getAttribute("data-new"); });
    vals[idx] = two(value);
    cs.forEach(function (c, i) { refreshCell(c, vals[i] || ""); });
    if (f) { var spaced = /\s/.test(f.value || ""); f.value = vals.filter(function (v) { return v; }).join(spaced ? " " : ""); }
    paint(code);
  }
  function show(cell) {
    var code = codeOf(cell);
    if (!bin(cell.getAttribute("data-old")) && !bin(cell.getAttribute("data-new"))) { return; }
    Array.prototype.forEach.call(cell.parentNode.children, function (c) { c.classList.toggle("sel", c === cell); });
    paint(code);
  }
  function resync(code) {  // the bytes follow the hex field (typed by hand, or taken back by a reset)
    var f = hexField(code), hex = ((f && f.value) || "").replace(/\s+/g, "");
    cells(code).forEach(function (c, i) { refreshCell(c, /^[0-9a-fA-F]*$/.test(hex) ? hex.substr(i * 2, 2).toUpperCase() : (c.getAttribute("data-new") || "")); });
    paint(code);
  }
  function canon(v) { if (v && typeof v === "object") { return Array.isArray(v) ? v.map(canon) : Object.keys(v).sort().reduce(function (o, k) { o[k] = canon(v[k]); return o; }, {}); } return v; }
  function snap(form) {  // what the form would send, in a fixed order (the notes and groups as text in a fixed order too)
    var out = [];
    new FormData(form).forEach(function (v, k) {
      if (typeof v !== "string") { return; }
      if (k === "bitnotes" || k === "bitgroups") { try { v = JSON.stringify(canon(JSON.parse(v || "{}"))); } catch (err) { /* stays as it is */ } }
      out.push(k + "=" + v);
    });
    return out.join("&");
  }
  function dirty(card) {  // something of this control unit is not saved yet: the line says so and "Reset" works - nothing is saved before "Save"
    var form = card && card.querySelector("form.pm-form"); if (!form || form.__snap === undefined) { return; }
    var d = snap(form) !== form.__snap, hint = form.querySelector(".pm-unsaved"), rs = form.querySelector(".pm-reset");
    card.classList.toggle("dirty", d); if (hint) { hint.hidden = !d; } if (rs) { rs.disabled = !d; }
  }
  function firstByte(d) { Array.prototype.forEach.call(d.querySelectorAll(".pm-code"), function (code) { var c = cells(code)[0]; if (c) { show(c); } }); }
  function err(code, text) { var p = selOf(code).querySelector(".pm-gerr"); p.textContent = text || ""; p.hidden = !text; }
  list.addEventListener("change", function (e) {  // a bit row ticked or unticked
    var box = e.target; if (!box.classList || !box.classList.contains("pm-bk-n")) { return; }
    var code = codeOf(box), cell = curCell(code); if (!cell) { return; }
    var n = bin(cell.getAttribute("data-new")) || bin(cell.getAttribute("data-old")) || "00000000", k = parseInt(box.getAttribute("data-bit"), 10), at = 7 - k;
    n = n.substring(0, at) + (box.checked ? "1" : "0") + n.substring(at + 1);
    write(code, cells(code).indexOf(cell), parseInt(n, 2));
  });
  list.addEventListener("input", function (e) {
    var el = e.target, cl = el.classList;
    if (!cl) { return; }
    if (cl.contains("pm-bi")) {  // the new value typed as bits: valid with 8 of 0 / 1
      el.value = el.value.replace(/[^01]/g, "");
      if (el.value.length === 8) { var code = codeOf(el), cell = curCell(code); if (cell) { write(code, cells(code).indexOf(cell), parseInt(el.value, 2)); } }
      return;
    }
    if (cl.contains("pm-bnote")) {  // the note of a bit - or the name of a group (its note stands over all its rows)
      var cd = codeOf(el), ix = curIdx(cd), wrap = el.closest(".pm-bnw");
      if (wrap && wrap.hasAttribute("data-g")) {
        var gs0 = groups(cd), all0 = gs0.get(), gr0 = (all0[String(ix)] || [])[parseInt(wrap.getAttribute("data-g"), 10)];
        if (gr0) { gr0.l = el.value; gs0.set(all0); }
        return;
      }
      var st = notes(cd), all = st.get(), key = ix + "." + el.getAttribute("data-bit");
      if (el.value.trim()) { all[key] = el.value; } else { delete all[key]; }
      st.set(all); markCells(cd); return;
    }
    if (cl.contains("pm-gval")) {  // the value of a group as a number (sets its bits)
      var cd2 = codeOf(el), ix2 = curIdx(cd2), gs = groups(cd2), allg = gs.get(), w2 = el.closest(".pm-bnw"), gr = w2 && (allg[String(ix2)] || [])[parseInt(w2.getAttribute("data-g"), 10)];
      if (!gr) { return; }
      var max = (1 << bitsOf(gr.m).length) - 1, v = parseInt(el.value, 10);
      if (isNaN(v) || v < 0 || v > max) { err(cd2, selOf(cd2).getAttribute("data-t-range") + " 0–" + max); return; }
      err(cd2, ""); write(cd2, ix2, gSet(newByte(curCell(cd2)), gr.m, v)); return;
    }
    if (el.tagName === "INPUT" && el.closest(".pm-form")) {  // the hex field typed by hand: the cells follow
      var card = el.closest(".pm-unit"), code2 = card && card.querySelector(".pm-code"), sel = code2 && selOf(code2);
      if (!sel || el.getAttribute("name") !== sel.getAttribute("data-field")) { return; }
      resync(code2);
    }
  });
  list.addEventListener("click", function (e) {
    var t = e.target, c = t.closest && t.closest(".pm-byte");
    if (c) { show(c); return; }
    if (!t.classList) { return; }
    var same = t.closest && t.closest("[name=same_as_old]");
    if (same) {  // New = factory: only the field and the bytes change; nothing is saved before the unit's own Save (without a factory value the button works as it always did)
      var card1 = same.closest(".pm-unit"), code1 = card1 && card1.querySelector(".pm-code"), field1 = code1 && hexField(code1);
      var orig = code1 ? cells(code1).map(function (c) { return c.getAttribute("data-old") || ""; }).join("") : "";
      if (field1 && orig) {
        e.preventDefault();
        field1.value = /\s/.test(field1.value || "") ? orig.replace(/(..)(?=.)/g, "$1 ") : orig;
        resync(code1); dirty(card1);
      }
      return;
    }
    if (t.classList.contains("pm-reset")) {  // take back everything of this control unit that is not saved
      var form = t.closest("form.pm-form"), card0 = form && form.closest(".pm-unit"); if (!form) { return; }
      form.reset();
      Object.keys(form.__hidden || {}).forEach(function (name) { var h = form.querySelector('input[type="hidden"][name="' + name + '"]'); if (h) { h.value = form.__hidden[name]; } });  // a hidden field keeps its edited value through reset()
      Array.prototype.forEach.call(card0.querySelectorAll(".pm-code"), resync);
      dirty(card0); return;
    }
    var code = t.closest && t.closest(".pm-code"); if (!code) { return; }
    if (t.classList.contains("pm-gchip")) { t.setAttribute("aria-pressed", t.getAttribute("aria-pressed") === "true" ? "false" : "true"); err(code, ""); return; }
    if (t.classList.contains("pm-gbtn")) {  // group the chosen bits: their notes become the name of the group
      var sel = selOf(code), idx = curIdx(code), mask = 0;
      Array.prototype.forEach.call(sel.querySelectorAll('.pm-gchip[aria-pressed="true"]'), function (ch) { mask |= 1 << parseInt(ch.getAttribute("data-bit"), 10); });
      if (bitsOf(mask).length < 2) { err(code, sel.getAttribute("data-t-need")); return; }
      var gs = groups(code), allg = gs.get(), ns = notes(code), alln = ns.get(), parts = [];
      bitsOf(mask).forEach(function (b) { var k = idx + "." + b; if (alln[k] && parts.indexOf(alln[k]) < 0) { parts.push(alln[k]); } delete alln[k]; });
      (allg[String(idx)] = allg[String(idx)] || []).push({ m: mask, l: parts.join(" · ") });
      gs.set(allg); ns.set(alln);
      Array.prototype.forEach.call(sel.querySelectorAll(".pm-gchip"), function (ch) { ch.setAttribute("aria-pressed", "false"); });
      err(code, ""); paint(code); return;
    }
    if (t.classList.contains("pm-gdrop")) {  // dissolve a group: its name stays with its lowest bit
      var cd = code, ix = curIdx(cd), g2 = groups(cd), a2 = g2.get(), arr = a2[String(ix)] || [], wd = t.closest(".pm-bnw"), gi = wd ? parseInt(wd.getAttribute("data-g"), 10) : -1, gone = gi >= 0 ? arr.splice(gi, 1)[0] : null;
      if (!arr.length) { delete a2[String(ix)]; }
      g2.set(a2);
      if (gone && gone.l) { var n2 = notes(cd), an = n2.get(); an[ix + "." + bitsOf(gone.m)[0]] = gone.l; n2.set(an); }
      paint(cd);
    }
  });
  list.addEventListener("keydown", function (e) { if ((e.key === "Enter" || e.key === " ") && e.target.classList && e.target.classList.contains("pm-byte")) { e.preventDefault(); show(e.target); } });
  ["input", "change"].forEach(function (ev) { list.addEventListener(ev, function (e) { dirty(e.target.closest && e.target.closest(".pm-unit")); }); });  // after the handlers above: the hidden fields are up to date
  list.addEventListener("toggle", function (e) {  // a control unit opened: its first byte is already chosen, so one goes through the bytes from the start
    var d = e.target; if (d.classList && d.classList.contains("pm-unit") && d.open) { firstByte(d); }
  }, true);
  Array.prototype.forEach.call(list.querySelectorAll("form.pm-form"), function (f) {  // the state as it was loaded: what "not saved" and "Reset" go back to
    f.__snap = snap(f); f.__hidden = {};
    Array.prototype.forEach.call(f.querySelectorAll('input[type="hidden"]'), function (h) { f.__hidden[h.name] = h.value; });
  });
  Array.prototype.forEach.call(list.querySelectorAll("details.pm-unit[open]"), firstByte);
})();



// SORTING - ONE handle for every list a person may put in order (docs/design.md, "The sort handle"). A container [data-sortable] holds items
// [data-sort-item]; each has a .grip (the handle on its left). Drag the handle with the mouse or a finger, or press the arrow keys while it has the
// focus. While you drag, nothing in the page moves but the item itself and a line where it will land. Afterwards the container gets the event
// "sortchange"; with data-sort-post="<url>" the new order is also sent there (order=<data-sort-id>,<data-sort-id>,...).
(function () {
  var drag = null, timer = 0;
  function itemsOf(row) {  // the items of the list the row stands in, in their order
    return Array.prototype.filter.call(row.parentNode.children, function (el) { return el.hasAttribute("data-sort-item"); });
  }
  function relocate(row, best, before) { best.parentNode.insertBefore(row, before ? best : best.nextSibling); }
  function locate() {  // where the dragged item would land: before or after the item whose middle is nearest to the pointer
    var all = itemsOf(drag.row), rects = all.map(function (el) { return el.getBoundingClientRect(); }), best = -1, near = Infinity;
    all.forEach(function (el, i) {
      if (el === drag.row || el.hidden) { return; }  // (a row its condition hides has no place on the screen)
      var d = Math.hypot(drag.x - (rects[i].left + rects[i].width / 2), drag.y - (rects[i].top + rects[i].height / 2));
      if (d < near) { near = d; best = i; }
    });
    if (best < 0) { return { all: all, same: true }; }
    var r = rects[best], before = drag.y < r.top + r.height / 2, from = all.indexOf(drag.row), to = before ? best : best + 1;
    return { all: all, best: all[best], before: before, same: to === from || to === from + 1 };
  }
  function update() {
    var t = locate();
    drag.row.style.transform = "translateY(" + (drag.y - drag.y0 + window.pageYOffset - drag.s0) + "px)";
    t.all.forEach(function (r) { r.classList.remove("sort-before", "sort-after"); });
    if (!t.same) { t.best.classList.add(t.before ? "sort-before" : "sort-after"); }
    drag.at = t;
  }
  function changed(box) {
    box.dispatchEvent(new CustomEvent("sortchange", { bubbles: true }));
    var url = box.getAttribute("data-sort-post");
    if (!url || !window.fetch) { return; }
    var first = box.querySelector("[data-sort-item]"), ids = (first ? itemsOf(first) : []).map(function (el) { return el.getAttribute("data-sort-id"); }).join(",");
    fetch(url, { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: "order=" + encodeURIComponent(ids) })
      .then(function (r) { if (!r.ok) { window.location.reload(); } })
      .catch(function () { window.location.reload(); });
  }
  function stop(drop) {
    if (!drag) { return; }
    var d = drag; drag = null;
    window.clearInterval(timer); timer = 0;
    d.row.classList.remove("sorting"); d.row.style.transform = "";
    (d.at ? d.at.all : []).forEach(function (r) { r.classList.remove("sort-before", "sort-after"); });
    if (drop && d.at && !d.at.same) {
      relocate(d.row, d.at.best, d.at.before);
      changed(d.box);
    }
  }
  document.addEventListener("pointerdown", function (e) {
    var grip = e.target.closest && e.target.closest("[data-sort-item] .grip");
    if (!grip || drag || (e.pointerType === "mouse" && e.button !== 0)) { return; }
    e.preventDefault();
    var row = grip.closest("[data-sort-item]");
    drag = { row: row, box: row.closest("[data-sortable]"), id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, s0: window.pageYOffset, at: null };
    row.classList.add("sorting");
    timer = window.setInterval(function () {  // near the top or the bottom of the screen the page scrolls on by itself
      if (!drag) { return; }
      var h = window.innerHeight;
      if (drag.y < 70) { window.scrollBy(0, -14); } else if (drag.y > h - 70) { window.scrollBy(0, 14); } else { return; }
      update();
    }, 30);
    update();
  });
  document.addEventListener("pointermove", function (e) {
    if (!drag || e.pointerId !== drag.id) { return; }
    drag.x = e.clientX; drag.y = e.clientY;
    update();
  });
  document.addEventListener("pointerup", function (e) { if (drag && e.pointerId === drag.id) { stop(true); } });
  document.addEventListener("pointercancel", function (e) { if (drag && e.pointerId === drag.id) { stop(false); } });
  document.addEventListener("keydown", function (e) {
    if (drag && e.key === "Escape") { stop(false); return; }
    var grip = e.target.closest && e.target.closest("[data-sort-item] .grip"), keys = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1 };
    if (!grip || !keys[e.key]) { return; }
    e.preventDefault();
    var row = grip.closest("[data-sort-item]"), all = itemsOf(row).filter(function (el) { return !el.hidden; }), i = all.indexOf(row), other = all[i + keys[e.key]];
    if (!other) { return; }
    relocate(row, other, keys[e.key] < 0);
    changed(row.closest("[data-sortable]"));
    grip.focus();
  });
})();

// The odometer is edited in place: [data-odo-open] (the pencil beside the figure, the "change" under it, or the ghost odometer of a car without a reading)
// opens the box (a tap on the figure itself does as well) - and closes it again when it is open; Escape closes it too.
(function () {
  function scopeOf(el) { return el.closest(".odo-flip") || el.closest(".odo-card, .odo-edit, .vd-odo") || document; }  /* the flip first: it holds the figure and the box */
  function show(scope, on) {
    var form = scope.querySelector(".odo-entry");
    if (!form) { return; }
    if (scope.classList.contains("odo-flip")) {  /* the figure is a page: it turns up and away, the box lies underneath */
      scope.classList.toggle("open", on);
      var front = scope.querySelector(".odo-front"), back = scope.querySelector(".odo-back");  /* the side that is turned away cannot be tabbed to */
      if (front) { front.inert = on; }
      if (back) { back.inert = !on; }
      if (on) { var field = form.querySelector("input[name=odometer]"); if (field) { field.focus(); } }
      return;
    }
    form.hidden = !on;
    Array.prototype.forEach.call(scope.querySelectorAll(".odo-open"), function (b) { b.hidden = on; });
    if (on) { var input = form.querySelector("input[name=odometer]"); if (input) { input.focus(); } }
  }
  document.addEventListener("click", function (e) {
    Array.prototype.forEach.call(document.querySelectorAll(".odo-flip.open"), function (flip) {  /* a tap anywhere but on the plate turns it back */
      if (!flip.contains(e.target)) { show(flip, false); }
    });
    var open = e.target.closest && e.target.closest("[data-odo-open], .odo-line .odo-drum");  /* the figure itself opens it as well */
    if (!open) { return; }
    var scope = scopeOf(open), form = scope.querySelector(".odo-entry");
    if (form) { show(scope, scope.classList.contains("odo-flip") ? !scope.classList.contains("open") : form.hidden); }
  });
  function fromHash() {  /* a link to #odometer (the start list, a shortcut) turns the plate over to the entry right away */
    if (location.hash !== "#odometer") { return; }
    var flip = document.querySelector(".odo-flip:not(.odo-static)");
    if (flip) { show(flip, true); flip.scrollIntoView({ block: "center" }); return; }
    var open = document.querySelector("[data-odo-open]");
    if (open) { open.click(); }
  }
  fromHash();
  window.addEventListener("hashchange", fromHash);
  document.addEventListener("keydown", function (e) {
    if ((e.key === "Enter" || e.key === " ") && e.target.classList && e.target.classList.contains("odo-front")) { e.preventDefault(); e.target.click(); return; }  /* the figure is a button */
    if (e.key !== "Escape") { return; }
    var form = e.target.closest && e.target.closest(".odo-entry");
    if (form) { show(scopeOf(form), false); }
  });
})();

// The Trips page used to hold its parts as folded windows; they are tabs now. An OLD address (a bookmark, a link in a message) ending in #analysis, #counters or
// #odo-readings leads to the tab that holds it.
(function () {
  var tab = { "#analysis": "analysis", "#counters": "counters", "#odo-readings": "odometer" }[location.hash];
  if (tab && /\/trips\/?$/.test(location.pathname) && !document.getElementById(location.hash.slice(1))) {
    location.replace(location.pathname + "?tab=" + tab);
  }
})();

// A link that points at a folded part of a page opens it: #addcard (the add card of a page) #fuel-add (the form of a new fill-up with its Scan receipt button) and #trip-add (a new trip).
(function () {
  function openReadings() {
    var d = location.hash === "#addcard" ? document.getElementById("addcard") : null;
    if (d && d.tagName === "DETAILS") { d.open = true; d.scrollIntoView(); }
    var panel = /^#(fuel|trip)-add$/.test(location.hash) ? document.getElementById(location.hash.slice(1)) : null;
    if (panel) {  /* after the rest of this script has set its handlers up */
      setTimeout(function () {
        if (panel.hidden) { var b = document.querySelector('[data-toggle-panel="#' + panel.id + '"]'); if (b) { b.click(); } }
        panel.scrollIntoView();
      }, 0);
    }
  }
  openReadings();
  window.addEventListener("hashchange", openReadings);
})();

// The odometer plate runs like a real mechanical counter: every cell is a strip of digits that rolls down through the box and stops on its figure (the cells on the
// right roll longer). Nothing flies in; with reduced motion the figure is simply there.
(function () {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) { return; }
  var cells = document.querySelectorAll(".odo-flip .odo-front .odo-drum:not(.ghost):not(.still) i");
  Array.prototype.forEach.call(cells, function (cell, idx) {
    var d = parseInt(cell.textContent, 10);
    if (isNaN(d)) { return; }
    var pos = Array.prototype.indexOf.call(cell.parentNode.querySelectorAll("i"), cell), n = 5 + pos * 3, strip = document.createElement("span");
    strip.className = "odo-strip";
    strip.style.setProperty("--odo-n", n);
    strip.style.setProperty("--odo-t", (0.9 + pos * 0.12) + "s");
    for (var k = 0; k <= n; k++) {  /* from the top down: the figure, then the ones that came before it */
      var b = document.createElement("span");
      b.textContent = String(((d - k) % 10 + 10) % 10);
      strip.appendChild(b);
    }
    cell.textContent = "";
    cell.appendChild(strip);
    strip.addEventListener("animationend", function () { cell.textContent = String(d); });  /* done rolling: back to one plain digit (small DOM, no layer) */
  });
})();

// Safety net for the roll-in of the odometer: its figures start "invisible" (opacity 0) and an animation makes them appear. In a web app on the home screen the page
// can be drawn while the app is still starting in the background - the animation may then never run, and the plate stays empty (a gap under the range text).
// After a moment, and whenever the page comes back to the front, the animation is switched off: the cells stand there in their final state.
(function () {
  var hiddenOnce = false;
  function settle() { document.documentElement.classList.add("odo-settled"); }
  window.setTimeout(settle, 2600);
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) { hiddenOnce = true; } else if (hiddenOnce) { window.setTimeout(settle, 300); }
  });
  window.addEventListener("pageshow", function (event) { if (event.persisted) { window.setTimeout(settle, 300); } });
})();

// A form with data-sort-save sends itself in the background (with ajax=1) whenever one of its sortable lists is put in order, like the old arrows did.
document.addEventListener("sortchange", function (e) {
  var form = e.target.closest && e.target.closest("form[data-sort-save]");
  if (!form || !window.fetch) { return; }
  var data = new FormData(form); data.append("ajax", "1");
  fetch(form.getAttribute("action"), { method: "POST", credentials: "same-origin", body: data }).catch(function () { window.location.reload(); });
});

// Settings of a plugin with a list (rows of a name and a value): the plus adds a row (from the <template> of the list), the cross removes one; the
// rows are sorted with the handle (above). The rows are numbered again after every change, so the order saved is the order shown.
(function () {
  function numbers(box) {
    var rows = box.querySelectorAll(".lf-row"), key = box.getAttribute("data-lf"), add = box.querySelector(".lf-add");
    Array.prototype.forEach.call(rows, function (row, i) {
      Array.prototype.forEach.call(row.querySelectorAll("[data-cell]"), function (input) { input.name = key + "__" + i + input.getAttribute("data-cell"); });
    });
    if (add) { add.setAttribute("data-n", String(rows.length)); }
  }
  document.addEventListener("sortchange", function (e) { if (e.target.hasAttribute && e.target.hasAttribute("data-lf")) { numbers(e.target); } });
  document.addEventListener("click", function (event) {
    var add = event.target.closest && event.target.closest(".lf-add"), del = event.target.closest && event.target.closest(".lf-row .lf-del");
    var addTpl = event.target.closest && event.target.closest(".lf-addtpl");
    if (addTpl) {  // a ready-made row of the package: the chosen one is appended, then it is an ordinary row
      var tbox = addTpl.closest("[data-lf]"), pick = tbox.querySelector(".lf-pick"), ttpl = tbox.querySelector("template[data-lf-row]");
      if (!ttpl || !pick || !pick.selectedOptions.length || tbox.querySelectorAll(".lf-row").length >= 30) { return; }
      var chosen = pick.selectedOptions[0], trow = ttpl.content.firstElementChild.cloneNode(true);
      Array.prototype.forEach.call(trow.querySelectorAll("[data-cell]"), function (input) {  // n = name, v = value, c0.. = the extra cells (a text field, a number, a date or a choice)
        var cell = input.getAttribute("data-cell");
        input.value = chosen.getAttribute(cell === "n" ? "data-name" : cell === "v" ? "data-value" : "data-" + cell) || "";
      });
      tbox.insertBefore(trow, ttpl);
      numbers(tbox);
    } else if (add) {
      var box = add.closest("[data-lf]"), tpl = box.querySelector("template[data-lf-row]");
      if (!tpl || box.querySelectorAll(".lf-row").length >= 30) { return; }
      var row = tpl.content.firstElementChild.cloneNode(true);
      box.insertBefore(row, tpl);
      numbers(box);
      row.querySelector("input").focus();
    } else if (del) {
      var holder = del.closest("[data-lf]");
      if (holder.querySelectorAll(".lf-row").length <= (parseInt(holder.getAttribute("data-min"), 10) || 0)) { return; }  // at least min_rows stay
      del.closest(".lf-row").remove();
      numbers(holder);
    }
  });
})();


// Settings pages of plugins: a field shows only while its condition holds. The old form: data-showif-key / data-showif-eq (one setting has this value);
// every other form is a tree in data-showif (JSON): {key, equals | not | in | not_in | has} tests, put together with {any: [...]} and {all: [...]}.
// A slider shows its value.
(function () {
  var form = document.querySelector(".set-form");
  if (!form) { return; }
  // The fields of the form by name, collected once per run of apply(): a page with a hundred rows asks a few hundred times, and a search of the whole
  // form for each question cost a tablet a noticeable moment on every keystroke.
  var byName = null;
  function named(name) {
    if (!byName) {
      byName = Object.create(null);
      Array.prototype.forEach.call(form.querySelectorAll("[name]"), function (el) { var n = el.getAttribute("name"); (byName[n] || (byName[n] = [])).push(el); });
    }
    return byName[name] || [];
  }
  function current(key) {
    var els = named(key);
    if (!els.length) {  // a value that has no input (a status line): the value the page drew for it
      var shown = form.querySelector('[data-setting="' + key + '"]');
      return shown ? (shown.getAttribute("data-setting-value") || "") : "";
    }
    var el = els[0];
    if (el.type === "checkbox") { return el.checked ? "1" : "0"; }
    if (el.type === "radio") { var on = Array.prototype.filter.call(els, function (e) { return e.checked; })[0]; return on ? on.value : ""; }
    return el.value;
  }
  function picked(key) {  // a multiselect is a row of boxes named <key>__<value>: the ticked ones; any other setting is its one value
    if (named(key).length) { return [current(key)]; }
    var out = [], boxes = 0, prefix = key + "__", n;
    for (n in byName) {
      if (n.lastIndexOf(prefix, 0) !== 0) { continue; }
      boxes += byName[n].length;
      if (byName[n][0].checked) { out.push(n.slice(prefix.length)); }
    }
    return boxes ? out : [current(key)];
  }
  function holds(c) {
    var i, p;
    if (c.all) { for (i = 0; i < c.all.length; i++) { if (!holds(c.all[i])) { return false; } } return true; }
    if (c.any) { for (i = 0; i < c.any.length; i++) { if (holds(c.any[i])) { return true; } } return false; }
    p = picked(c.key);
    if (c.equals !== undefined) { return p.join(",") === c.equals; }
    if (c.not !== undefined) { return p.join(",") !== c.not; }
    if (c.has !== undefined) { return p.indexOf(c.has) >= 0; }
    var list = c.in || c.not_in || [], hit = false;
    for (i = 0; i < p.length; i++) { if (list.indexOf(p[i]) >= 0) { hit = true; } }
    return c.in ? hit : !hit;
  }
  function rowHolds(c, base) {  // a field of a row: the condition names ANOTHER field of the same row (its name is <base><key>); a field with nothing in it is the empty text
    var i, el, v;
    if (c.all) { for (i = 0; i < c.all.length; i++) { if (!rowHolds(c.all[i], base)) { return false; } } return true; }
    if (c.any) { for (i = 0; i < c.any.length; i++) { if (rowHolds(c.any[i], base)) { return true; } } return false; }
    el = named(base + c.key)[0];
    v = el ? el.value : "";
    if (c.equals !== undefined) { return v === c.equals; }
    if (c.not !== undefined) { return v !== c.not; }
    if (c.in) { return c.in.indexOf(v) >= 0; }
    if (c.not_in) { return c.not_in.indexOf(v) < 0; }
    return true;
  }
  function apply(event) {
    if (event && event.carRenumber) { return; }  // (the rows of a list are being numbered again, fields.js: one run follows when all of them are through)
    byName = null;  // the fields may have been added, taken away or renamed since the last run
    Array.prototype.forEach.call(form.querySelectorAll("[data-rowif]"), function (box) {
      try { box.hidden = !rowHolds(JSON.parse(box.getAttribute("data-rowif")), box.getAttribute("data-rowif-base")); } catch (e) { box.hidden = false; }
    });
    Array.prototype.forEach.call(form.querySelectorAll("[data-showif-key], [data-showif]"), function (box) {
      var tree = box.getAttribute("data-showif"), key = box.getAttribute("data-showif-key");
      if (tree) { try { box.hidden = !holds(JSON.parse(tree)); } catch (e) { box.hidden = false; } }
      else if (key) { box.hidden = current(key) !== box.getAttribute("data-showif-eq"); }
    });
    afterBar();
  }
  function afterBar() {  // a heading or fold that is the first VISIBLE thing after a segmented bar needs no line: the bar already divides
    Array.prototype.forEach.call(form.querySelectorAll(".seg-set"), function (bar) {
      var el = bar.closest(".addon-field"), next = el && el.nextElementSibling, first = true;
      for (; next; next = next.nextElementSibling) {
        if (next.matches(".set-sec, .set-fold")) { next.classList.toggle("after-bar", first && !next.hidden); }
        if (!next.hidden) { first = false; }
      }
    });
  }
  afterBar();
  form.addEventListener("input", apply);
  form.addEventListener("change", apply);
  form.addEventListener("input", function (event) {
    var sl = event.target;
    if (sl && sl.hasAttribute && sl.hasAttribute("data-slider")) {
      var out = sl.parentNode.querySelector(".sl-val");
      if (out) { out.textContent = sl.value + (out.textContent.replace(/^[-0-9.,]+/, "")); }
      fillSlider(sl);
    }
  });
  function fillSlider(sl) {  // the part of the track in front of the thumb is drawn in the accent (--f: 0 ... 1, pc-core.css)
    var lo = parseFloat(sl.min) || 0, hi = parseFloat(sl.max), v = parseFloat(sl.value);
    hi = isNaN(hi) ? 100 : hi;
    sl.style.setProperty("--f", hi > lo && !isNaN(v) ? String(Math.max(0, Math.min(1, (v - lo) / (hi - lo)))) : "0");
  }
  Array.prototype.forEach.call(form.querySelectorAll("[data-slider]"), fillSlider);
  apply();
})();

// Tabs on the settings page of a plugin (a "tab" element in its settings): the links of [data-set-tabs] show the panels [data-tab-panel] and, for the
// first tab, everything marked [data-tabfor]; nothing is lost when you switch (one form). The tab sits in the address (#tab-<id>), also after Save.
(function () {
  var nav = document.querySelector("[data-set-tabs]");
  if (!nav) { return; }
  var form = document.querySelector(".set-form"), action = form ? form.getAttribute("action") : "";
  function fade() {  // many tabs: the bar scrolls sideways; a soft edge shows on the side where there is more
    var left = nav.scrollLeft > 4, right = nav.scrollLeft + nav.clientWidth < nav.scrollWidth - 4;
    nav.setAttribute("data-fade", left && right ? "both" : left ? "left" : right ? "right" : "");
  }
  nav.addEventListener("scroll", fade, { passive: true });
  window.addEventListener("resize", fade);
  function show(id) {
    Array.prototype.forEach.call(nav.querySelectorAll("a[data-tab]"), function (a) {
      var on = a.getAttribute("data-tab") === id;
      a.classList.toggle("on", on);
      if (on) { a.setAttribute("aria-current", "page"); } else { a.removeAttribute("aria-current"); }
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-tab-panel],[data-tabfor]"), function (el) {
      el.hidden = (el.getAttribute("data-tab-panel") || el.getAttribute("data-tabfor")) !== id;
    });
    var panel = document.querySelector('[data-tab-panel="' + id.replace(/"/g, "") + '"]'), card = panel && panel.closest(".addon-set");
    if (card) { card.classList.toggle("is-read", panel.hasAttribute("data-read")); }  // lines to read only: no heading, no Save
    if (form && action) { form.setAttribute("action", action.split("#")[0] + "#tab-" + id); }
    var on = nav.querySelector("a.on");
    if (on && on.scrollIntoView) { on.scrollIntoView({ inline: "center", block: "nearest" }); }  // the shown tab is never hidden at the edge
  }
  nav.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest("a[data-tab]");
    if (!a) { return; }
    e.preventDefault();
    var id = a.getAttribute("data-tab");
    show(id);
    if (window.history && history.replaceState) { history.replaceState(null, "", "#tab-" + id); }
  });
  if (form) {  // a required field in a tab that is not shown would block the save without a word: show its tab (the browser then points at it)
    form.addEventListener("invalid", function (e) {
      var panel = e.target && e.target.closest && e.target.closest("[data-tab-panel]");
      if (panel && panel.hidden) {
        show(panel.getAttribute("data-tab-panel"));
        if (window.history && history.replaceState) { history.replaceState(null, "", "#tab-" + panel.getAttribute("data-tab-panel")); }
      }
    }, true);
  }
  fade();
  var m = /^#tab-(.+)$/.exec(location.hash || "");
  if (m && !nav.querySelector("a.err") && nav.querySelector('a[data-tab="' + m[1].replace(/"/g, "") + '"]')) { show(m[1]); }
})();

// Copy buttons: data-copy holds the text; the button's label flips to data-done for a moment.
document.addEventListener("click", function (e) {
  var b = e.target && e.target.closest && e.target.closest("[data-copy]");
  if (!b) { return; }
  var text = b.getAttribute("data-copy");
  function done() { var old = b.getAttribute("title"); b.setAttribute("title", b.getAttribute("data-done") || ""); b.classList.add("copied"); setTimeout(function () { b.classList.remove("copied"); b.setAttribute("title", old || ""); }, 1500); }
  if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).then(done, done); return; }
  var ta = document.createElement("textarea"); ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
  document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); } catch (err) { /* nothing to do */ } document.body.removeChild(ta); done();
});

// an edit form that unfolds (a trip, a km counter): Cancel shuts it again, the entries as they were
document.addEventListener("click", function (e) {
  var b = e.target && e.target.closest && e.target.closest("[data-fold-close]");
  if (!b) { return; }
  var form = b.closest("form"), box = b.closest("details");
  if (form) { form.reset(); }
  if (box) { box.open = false; }
});

// Equipment list: edit one feature in place, and filter while typing.
document.addEventListener("click", function (e) {
  var t = e.target && e.target.closest ? e.target : null;
  if (!t) { return; }
  var open = t.closest("[data-eqe]"), cancel = t.closest("[data-eqe-cancel]");
  if (!open && !cancel) { return; }
  var li = t.closest("li, [data-action]"); var form = li && li.querySelector(".eq-edit"); var btn = li && li.querySelector("[data-eqe]");
  if (!form && open && li && (li.hasAttribute("data-id") || li.hasAttribute("data-action"))) {  // the edit form is made when it is first needed (one shared template, not one hidden form per row: a long list stays light)
    var tpl = document.getElementById("eq-edit-tpl"), sec = document.getElementById("equipment");
    if (tpl) {
      form = tpl.content.firstElementChild.cloneNode(true);
      var vals = {};
      if (li.hasAttribute("data-action")) {
        form.action = li.getAttribute("data-action");
        try { vals = JSON.parse(li.getAttribute("data-vals") || "{}"); } catch (_) { vals = {}; }
      } else {
        form.action = ((sec && sec.getAttribute("data-item-url")) || "") + li.getAttribute("data-id");
        vals = { title: li.getAttribute("data-title"), code: li.getAttribute("data-code"), status: li.getAttribute("data-status"), category: li.getAttribute("data-cat") };
      }
      Object.keys(vals).forEach(function (k) { if (form.elements[k]) { form.elements[k].value = vals[k] == null ? "" : vals[k]; } });
      var del = form.querySelector("[data-del]"); if (del && li.getAttribute("data-del-action")) { del.setAttribute("formaction", li.getAttribute("data-del-action")); }
      (li.querySelector(".eq-body") || li).appendChild(form);
    }
  }
  if (!form) { return; }
  var show = !!open && form.hidden;
  form.hidden = !show; if (btn) { btn.setAttribute("aria-expanded", show ? "true" : "false"); }
  if (li.classList && li.classList.contains("md-card")) {  // the form stands in the card's place, like a fill-up: brought into view, the Back arrow in the header
    var arrow = document.querySelector("[data-rec-back]"), head = arrow && arrow.closest(".page-head");
    if (head) { head.classList.toggle("rec-open", !!document.querySelector(".md-card > .eq-edit:not([hidden])")); }
    if (show) { li.scrollIntoView({ block: "nearest", behavior: "smooth" }); focusFirstField(form); }
  }
});
document.addEventListener("input", function (e) {
  var box = e.target;
  if (!box || box.id !== "eq-search") { return; }
  var q = box.value.trim().toLowerCase(), shown = 0;
  Array.prototype.forEach.call(document.querySelectorAll(".eq details.eq, details.eq"), function (cat) {
    var any = 0;
    Array.prototype.forEach.call(cat.querySelectorAll("li[data-q]"), function (li) { var hit = !q || li.getAttribute("data-q").indexOf(q) !== -1; li.hidden = !hit; if (hit) { any++; } });
    Array.prototype.forEach.call(cat.querySelectorAll(".eq-gh"), function (h) { var ul = h.nextElementSibling; h.hidden = !!(ul && !ul.querySelector("li:not([hidden])")); });
    cat.hidden = !!q && !any; if (q && any) { cat.open = true; } shown += any;
  });
  Array.prototype.forEach.call(document.querySelectorAll("article[data-q]"), function (a) { var hit = !q || a.getAttribute("data-q").indexOf(q) !== -1; a.hidden = !hit; if (hit) { shown++; } });
  Array.prototype.forEach.call(document.querySelectorAll(".rec-grid > .rec-month"), function (h) { var n = h.nextElementSibling, any = false; while (n && !n.classList.contains("rec-month")) { if (!n.hidden) { any = true; } n = n.nextElementSibling; } h.hidden = !any; });
  var c = document.getElementById("eq-count");
  if (c) { c.textContent = q ? String(shown) : c.getAttribute("data-all") || c.textContent; }
});

// data-open-details="#id": opens that <details> and scrolls to it
document.addEventListener("click", function (e) {
  var b = e.target && e.target.closest && e.target.closest("[data-open-details]");
  if (!b) { return; }
  var d = document.querySelector(b.getAttribute("data-open-details"));
  if (d) { d.open = true; d.scrollIntoView({ behavior: "smooth", block: "center" }); }
});

// equipment area: the two light buttons open their panel below (one at a time)
document.addEventListener("click", function (e) {
  var b = e.target && e.target.closest && e.target.closest("[data-eqpanel]");
  if (!b) { return; }
  var box = b.closest("details.eq"), key = b.getAttribute("data-eqpanel");
  Array.prototype.forEach.call(box.querySelectorAll(".eq-panel"), function (p) { p.hidden = p.getAttribute("data-panel") !== key ? true : !p.hidden; });
});

// data-toggle-panel="#id": shows or hides that panel
document.addEventListener("click", function (e) {
  var b = e.target && e.target.closest && e.target.closest("[data-toggle-panel]");
  if (!b) { return; }
  var p = document.querySelector(b.getAttribute("data-toggle-panel"));
  if (p) {
    p.hidden = !p.hidden;
    if (!p.hidden) {
      var fold = p.closest && p.closest("details");  // a panel inside a folded window: the window opens with it
      if (fold) { fold.open = true; }
      var field = p.querySelector("[data-autofocus]");  // (the search of a list: the cursor is in the box, the keyboard is there)
      if (field) { field.focus({ preventScroll: true }); }
      p.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }
});

// an address that ends in #id opens the folded window with that id (the link of a period, or the page after a counter was saved)
(function () {
  function openTarget() {
    var id = window.location.hash.replace(/^#/, "");
    var el = id ? document.getElementById(id) : null;
    if (el && el.tagName === "DETAILS") { el.open = true; }
  }
  openTarget();
  window.addEventListener("hashchange", openTarget);
})();

// maintenance: the Edit button of a job opens its window (at the top Done with the odometer, below it the form of the job) and shuts it again
document.addEventListener("click", function (e) {
  var b = e.target && e.target.closest && e.target.closest("[data-za-edit], .za-edit [data-eqe-cancel]");  // (Cancel in the job's window shuts it, too)
  if (!b) { return; }
  var card = b.closest(".za-card"), box = card && card.querySelector(".za-edit"), pen = card && card.querySelector("[data-za-edit]");
  if (box) {
    if (b !== pen) { var form = b.closest("form"); if (form) { form.reset(); } }
    box.hidden = !box.hidden; pen.setAttribute("aria-expanded", box.hidden ? "false" : "true");
    if (!box.hidden) { card.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
  }
  var arrow = document.querySelector("[data-rec-back]"), head = arrow && arrow.closest(".page-head");  // an open job has the Back arrow in the header, like an open record card
  if (head) { head.classList.toggle("rec-open", !!document.querySelector("[data-rec-edit].editing, .za-edit:not([hidden]), .md-card > .eq-edit:not([hidden])")); }
});

/* record cards: the pencil turns the card into its form; Cancel or Escape closes it */
(function () {
  var arrow = document.querySelector('[data-rec-back]'), head = arrow && arrow.closest('.page-head');  // an open card puts a Back arrow into the header (the macro page_head has it hidden): on every screen, at the top
  function sync() { if (head) { head.classList.toggle('rec-open', !!document.querySelector('[data-rec-edit].editing, .za-edit:not([hidden]), .md-card > .eq-edit:not([hidden])')); } }
  function close(card) { card.classList.remove('editing'); sync(); }
  function calJump(card) {  // an appointment is opened: the calendar above shows its day (its month, for one that names only the month) - the calendar is plain markup, read again
    var cal = document.getElementById('cal'), month = card.getAttribute('data-cal-month'), day = card.getAttribute('data-cal-day');
    if (!cal || !month || !window.fetch || !window.DOMParser) { return; }
    var sel = cal.querySelector('.cal-d.sel');
    if (day && sel && String(sel.getAttribute('href')).indexOf('day=' + day) > -1) { return; }  // it is on that day already
    fetch(location.pathname + '?month=' + encodeURIComponent(month) + (day ? '&day=' + encodeURIComponent(day) : ''), { credentials: 'same-origin' }).then(function (r) { return r.text(); }).then(function (html) {
      var fresh = new DOMParser().parseFromString(html, 'text/html').getElementById('cal'), now = document.getElementById('cal');
      if (fresh && now) { now.replaceWith(document.importNode(fresh, true)); }
    }).catch(function () { /* offline: the calendar stays where it was */ });
  }
  function open(card) {  // the card turns into its form; the form is brought into view (it is taller than the card was), the cursor only where a mouse is
    card.classList.add('editing');
    sync();
    calJump(card);
    var inline = card.querySelector('.rec-inline');
    if (inline && card.scrollIntoView) { card.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
    focusFirstField(inline);
  }
  document.addEventListener('click', function (e) {  // by the pencil only: a tap on the card does nothing (owner)
    var card = e.target.closest && e.target.closest('[data-rec-edit]');
    if (!card) return;
    if (e.target.closest('[data-rec-cancel]')) { close(card); return; }
    if (e.target.closest('[data-rec-open]')) { open(card); }
  });
  document.addEventListener('keydown', function (e) {
    var card = e.target.closest && e.target.closest('[data-rec-edit]');
    if (card && e.key === 'Escape') close(card);
  });
  document.addEventListener('click', function (e) {  // the arrow in the header: the open card closes, the list is there again (an address with ?edit= loses it, so a reload does not open the card again)
    if (!(e.target.closest && e.target.closest('[data-rec-back]'))) return;
    var open = document.querySelectorAll('[data-rec-edit].editing');
    Array.prototype.forEach.call(open, close);
    Array.prototype.forEach.call(document.querySelectorAll('.za-edit:not([hidden])'), function (box) {  // the jobs of the maintenance page: their window shuts, their button says so
      var card = box.closest('.za-card'), button = card && card.querySelector('[data-za-edit]');
      box.hidden = true;
      if (button) { button.setAttribute('aria-expanded', 'false'); }
    });
    Array.prototype.forEach.call(document.querySelectorAll('.md-card > .eq-edit:not([hidden])'), function (form) {  // a modification that is open
      var button = form.parentElement.querySelector('[data-eqe]');
      form.hidden = true;
      if (button) { button.setAttribute('aria-expanded', 'false'); }
    });
    sync();
    if (/[?&]edit=/.test(location.search) && window.history && history.replaceState) {
      history.replaceState(null, '', location.pathname + location.search.replace(/([?&])edit=[^&]*&?/, '$1').replace(/[?&]$/, '') + location.hash);
    }
    if (open[0] && open[0].scrollIntoView) { open[0].scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
  });
  sync();  // a card that comes open from the server (a saved entry that had an error, ?edit=) has the arrow from the start
})();

// Region card: how far this device's clock is from the server's (a wrong clock confuses times shown "like on the device")
(function () {
  var now = document.querySelector(".rg-now[data-now]");
  if (!now) { return; }
  var server = Date.parse(now.getAttribute("data-now")), diff = Math.round(Math.abs(Date.now() - server) / 60000);
  if (!isNaN(diff) && diff >= 2) {
    var el = now.querySelector(".rg-skew");
    if (el) { el.textContent = (now.getAttribute("data-skew") || "").replace("{n}", String(diff)); el.hidden = false; }
  }
})();
(function () {
  /* round icon buttons (the header actions above all) show no text on a narrow screen: their name is in aria-label (screen readers) AND in title (the hover text) - a button that has only one of the two gets the other, one with neither takes its own text */
  document.querySelectorAll(".page-head .actions .button, .page-head .actions button, .icon-btn, .back-btn, .cur-switch, .round-del, .wd-eye, .wd-edit-btn, .vsw-x").forEach(function (el) {
    var label = el.getAttribute("aria-label");
    if (label) { if (!el.title) { el.title = label; } return; }
    if (el.title) { el.setAttribute("aria-label", el.title); return; }
    var text = (el.textContent || "").replace(/\s+/g, " ").trim();
    if (text) { el.setAttribute("aria-label", text); el.title = text; }
  });
})();


// [data-show-with="<selector of a switch>"]: this part is shown only while that switch is on, [data-hide-with]: only while it is off - what depends on a
// switch folds away (and comes back) at once, the page shows only what is in use.
(function () {
  function sync(root) {
    Array.prototype.forEach.call((root || document).querySelectorAll("[data-show-with],[data-hide-with]"), function (el) {
      var shows = el.hasAttribute("data-show-with"), sw = document.querySelector(el.getAttribute(shows ? "data-show-with" : "data-hide-with"));
      if (sw && sw.type === "checkbox") { el.hidden = shows ? !sw.checked : sw.checked; }
    });
  }
  document.addEventListener("change", function (e) { if (e.target && e.target.type === "checkbox") { sync(); } });
  sync();
})();

// Tab bars wider than the screen scroll sideways (a phone, German words): the active tab is brought into view first, and the edge where there is
// more fades out, so nothing looks cut off by mistake.
(function () {
  var bars = document.querySelectorAll(".seg-tabs, .seg-set");
  if (!bars.length) { return; }
  function edges(bar) {
    var max = bar.scrollWidth - bar.clientWidth;
    bar.classList.toggle("more-l", bar.scrollLeft > 2);
    bar.classList.toggle("more-r", bar.scrollLeft < max - 2);
  }
  Array.prototype.forEach.call(bars, function (bar) {
    var on = bar.querySelector("a.on, a[aria-current], label:has(input:checked)"), pending = false;
    if (on && bar.scrollWidth > bar.clientWidth + 1) { bar.scrollLeft = on.offsetLeft - (bar.clientWidth - on.offsetWidth) / 2; }
    edges(bar);
    bar.addEventListener("scroll", function () {
      if (pending) { return; }
      pending = true;
      requestAnimationFrame(function () { pending = false; edges(bar); });
    }, { passive: true });
  });
  window.addEventListener("resize", function () { Array.prototype.forEach.call(bars, edges); });
})();

// A long title in a tile (an appointment, a task, a station) at half width: the type gets a little smaller - down to 15px - until its longest word fits,
// so that no word is torn apart ("Verbandskas-ten"). Only when even that is not enough does it break at a syllable (the CSS does that).
(function () {
  var MIN = 15, timer = 0;
  function noBreaks(el, on) {
    ["hyphens", "-webkit-hyphens"].forEach(function (name) { if (on) { el.style.setProperty(name, "none"); } else { el.style.removeProperty(name); } });
    if (on) { el.style.setProperty("overflow-wrap", "normal"); } else { el.style.removeProperty("overflow-wrap"); }
  }
  function fit(el) {
    el.style.removeProperty("font-size");
    var size = parseFloat(window.getComputedStyle(el).fontSize);
    if (!size || !el.clientWidth) { return; }
    noBreaks(el, true);
    while (el.scrollWidth > el.clientWidth + 0.5 && size > MIN) { size -= 1; el.style.fontSize = size + "px"; }
    noBreaks(el, false);
  }
  function run() { Array.prototype.forEach.call(document.querySelectorAll(".wd-v:not(.wd-fixed)"), fit); }
  function later() { window.clearTimeout(timer); timer = window.setTimeout(run, 120); }
  window.caFitTiles = run;  // a live update draws the tiles anew (livepoll.js): they are fitted again, or a long word broke apart after a while
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", run); } else { run(); }
  if (document.fonts && document.fonts.ready) { document.fonts.ready.then(run); }
  window.addEventListener("resize", later);
  window.addEventListener("orientationchange", later);
})();

// A page that waits for something to happen elsewhere (a login in another tab) loads itself again: <p data-autoreload="4"> = every 4 seconds.
(function () {
  var el = document.querySelector("[data-autoreload]");
  if (!el) { return; }
  var seconds = parseInt(el.getAttribute("data-autoreload"), 10) || 5;
  window.setTimeout(function () { window.location.reload(); }, Math.max(2, seconds) * 1000);
})();


// The symbol picker of a form (the symbol of a job): the chip in front of the title opens a grid under it, filled from a shared <template> the first time. A choice goes into
// the hidden field `icon` of the form and into the chip, and the grid closes. The radios only keep the group together; the hidden field is what counts.
(function () {
  function fill(panel) {
    var tpl = document.getElementById(panel.getAttribute("data-pick"));
    if (!tpl || panel.firstChild) { return; }
    panel.appendChild(tpl.content.cloneNode(true));
    var cur = panel.getAttribute("data-cur") || "";
    Array.prototype.forEach.call(panel.querySelectorAll("input"), function (i) {
      i.name = panel.id + "-choice";
      if (i.value === cur) { i.checked = true; }
    });
  }
  document.addEventListener("click", function (event) {
    var opener = event.target.closest && event.target.closest("[data-pick-open]");
    if (!opener) { return; }
    var panel = document.getElementById(opener.getAttribute("data-pick-open"));
    if (!panel) { return; }
    fill(panel);
    panel.hidden = !panel.hidden;
    opener.setAttribute("aria-expanded", panel.hidden ? "false" : "true");
  });
  document.addEventListener("change", function (event) {
    var radio = event.target, panel = radio.closest && radio.closest(".pickpanel[data-pick]");
    if (!panel || radio.type !== "radio") { return; }
    var form = panel.closest("form"), hidden = form && form.querySelector("input[type=hidden][name=icon]");
    var chip = document.querySelector('[data-pick-open="' + panel.id + '"]'), glyph = radio.nextElementSibling && radio.nextElementSibling.firstElementChild;
    if (hidden) { hidden.value = radio.value; }
    panel.setAttribute("data-cur", radio.value);
    if (chip && glyph) { chip.innerHTML = ""; chip.appendChild(glyph.cloneNode(true)); chip.setAttribute("aria-expanded", "false"); }
    panel.hidden = true;
  });
})();

// The clock of the tile *Waiting for the car* (Security, tab Diagnosis): the plugin says how many seconds the car needs until its next contact; the browser counts them down from the figure the server
// wrote (data-clock) - at the end of the time the ring says that it is soon (dots). It lives here, not in livepoll.js: a car without a live source has no live poll, and the clock must tick there too. A page that is read again brings a new figure; the element is a new one then and starts from it.
(function () {
  function tick() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-clock]"), function (el) {
      if (!el._end) { el._end = Date.now() + (parseInt(el.getAttribute("data-clock"), 10) || 0) * 1000; }
      var s = Math.max(0, Math.ceil((el._end - Date.now()) / 1000));
      var t = s ? Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2) : "…";
      if (el.textContent !== t) { el.textContent = t; }
      if (!s && !document.body.hasAttribute("data-live-poll") && !el._again) {  // the time is up and nothing reads the page by itself (no live poll): read it again now and then until the state changes
        el._again = setTimeout(function () { if (!document.hidden) { location.reload(); } else { el._again = 0; } }, 4000);
      }
    });
  }
  tick();  // a clock that is there when the page is read starts to count at once (one that a poll brings in starts with the next beat)
  setInterval(tick, 1000);
})();

// the two money fields of a form (price per litre, total) are typed in the same currency: choosing one chooses the other
document.addEventListener("change", (e) => {
  const pick = e.target.closest("select[data-cur]");
  if (!pick) return;
  pick.form.querySelectorAll("select[data-cur]").forEach((s) => {
    s.value = pick.value;
    const field = s.parentElement.querySelector("input");
    field.placeholder = s.selectedOptions[0].dataset.ph;  // the example in the empty field, in this money
  });
});

// Stations and prices: one country at a time; the names of the countries come from the browser, in the language of the page.
document.querySelectorAll("select[data-land]").forEach((sel) => {
  if (window.Intl && Intl.DisplayNames) {
    const names = new Intl.DisplayNames([document.documentElement.lang || "en"], { type: "region" });
    const chosen = sel.value;
    const opts = Array.from(sel.options);
    opts.forEach((o) => { o.textContent = names.of(o.value) || o.value; });
    opts.sort((a, b) => a.textContent.localeCompare(b.textContent)).forEach((o) => sel.appendChild(o));
    sel.value = chosen;
  }
  sel.addEventListener("change", () => {
    sel.closest(".sub-card").querySelectorAll("[data-cc]").forEach((b) => { b.hidden = b.dataset.cc !== sel.value; });
  });
});
// The page kind "display": while the car says Live (data-dsp-refresh="5") the values are read again every few seconds, the rest of the page stays.
(function () {
  var root = document.getElementById("dsp-root");
  if (!root || !root.getAttribute("data-dsp-refresh") || !window.fetch) { return; }
  var seconds = Math.max(2, parseInt(root.getAttribute("data-dsp-refresh"), 10) || 5);
  window.setInterval(function () {
    if (document.hidden || root.querySelector("dialog[open]")) { return; }
    window.fetch(window.location.href, { credentials: "same-origin" }).then(function (r) { return r.text(); }).then(function (html) {
      var doc = new DOMParser().parseFromString(html, "text/html");
      var next = doc.getElementById("dsp-root");
      if (next) { root.innerHTML = next.innerHTML; root.setAttribute("data-dsp-refresh", next.getAttribute("data-dsp-refresh") || ""); }
    }).catch(function () {});
  }, seconds * 1000);
})();


// A page that reads itself again every few seconds (the log of a plugin, a table page): the element #auto-root with data-auto="<seconds>" is replaced by the same element
// of a fresh copy of the page. Folding blocks stay as they are (open or closed), the scroll of an inner list stays, nothing happens while a window is open or a field is in use.
(function () {
  var root = document.getElementById("auto-root");
  if (!root || !window.fetch || !window.DOMParser) { return; }
  var seconds = Math.max(3, parseInt(root.getAttribute("data-auto"), 10) || 5);
  var live = document.querySelector("[data-live-switch]");  // (Log data: the person may stop the reading; kept on this device)
  if (live) {
    try { live.checked = window.localStorage.getItem("ca.live") !== "0"; } catch (e) { /* no storage: it starts on */ }
    live.addEventListener("change", function () { try { window.localStorage.setItem("ca.live", live.checked ? "1" : "0"); } catch (e) { /* kept for this page only */ } });
  }
  window.setInterval(function () {
    if (live && !live.checked) { return; }
    var a = document.activeElement;
    if (document.hidden || document.querySelector("dialog[open]") || (a && a !== live && /^(input|textarea|select)$/i.test(a.tagName)) || (window.getSelection && String(window.getSelection()).length)) { return; }
    var address = window.location.href.split("#")[0], part = root.getAttribute("data-part");  // (a page that can give only this part saves the rest)
    if (part) { address += (address.indexOf("?") < 0 ? "?" : "&") + "part=" + part; }
    window.fetch(address, { credentials: "same-origin", cache: "no-store" }).then(function (r) { return r.text(); }).then(function (html) {
      var next = new DOMParser().parseFromString(html, "text/html").getElementById("auto-root");
      if (!next || next.innerHTML === root.innerHTML) { return; }
      var open = Array.prototype.map.call(root.querySelectorAll("details"), function (d) { return d.open; });
      var scrolls = Array.prototype.map.call(root.querySelectorAll(".dbg-log"), function (d) { return d.scrollTop; });
      root.innerHTML = next.innerHTML;
      Array.prototype.forEach.call(root.querySelectorAll("details"), function (d, i) { if (open[i] !== undefined) { d.open = open[i]; } });
      Array.prototype.forEach.call(root.querySelectorAll(".dbg-log"), function (d, i) { if (scrolls[i]) { d.scrollTop = scrolls[i]; } });
    }).catch(function () {});
  }, seconds * 1000);
})();


// A link such as ".../settings#field-mode" leads to that field of the settings: it scrolls into view and is marked for a moment (the CSP forbids inline scripts).
(function () {
  var m = /^#field-([a-z][a-z0-9_]*)$/.exec(window.location.hash || "");
  var el = m ? document.querySelector('[name="' + m[1] + '"]') : null;
  if (!el) { return; }
  var box = el.closest("label, .ad-row, .card") || el;
  box.classList.add("field-hit");
  if (box.scrollIntoView) { box.scrollIntoView({ block: "center" }); }
  window.setTimeout(function () { box.classList.remove("field-hit"); }, 4000);
})();


// The page kind "chart": one series over time as an SVG line - zoom (wheel / pinch), pan (drag), a cross-hair with value, date and time (hover / press),
// a jump to a drive (list and arrows), a dashed cut where a drive ends, a double tap shows everything. The data comes from series.json (the CSP forbids inline scripts).
(function () {
  var box = document.getElementById("chart");
  var svg = document.getElementById("chart-svg");
  if (!box || !svg || !window.fetch) { return; }
  var NS = "http://www.w3.org/2000/svg", H = 320, PAD = { l: 64, r: 12, t: 10, b: 26 };
  var drives = [], unit = "", view = null, full = null, hover = null, pointers = {}, pinch = null, last = null;
  var read = document.getElementById("chart-read"), driveSel = document.getElementById("chart-drive");
  function el(name, attrs) { var e = document.createElementNS(NS, name); for (var k in attrs) { e.setAttribute(k, attrs[k]); } return e; }
  function width() { return Math.max(260, svg.clientWidth || box.clientWidth || 600); }
  function stamp(t, long) { var d = new Date(t * 1000); return long ? d.toLocaleDateString() + " " + d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : null; }
  function real(x) { var best = null, dist = Infinity; drives.forEach(function (d) { if (!d.points.length) { return; } var a = d.points[0][2], b = d.points[d.points.length - 1][2], k = x < a ? a - x : (x > b ? x - b : 0); if (k < dist) { dist = k; best = d; } }); if (!best) { return x; } var q = best.points[0]; return q[0] + Math.max(0, Math.min(x, best.points[best.points.length - 1][2]) - q[2]); }
  function multi() { var n = 0; drives.forEach(function (d) { if (d.points.some(function (p) { return p[2] >= view[0] && p[2] <= view[1]; })) { n++; } }); return n > 1; }
  function tick(t, span) { var d = new Date(t * 1000); return multi() ? d.toLocaleDateString([], { day: "2-digit", month: "2-digit" }) + " " + d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); }
  function extent(list) { var a = Infinity, b = -Infinity; list.forEach(function (d) { d.points.forEach(function (p) { if (p[2] < a) { a = p[2]; } if (p[2] > b) { b = p[2]; } }); }); return a <= b ? [a, b === a ? a + 1 : b] : null; }
  function setView(a, b) { var f = full; if (!f) { return; } var min = Math.min(60, f[1] - f[0]); if (b - a < min) { var m = (a + b) / 2; a = m - min / 2; b = m + min / 2; } if (a < f[0]) { b += f[0] - a; a = f[0]; } if (b > f[1]) { a -= b - f[1]; b = f[1]; } view = [Math.max(f[0], a), Math.min(f[1], b)]; draw(); }
  function draw() {
    var w = width(), x0 = PAD.l, x1 = w - PAD.r, y0 = H - PAD.b, y1 = PAD.t;
    svg.setAttribute("viewBox", "0 0 " + w + " " + H); svg.setAttribute("height", H);
    while (svg.firstChild) { svg.removeChild(svg.firstChild); }
    if (!view) { return; }
    var lo = Infinity, hi = -Infinity;
    drives.forEach(function (d) { d.points.forEach(function (p) { if (p[2] >= view[0] && p[2] <= view[1]) { if (p[1] < lo) { lo = p[1]; } if (p[1] > hi) { hi = p[1]; } } }); });
    if (lo > hi) { lo = 0; hi = 1; }
    if (lo === hi) { lo -= 1; hi += 1; }
    var padv = (hi - lo) * 0.08; lo -= padv; hi += padv;
    function X(t) { return x0 + (t - view[0]) / (view[1] - view[0]) * (x1 - x0); }
    function Y(v) { return y0 - (v - lo) / (hi - lo) * (y0 - y1); }
    for (var i = 0; i <= 4; i++) { var v = lo + (hi - lo) * i / 4, y = Y(v); svg.appendChild(el("line", { x1: x0, x2: x1, y1: y, y2: y, "class": "ch-grid" })); var tx = el("text", { x: x0 - 6, y: y + 4, "class": "ch-ax", "text-anchor": "end" }); tx.textContent = (Math.abs(v) >= 100 ? v.toFixed(0) : v.toFixed(1)) + (unit && i === 4 ? " " + unit : ""); svg.appendChild(tx); }
    for (var j = 0; j <= 4; j++) { var t = view[0] + (view[1] - view[0]) * j / 4, tl = el("text", { x: X(t), y: H - 8, "class": "ch-ax", "text-anchor": j === 0 ? "start" : (j === 4 ? "end" : "middle") }); tl.textContent = tick(real(t), view[1] - view[0]); svg.appendChild(tl); }
    drives.forEach(function (d, n) {
      if (n > 0 && d.points.length && d.points[0][2] - gap / 2 >= view[0] && d.points[0][2] - gap / 2 <= view[1]) { svg.appendChild(el("line", { x1: X(d.points[0][2] - gap / 2), x2: X(d.points[0][2] - gap / 2), y1: y1, y2: y0, "class": "ch-cut" })); }
      var path = "", pen = false;
      d.points.forEach(function (p) { if (p[2] < view[0] - (view[1] - view[0]) || p[2] > view[1] + (view[1] - view[0])) { pen = false; return; } path += (pen ? "L" : "M") + X(p[2]).toFixed(1) + "," + Y(p[1]).toFixed(1); pen = true; });
      if (path) { svg.appendChild(el("path", { d: path, "class": "ch-line" })); }
    });
    if (hover) { var hx = X(hover[2]); svg.appendChild(el("line", { x1: hx, x2: hx, y1: y1, y2: y0, "class": "ch-cross" })); svg.appendChild(el("circle", { cx: hx, cy: Y(hover[1]), r: 4, "class": "ch-dot" })); }
    svg._map = { x0: x0, x1: x1 };
  }
  function nearest(px) {
    var m = svg._map; if (!m || !view) { return null; }
    var t = view[0] + (px - m.x0) / (m.x1 - m.x0) * (view[1] - view[0]), best = null, dist = Infinity;
    drives.forEach(function (d) { d.points.forEach(function (p) { var k = Math.abs(p[2] - t); if (k < dist) { dist = k; best = p; } }); });
    return best;
  }
  function localX(e) { var r = svg.getBoundingClientRect(); return (e.clientX - r.left) * (width() / r.width); }
  var label = "";
  function title() { return label ? label + (unit ? " (" + unit + ")" : "") : "\u00a0"; }
  function show(p) { hover = p; read.textContent = p ? (Math.round(p[1] * 100) / 100) + (unit ? " " + unit : "") + " · " + stamp(p[0], true) : title(); draw(); }
  function selectLast(k) { var a = drives.slice(-k).filter(function (d) { return d.points.length; }); var e = a.length ? extent(a) : null; if (e) { full0(); setView(e[0], e[1]); } }
  function selectDrive(n) {
    if (typeof n === "string") { driveSel.value = n; selectLast(parseInt(n.slice(5), 10)); return; }
    if (n < 0) { driveSel.value = "all"; setView(full[0], full[1]); return; }
    driveSel.value = String(n); var e = extent([drives[n]]); if (e) { var pad = (e[1] - e[0]) * 0.02; full0(); setView(e[0] - pad, e[1] + pad); }
  }
  function full0() { var keep = view; full = extent(drives); view = keep; }
  var gap = 60;
  function compress() {
    var total = 0; drives.forEach(function (d) { if (d.points.length) { total += d.points[d.points.length - 1][0] - d.points[0][0]; } });
    gap = Math.max(60, total * 0.04); var off = 0;
    drives.forEach(function (d, n) { if (!d.points.length) { return; } var t0 = d.points[0][0]; if (n > 0) { off += gap; } d.points.forEach(function (p) { p[2] = off + (p[0] - t0); }); off += d.points[d.points.length - 1][0] - t0; });
  }
  function load(key) {
    window.fetch(box.getAttribute("data-url") + "?key=" + encodeURIComponent(key), { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (d) {
      drives = d.drives || []; unit = d.unit || ""; label = d.label || ""; compress(); hover = null; read.textContent = title(); 
      driveSel.innerHTML = ""; var all = document.createElement("option"); all.value = "all"; all.textContent = "\u2013"; driveSel.appendChild(all);
      [3, 5, 10, 20].forEach(function (k) { if (drives.length > k) { var l = document.createElement("option"); l.value = "last:" + k; l.textContent = (box.getAttribute("data-last") || "").replace("{n}", k); driveSel.appendChild(l); } });
      drives.forEach(function (dr, n) { var o = document.createElement("option"); o.value = String(n); o.textContent = (n + 1) + " \u00b7 " + (dr.points.length ? stamp(dr.points[0][0], true) : ""); driveSel.appendChild(o); });
      full = extent(drives); document.getElementById("chart-empty").hidden = !!full; svg.style.display = full ? "" : "none";
      view = full ? full.slice() : null; draw();
      if (drives.length > 1) { selectDrive(drives.length - 1); }
    }).catch(function () {});
  }
  svg.addEventListener("wheel", function (e) { if (!view) { return; } e.preventDefault(); var m = svg._map, f = (localX(e) - m.x0) / (m.x1 - m.x0), c = view[0] + f * (view[1] - view[0]), k = e.deltaY < 0 ? 0.8 : 1.25; setView(c - (c - view[0]) * k, c + (view[1] - c) * k); }, { passive: false });
  svg.addEventListener("pointerdown", function (e) { pointers[e.pointerId] = { x: localX(e), cx: e.clientX }; svg.setPointerCapture(e.pointerId); last = { x: localX(e), v: view ? view.slice() : null, moved: false }; var ids = Object.keys(pointers); if (ids.length === 2) { pinch = { d: Math.abs(pointers[ids[0]].cx - pointers[ids[1]].cx) || 1, v: view.slice(), c: (pointers[ids[0]].x + pointers[ids[1]].x) / 2 }; } });
  svg.addEventListener("pointermove", function (e) {
    if (!view) { return; }
    var p = pointers[e.pointerId];
    if (p) { p.x = localX(e); p.cx = e.clientX; }
    var ids = Object.keys(pointers), m = svg._map;
    if (ids.length === 2 && pinch) { var d = Math.abs(pointers[ids[0]].cx - pointers[ids[1]].cx) || 1, f = (pinch.c - m.x0) / (m.x1 - m.x0), c = pinch.v[0] + f * (pinch.v[1] - pinch.v[0]), k = pinch.d / d; setView(c - (c - pinch.v[0]) * k, c + (pinch.v[1] - c) * k); return; }
    if (p && last && Math.abs(localX(e) - last.x) > 4) { last.moved = true; }
    if (p && last && last.moved && ids.length === 1) { var dt = (last.x - localX(e)) / (m.x1 - m.x0) * (last.v[1] - last.v[0]); setView(last.v[0] + dt, last.v[1] + dt); return; }
    show(nearest(localX(e)));
  });
  function up(e) { delete pointers[e.pointerId]; pinch = null; }
  svg.addEventListener("pointerup", up); svg.addEventListener("pointercancel", up);
  svg.addEventListener("dblclick", function () { if (full) { driveSel.value = "all"; setView(full[0], full[1]); } });
  svg.addEventListener("mouseleave", function () { show(null); });
  driveSel.addEventListener("change", function () { var v = driveSel.value; selectDrive(v === "all" ? -1 : (v.indexOf("last:") === 0 ? v : parseInt(v, 10))); });
  document.getElementById("chart-prev").addEventListener("click", function () { var n = isNaN(parseInt(driveSel.value, 10)) ? drives.length : parseInt(driveSel.value, 10); if (drives.length) { selectDrive(Math.max(0, n - 1)); } });
  document.getElementById("chart-next").addEventListener("click", function () { var n = isNaN(parseInt(driveSel.value, 10)) ? -1 : parseInt(driveSel.value, 10); if (drives.length) { selectDrive(Math.min(drives.length - 1, n + 1)); } });
  document.getElementById("chart-all").addEventListener("click", function () { if (full) { driveSel.value = "all"; setView(full[0], full[1]); } });
  document.getElementById("chart-series").addEventListener("change", function () { load(this.value); });
  window.addEventListener("resize", draw);
  load(box.getAttribute("data-key"));
})();


// The inner tabs of a "display" page: the last one chosen is remembered per car and page in this browser; a page opened without ?g= goes to it.
(function () {
  var bar = document.getElementById("dsp-groups");
  if (!bar || !window.localStorage) { return; }
  var key = "dsp.g." + bar.getAttribute("data-key");
  var on = bar.querySelector("a.on");
  var saved = window.localStorage.getItem(key);
  if (!/[?&]g=/.test(window.location.search) && saved && on && on.getAttribute("data-g") !== saved) {
    var link = bar.querySelector('a[data-g="' + saved.replace(/[^a-z0-9_]/gi, "") + '"]');
    if (link) { window.location.replace(link.getAttribute("href")); return; }
  }
  bar.addEventListener("click", function (e) {
    var a = e.target.closest("a[data-g]");
    if (a) { window.localStorage.setItem(key, a.getAttribute("data-g")); }
  });
})();

// The opening sweep: bars and marks drive 0 -> 100 % -> their value ONCE when a page opens (never when values refresh, never when the page comes back to the front,
// never for people who asked for less motion). Who gets it: a ring or bar of a page whose package says animate "sweep" (data-animate; the styles do the moving, pc-core.css),
// and the tiles of the start page of a car that has the switch on (Car tab of the settings; body[data-sweep]): moved here, the same way - but only when the last time
// on this device (per car, localStorage) is more than 5 minutes ago, so a tap on Home does not play it every time. A cell that the page draws again later is new and stays still.
(function () {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) { return; }
  function run() {
    Array.prototype.forEach.call(document.querySelectorAll('.dsp[data-animate="sweep"]'), function (c) { c.classList.add("is-sweep"); });
    if (!document.body.getAttribute("data-sweep") || !document.getElementById("wgrid") || !document.body.animate || document.hidden) { return; }
    var car = (window.location.pathname.match(/\/v\/([^/]+)/) || [])[1] || "", key = "ca.sweep." + car, now = Date.now();
    try {
      var last = parseInt(window.localStorage.getItem(key), 10);
      if (last && now - last < 5 * 60 * 1000 && now >= last) { return; }
      window.localStorage.setItem(key, String(now));
    } catch (e) { /* no storage (private mode): it plays every time */ }
    var ease = { duration: 1600, easing: "cubic-bezier(.4, 0, .2, 1)" }, budget = 40, high = window.innerHeight || 800;
    function pick(selector) {  // only what is in view (what is below is not seen playing), and at most 40 things on the whole page: a big dashboard stays light
      return Array.prototype.filter.call(document.querySelectorAll(selector), function (el) {
        if (budget <= 0) { return false; }
        var r = el.getBoundingClientRect();
        if (r.bottom < 0 || r.top > high) { return false; }
        budget -= 1;
        return true;
      });
    }
    pick("#wgrid circle.rg-arc").forEach(function (c) {  // a ring (driving style and the like): 0 -> full -> its value
      var d = c.getAttribute("stroke-dasharray");
      if (d) { c.animate([{ strokeDasharray: "0 100" }, { strokeDasharray: "100 100", offset: 0.45 }, { strokeDasharray: d }], ease); }
    });
    pick("#wgrid .bar-fill, #wgrid .ds-bar > u, .range-block .bar-fill").forEach(function (f) {  // the bars of the tiles AND the range bar above them: scaled (the graphics card does that), not widened (that would lay the page out again on every frame)
      var own = f.getBoundingClientRect().width, full = f.parentNode.getBoundingClientRect().width;  // (the track may be an inline element: it has no clientWidth)
      if (own > 0 && full > 0) {
        f.style.transformOrigin = "0 50%";
        f.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(" + full / own + ")", offset: 0.45 }, { transform: "scaleX(1)" }], ease);
      }
    });
    pick("#wgrid svg.minibars rect.mb").forEach(function (r, i) {  // the small columns (mileage, last trip): they grow from the bottom, one after the other
      r.style.transformBox = "fill-box";
      r.style.transformOrigin = "50% 100%";
      r.animate([{ transform: "scaleY(0)" }, { transform: "scaleY(1)" }], { duration: 900, delay: i * 70, easing: "cubic-bezier(.2, .7, .2, 1)", fill: "backwards" });
    });
    pick("#wgrid svg.spark").forEach(function (g) {  // a curve (fuel, consumption): the line draws itself, area and dot fade in
      var line = g.querySelector(".sp-line"), area = g.querySelector(".sp-area"), dot = g.querySelector(".sp-dot");
      if (line && line.getTotalLength) {
        var len = line.getTotalLength();
        line.animate([{ strokeDasharray: len + " " + len, strokeDashoffset: len }, { strokeDasharray: len + " " + len, strokeDashoffset: 0 }], { duration: 1400, easing: "ease-out" });
      }
      if (area) { area.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 900, delay: 700, easing: "ease-out", fill: "backwards" }); }
      if (dot) { dot.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 300, delay: 1300, fill: "backwards" }); }
    });
    pick("#wgrid .dpf-scale > i").forEach(function (m) {
      var l = window.getComputedStyle(m).left;
      m.animate([{ left: "0px" }, { left: m.parentNode.clientWidth + "px", offset: 0.45 }, { left: l }], ease);
    });
  }
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", run); } else { run(); }
  if (document.fonts && document.fonts.ready) { document.fonts.ready.then(run); }
})();

/* Warning bar (warnbar.py): only icons; a click opens the field with its name and line, a second click on it follows its link. Another field closes the first, and
   after 10 s all close. Heard on the document, not on the bar: the live poll draws a new bar (livepoll.js). In the capture phase, so that the first click on a field
   with a link stops it before the app changes the page (softnav.js). */
(function () {
  var timer = null;
  function closeAll() {
    document.querySelectorAll("[data-wbar] .wchip.open").forEach(function (c) { c.classList.remove("open"); });
    clearTimeout(timer);
  }
  document.addEventListener("click", function (e) {
    var chip = e.target.closest && e.target.closest("[data-wbar] .wchip");
    if (!chip) { if (!(e.target.closest && e.target.closest("[data-wbar]"))) { closeAll(); } return; }
    if (chip.classList.contains("open")) { clearTimeout(timer); timer = setTimeout(closeAll, 10000); return; }  // second click: the link (if any) goes on
    e.preventDefault();
    closeAll();
    chip.classList.add("open");
    timer = setTimeout(closeAll, 10000);
  }, true);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeAll(); });
})();

// Enter in a field saves. In the forms whose bar begins with Delete the browser would press THAT one (and its question has OK chosen: a second Enter deleted the entry).
document.addEventListener("keydown", function (e) {
  var el = e.target;
  if (e.key !== "Enter" || e.defaultPrevented || e.isComposing || !el || !el.form || el.tagName !== "INPUT" || /^(button|submit|checkbox|radio|file)$/.test(el.type)) { return; }
  var save = el.form.querySelector(".form-bar button.primary:not([type=button])"), first = el.form.querySelector("button:not([type]), button[type=submit]");
  if (!save || !first || first === save) { return; }
  e.preventDefault();
  if (save.disabled) { return; }  // (the form says above why it cannot be saved)
  if (el.form.requestSubmit) { el.form.requestSubmit(save); } else { save.click(); }
});

// an edit that could not be saved comes back: its entry is open again with what was typed
Array.prototype.forEach.call(document.querySelectorAll("[data-typed]"), function (box) {
  var typed;
  try { typed = JSON.parse(box.getAttribute("data-typed")); } catch (e) { return; }
  Array.prototype.forEach.call(box.querySelectorAll("details.trip, details.rec-edit"), function (d) { d.open = true; });
  var opener = box.querySelector("[data-eqe], [data-za-edit]");
  if (opener) { opener.click(); }
  var form = box.querySelector(".za-edit form.eq-edit, form.eq-edit, .rec-edit form");
  if (!form) { return; }
  Array.prototype.forEach.call(form.elements, function (el) {
    if (!el.name || !Object.prototype.hasOwnProperty.call(typed, el.name) || /^(hidden|submit|button|file)$/.test(el.type)) { return; }
    if (el.type === "checkbox" || el.type === "radio") { el.checked = el.value === typed[el.name]; } else { el.value = typed[el.name]; }
  });
  box.scrollIntoView({ block: "nearest" });
});

// A part that is fitted ("verbaut") takes the current odometer reading in its field - when the field is still empty (owner, 2026-12-22)
document.addEventListener("change", function (e) {
  var box = e.target;
  if (!box || box.name !== "installed" || !box.checked || !box.form) { return; }
  var km = box.form.elements.installed_km, odo = box.form.getAttribute("data-odo");
  if (km && odo && !km.value) { km.value = odo; }
});

// The trigger of a conversion (settings rows): the value of the rule goes to its channel NOW and the raw value shows it with the new time - in the background,
// the page is not read again (owner, 2026-12-22). The answer: ok, message, raw, out, state and when ("today, 03:39 Uhr").
document.addEventListener("click", function (e) {
  var btn = e.target && e.target.closest ? e.target.closest(".conv-trig[data-trigger]") : null;
  if (!btn || btn.disabled || !window.fetch) { return; }
  e.preventDefault();
  var box = btn.closest(".conv-raw-row");
  var data = new FormData(); data.append("field", btn.getAttribute("data-field") || ""); data.append("ajax", "1");
  btn.disabled = true;
  fetch(btn.getAttribute("data-trigger"), { method: "POST", body: data, credentials: "same-origin", headers: { "X-Requested-With": "fetch" } })
    .then(function (r) { return r.json(); })
    .then(function (a) {
      if (box) {
        if (a.state) { box.className = "conv-raw-row is-" + a.state; }
        var raw = box.querySelector(".raw-in-v"); if (raw && a.raw !== undefined) { raw.textContent = a.raw; }
        var made = box.querySelector(".raw-made"); if (made && a.out !== undefined) { made.textContent = a.out; }
        var cap = box.querySelector(".raw-cap");
        if (cap && a.when) {
          var sm = cap.querySelector("small:not(.raw-at)");
          if (!sm) { sm = document.createElement("small"); cap.insertBefore(sm, cap.querySelector(".raw-at")); }
          sm.textContent = "(" + a.when + ")";
        }
      }
      if (window.caSaved) { window.caSaved(!!a.ok, a.message, a.ok ? "ok" : "err"); }
    })
    .catch(function () { if (window.caSaved) { window.caSaved(false); } })
    .then(function () { btn.disabled = false; });
});

// Start and end of a trip: the end date follows the start until it is typed itself. data-trip-when holds the days of a trip that lasts longer than its times
// say (empty: the same day, or the next one when it ends "before" it starts).
document.addEventListener("input", function (e) {
  var form = e.target && e.target.form;
  if (!form || !form.hasAttribute("data-trip-when")) { return; }
  if (e.target.name === "end_date") { form.setAttribute("data-end-typed", "1"); if (form.elements.end_typed) { form.elements.end_typed.value = "1"; } return; }
  var field = form.elements, day = field.date.value;
  if (form.hasAttribute("data-end-typed") || !day) { return; }
  var span = form.getAttribute("data-trip-when"), from = field.start_time.value, to = field.end_time.value;
  var end = new Date(day + "T12:00:00Z");
  end.setUTCDate(end.getUTCDate() + (span ? Number(span) : (from && to && to < from ? 1 : 0)));
  var next = end.toISOString().slice(0, 10), today = (form.getAttribute("data-now") || "").slice(0, 10);
  field.end_date.value = !span && today && next > today && day <= today ? day : next;  // (over midnight into tomorrow cannot be: then the end is before the start)
});

// What cannot be right about a trip is said while it is typed, before anything is sent (nothing typed is lost): the impossible keeps "Save" grey, the
// unlikely is only a hint. The server checks the impossible again.
(function () {
  function moment(day, clock) { var t = day && clock ? Date.parse(day + "T" + clock + ":00Z") : NaN; return isNaN(t) ? null : t; }
  function count(el) { var s = el ? el.value.replace(/[\s.,']/g, "") : ""; return /^\d+$/.test(s) ? Number(s) : null; }
  function check(form) {
    var f = form.elements, note = form.querySelector("[data-trip-note]");
    if (!note || !f.date) { return; }
    var say = function (k) { return form.getAttribute("data-m-" + k); };
    var stamp = form.getAttribute("data-now") || "", today = stamp.slice(0, 10);
    if (form.tripSince === undefined) { form.tripSince = performance.now(); }  // (a page swapped in without loading: the clock of the document is older than this form)
    var now = Date.parse(stamp + ":00Z") + performance.now() - form.tripSince + 5 * 60000;  // (the time of the system when the page was made, plus how long it has been open)
    var day = f.date.value, last = f.end_date.value, start = moment(day, f.start_time.value), end = moment(last || day, f.end_time.value), bad = [], odd = [];
    if (!last && start !== null && end !== null && end < start) { end += 86400000; }
    if ((day && day > today) || (last && last > today) || (start !== null && start > now) || (end !== null && end > now)) { bad.push(say("future")); }
    if ((day && last && last < day) || (start !== null && end !== null && end < start)) { bad.push(say("order")); }
    if (day && last && (Date.parse(last) - Date.parse(day)) / 86400000 > 30) { bad.push(say("days")); }
    var from = count(f.start_km), to = count(f.end_km);
    if (from !== null && to !== null && to < from) { bad.push(say("km")); }
    if (!bad.length && start !== null && end !== null) {
      var hours = (end - start) / 3600000, speed = from !== null && to !== null ? (to - from) / Math.max(hours, 1 / 60) : 0;
      if (hours > 24) { odd.push(say("long")); }
      if (speed > Number(form.getAttribute("data-speed"))) { odd.push(say("speed").replace("{n}", Math.round(speed))); }
      var other = JSON.parse(form.getAttribute("data-others") || "[]").filter(function (o) {
        return Date.parse(o[0] + ":00Z") < end && Date.parse(o[1] + ":00Z") > start;
      })[0];
      if (other) { odd.push(say("overlap").replace("{when}", other[2])); }
    }
    note.textContent = "";
    bad.concat(odd).forEach(function (text, i) {
      var line = document.createElement("p");
      if (i < bad.length) { line.className = "bad"; }
      var sym = form.querySelector("template[data-trip-sym]");
      if (sym) { line.appendChild(sym.content.cloneNode(true)); }
      line.appendChild(document.createTextNode(text));
      note.appendChild(line);
    });
    note.hidden = !bad.length && !odd.length;
    var save = form.querySelector(".form-bar button.primary");
    if (save) { save.disabled = bad.length > 0; }
  }
  ["input", "change"].forEach(function (kind) {
    document.addEventListener(kind, function (e) { var form = e.target && e.target.form; if (form && form.hasAttribute("data-trip-check")) { check(form); } });
  });
  Array.prototype.forEach.call(document.querySelectorAll("form[data-trip-check]"), check);
})();

// A page one may only look at (rights.py): a button that opens a window, a fold or a panel with something to send has nothing to do there. A panel that
// also holds an export keeps its button (the export is reading; its import form is hidden by the stylesheet).
(function () {
  function mark() {
    if (!document.body.hasAttribute("data-view-only")) { return; }
    Array.prototype.forEach.call(document.querySelectorAll("main [data-open], main [data-add-toggle], main [data-toggle-panel]"), function (button) {
      var id = button.getAttribute("data-open") || button.getAttribute("data-add-toggle"), panel = button.getAttribute("data-toggle-panel");
      var target = id ? document.getElementById(id) : panel && document.querySelector(panel);
      if (target && target.querySelector('form[method="post" i]') && !(panel && target.querySelector('a[href*="export"], [formaction*="export"]'))) { button.setAttribute("data-opens-form", ""); }
    });
  }
  mark();  // (softnav.js runs this file again after a change of page)
})();
