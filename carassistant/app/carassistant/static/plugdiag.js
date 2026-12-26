// The Diagnosis page lives: nothing reloads. A click is sent in the background, the page is read again and only what differs is changed in place; while the page is open it
// asks every moment whether anything happened; a plug that was lost or not found is looked for again by itself. Without this script every button works as a normal form.
(function () {
  "use strict";
  var root = document.getElementById("diag");
  if (!root || !window.fetch || !window.DOMParser || !window.FormData) { return; }
  var EVERY = 700, RETRY_S = 12, TRIES = 5, KEY = "ca.diag.want";
  var mark = root.getAttribute("data-v"), asking = false, busy = false, again = false, gone = false, left = 0, tries = 0;
  var store = { get: function () { try { return sessionStorage.getItem(KEY); } catch (e) { return null; } }, set: function (v) { try { if (v) { sessionStorage.setItem(KEY, v); } else { sessionStorage.removeItem(KEY); } } catch (e) { /* private mode */ } } };

  function same(a, b) {
    if (a.nodeType !== b.nodeType || a.nodeName !== b.nodeName) { return false; }
    if (a.nodeType !== 1) { return true; }
    return a.id === b.id && (a.classList[0] || "") === (b.classList[0] || "");
  }

  // Change the old tree into the new one, keeping every element that stays (so nothing flashes, an opened part stays open and the reading position holds).
  function morph(a, b) {
    if (a.nodeType === 3 || a.nodeType === 8) { if (a.nodeValue !== b.nodeValue) { a.nodeValue = b.nodeValue; } return; }
    // (a control unit that turns from clean to faulty, or back, takes the state of the new page: open with a fault, closed without)
    var keepOpen = a.nodeName === "DETAILS" && a.classList.contains("dg-clean") === b.classList.contains("dg-clean"), i;
    for (i = a.attributes.length - 1; i >= 0; i--) {
      var n = a.attributes[i].name;
      if (!b.hasAttribute(n) && !(keepOpen && n === "open")) { a.removeAttribute(n); }
    }
    for (i = 0; i < b.attributes.length; i++) {
      var x = b.attributes[i];
      if (keepOpen && x.name === "open") { continue; }
      if (a.getAttribute(x.name) !== x.value) { a.setAttribute(x.name, x.value); }
    }
    var at = a.firstChild;
    Array.prototype.slice.call(b.childNodes).forEach(function (child) {
      var found = at;
      while (found && !same(found, child)) { found = found.nextSibling; }
      if (!found) { a.insertBefore(document.importNode(child, true), at); return; }
      if (found !== at) { a.insertBefore(found, at); } else { at = at.nextSibling; }
      morph(found, child);
    });
    while (at) { var next = at.nextSibling; a.removeChild(at); at = next; }
  }

  // The page goes to where something happens: the tile while the plug is being looked for or read, the result when a job is done, the log for what only shows there.
  // Never against the person: not while they touch or scroll, and nothing moves that is in sight already.
  var touched = 0, toEnd = false;
  // On a phone the terminal is a fixed area, measured from what can be SEEN and from the bar at the bottom: the same on every screen; while typing, what the keyboard leaves.
  var view = window.visualViewport, html = document.documentElement, PHONE = "(max-width: 560px), (max-height: 500px)";
  function typing() { var a = document.activeElement; return !!(a && a.closest && a.closest(".dg-send")); }
  function fit() {
    var seen = view ? view.height : window.innerHeight, bar = document.querySelector(".tabbar"), term = root.querySelector(".dg-term");
    // (only the bar at the BOTTOM is under the terminal: a phone on its side shows the bar at the side - measured as one at the bottom it left no height, and the terminal could not be opened)
    var box = bar && getComputedStyle(bar).position === "fixed" && bar.getBoundingClientRect(), under = box && box.height ? window.innerHeight - box.top + 8 : 12;
    var top = term ? parseFloat(getComputedStyle(term).scrollMarginTop) || 12 : 12;
    html.style.setProperty("--vvh", Math.round(seen) + "px");
    html.style.setProperty("--dg-y", Math.round(view ? view.offsetTop : 0) + "px");
    html.style.setProperty("--dg-h", Math.round(window.innerHeight - top - under) + "px");
  }
  function settle() {
    var was = html.classList.contains("dg-typing"), now = typing() && window.matchMedia(PHONE).matches;
    html.classList.toggle("dg-typing", now);
    told();
    fit();
    var term = root.querySelector(".dg-term");
    if (term && inside && was && !now) { term.scrollIntoView({ block: "start" }); }
  }
  // While the person is IN the terminal (their last tap was in it) nothing moves by itself: not the page, and not the lines they scrolled up to read. A tap anywhere else ends that.
  var inside = false;
  function onPoint(event) { inside = !!(event.target.closest && event.target.closest(".dg-term")); }
  document.addEventListener("pointerdown", onPoint, true);
  // On a phone the terminal stands half as high; a tap into it opens it to its full size, a tap anywhere else closes it (a swipe is no tap; on "click", so nothing moves under the finger).
  // The button in its heading opens it and closes it again - also where a phone gives no click for a tap on plain text.
  function told() {
    var b = root.querySelector(".dg-full");
    if (b) { b.setAttribute("aria-pressed", html.classList.contains("dg-open") || html.classList.contains("dg-typing") ? "true" : "false"); }
  }
  function onOpen(event) {
    var t = event.target;
    if (!event.isTrusted || !t.closest || t.closest("dialog")) { return; }
    var term = t.closest(".dg-term"), button = t.closest(".dg-full"), was = html.classList.contains("dg-open");
    var open = button ? !(was || html.classList.contains("dg-typing")) : !!term;
    if (button && !open && typing()) { document.activeElement.blur(); }
    html.classList.toggle("dg-open", open);
    told();
    if (open && !was && !typing() && window.matchMedia(PHONE).matches) { term.scrollIntoView({ block: "start" }); }
  }
  document.addEventListener("click", onOpen, true);
  function onFocus() { setTimeout(settle, 250); }  // (after the keyboard has moved)
  function keep(event) { if (event.target.closest && event.target.closest(".dg-send button")) { event.preventDefault(); } }  // the enter key leaves the keyboard open
  document.addEventListener("focusin", onFocus);
  document.addEventListener("focusout", onFocus);
  document.addEventListener("mousedown", keep);
  window.addEventListener("resize", fit);
  if (view) { view.addEventListener("resize", settle); view.addEventListener("scroll", fit); }
  fit();
  ["touchstart", "touchmove", "wheel"].forEach(function (n) { window.addEventListener(n, function () { touched = Date.now(); }, { passive: true }); });
  function go(selector) {
    var el = root.querySelector(selector);
    if (!el || inside || typing() || Date.now() - touched < 2500 || document.querySelector("dialog[open]")) { return; }
    var box = el.getBoundingClientRect();
    if (box.top >= 0 && box.top < window.innerHeight * 0.35) { return; }
    el.scrollIntoView({ block: "start", behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }
  function follow(was) {
    var state = root.getAttribute("data-state"), job = root.getAttribute("data-busy");
    if (state === was.state && job === was.job) { return; }
    if (state === "connecting" || state === "failed" || job) { go(".sh-live"); }
    else if (state === "connected" && was.job) { go(root.querySelector(".sh-scan") ? ".sh-scan" : ".sh-live"); }
  }

  // a request that hangs (the phone changes its network) is given up, so that the next round can ask again
  function get(url, ms) {
    var stop = window.AbortController ? new AbortController() : null, timer = stop && window.setTimeout(function () { stop.abort(); }, ms);
    var done = function () { if (timer) { window.clearTimeout(timer); } };
    return fetch(url, { credentials: "same-origin", cache: "no-store", signal: stop ? stop.signal : undefined }).then(function (r) {
      if (!r.ok) { done(); return null; }
      return r.text().then(function (text) { done(); return text; });
    }, function (e) { done(); throw e; });
  }

  function draw() {
    if (gone || document.querySelector("dialog[open]")) { mark = null; return Promise.resolve(); }  // never under an open question: what it names must be what is sent
    return get(location.pathname + location.search, 15000).then(function (html) {
      if (html === null) { return; }  // (the mark stays: the next round reads again)
      if (gone || document.querySelector("dialog[open]")) { mark = null; return; }
      var doc = new DOMParser().parseFromString(html, "text/html"), fresh = doc.getElementById("diag");
      if (!fresh) { return; }
      var y = window.scrollY, was = { state: root.getAttribute("data-state"), job: root.getAttribute("data-busy") };
      mark = fresh.getAttribute("data-v");
      // the log follows its newest line (at the bottom: scrollTop 0 of a column-reverse list) - unless the person has scrolled up to read, and always after they sent one
      var log = root.querySelector(".dg-log"), held = !toEnd && log && log.scrollTop < -8, row = null, rowTop = 0;
      if (held) {
        var floor = log.getBoundingClientRect().bottom - 1;
        row = Array.prototype.filter.call(log.children, function (c) { return c.getBoundingClientRect().top < floor; })[0];
        if (row) { rowTop = row.getBoundingClientRect().top; }
      }
      var term = inside && root.querySelector(".dg-term"), termTop = term ? term.getBoundingClientRect().top : 0;
      morph(root, fresh);
      // nothing of the terminal stays stuck: gone with the connection it is not open any more, and a field taken away while it had the cursor says no "focusout" in every browser
      var page = document.documentElement;  // (``html`` is the text just read, here)
      if (!root.querySelector(".dg-term")) { page.classList.remove("dg-open"); inside = false; }
      if (!typing()) { page.classList.remove("dg-typing"); }
      told();
      fit();
      log = root.querySelector(".dg-log");
      if (log && !held) { log.scrollTop = 0; }
      var newest = toEnd && log && log.firstElementChild;
      if (newest && newest.classList.contains("dg-help")) { log.scrollTop += Math.min(0, newest.getBoundingClientRect().top - log.getBoundingClientRect().top); }
      if (log && row && row.isConnected) { log.scrollTop += row.getBoundingClientRect().top - rowTop; }
      toEnd = false;
      term = inside && root.querySelector(".dg-term");
      if (term) {  // what grew or shrank above the terminal does not move it (only then: any scroll call would stop a swipe that is still gliding)
        var moved = term.getBoundingClientRect().top - termTop;
        if (Math.abs(moved) > 1) { window.scrollBy({ top: moved, behavior: "instant" }); }
      }
      else if (Math.abs(window.scrollY - y) > 1) { window.scrollTo(0, y); }
      if (window.caFitTiles) { window.caFitTiles(); }
      seek();
      follow(was);
    });
  }

  function refresh() {
    if (busy) { again = true; return; }
    busy = true;
    draw().catch(function () { /* offline: the next round tries again */ }).then(function () { busy = false; if (again) { again = false; refresh(); } });
  }

  function say(ok, text, level) { if (text && window.caSaved) { window.caSaved(ok, text, level); } }

  function send(form, submitter) {
    var data = new FormData(form);
    if (submitter && submitter.name) { data.append(submitter.name, submitter.value); }
    data.append("inline", "1");
    var action = form.getAttribute("action"), cmd = form.getAttribute("data-cmd");
    if (cmd === "connect") { store.set(action); }
    if (cmd === "disconnect") { store.set(null); tries = 0; left = 0; }
    var buttons = form.querySelectorAll("button");
    Array.prototype.forEach.call(buttons, function (b) { b.disabled = true; });
    fetch(action, { method: "POST", body: data, credentials: "same-origin", redirect: "manual" }).then(function (r) {
      if (r.type === "opaqueredirect") {  // done: the page is read again below
        if (form.classList.contains("dg-send")) { form.reset(); toEnd = true; }
        return null;
      }
      var type = r.headers.get("content-type") || "";
      if (type.indexOf("json") >= 0) { return r.json().then(function (a) { say(a.ok, a.message, a.level); }); }
      if (!r.ok) { say(false, String(r.status), "error"); }
      return null;
    }).catch(function () { say(false, root.getAttribute("data-t-offline"), "error"); }).then(function () {
      Array.prototype.forEach.call(buttons, function (b) { b.disabled = false; });
      touched = 0;  // their own press: now the page may move
      refresh();
      if (cmd === "adapter_info" || cmd === "readiness") { window.setTimeout(function () { go(".dg-term"); }, 900); }
    });
  }

  // A plug that was not found or got lost is looked for again - only after the person pressed *Connect*, a few times, and *Stop* ends it at once.
  function seek() {
    var state = root.getAttribute("data-state"), reason = root.getAttribute("data-reason"), box = document.getElementById("diag-seek");
    var on = !!store.get() && !!root.querySelector('form[action="' + store.get() + '"] button:not([disabled])') && state === "failed" && (reason === "lost" || reason === "no_adapter") && tries < TRIES;
    if (state === "connected") { tries = 0; }
    if (!on) { left = 0; if (box) { box.hidden = true; } return; }
    if (!left) { left = RETRY_S; }
    if (box) {
      box.hidden = false;
      box.querySelector("[data-words]").textContent = root.getAttribute("data-t-seek").replace("{s}", left).replace("{n}", tries + 1).replace("{m}", TRIES);
    }
  }

  var second = window.setInterval(function () {
    if (gone || document.hidden) { return; }
    if (!left) { seek(); return; }  // (an attempt made while the network was gone: count down again)
    left -= 1;
    if (left > 0) { seek(); return; }
    var action = store.get(), form = action && root.querySelector('form[action="' + action + '"]');
    tries += 1;
    if (form) { send(form); }
  }, 1000);

  var poll = window.setInterval(function () {
    if (gone || document.hidden || busy || asking || document.querySelector("dialog[open]")) { return; }
    asking = true;
    get(root.getAttribute("data-mark"), 8000).then(function (text) {
      var d = text === null ? null : JSON.parse(text);
      if (d && typeof d.v === "string" && d.v !== mark) { refresh(); }  // (the mark is taken from the page that was read, not from here)
    }).catch(function () { /* offline: try again */ }).then(function () { asking = false; });
  }, EVERY);

  // What is typed in words does what the button does (with its question, where it has one); a command of the plug goes to the plug.
  var WORDS = [
    [/^(quick|schnell)$/, "quick"],
    [/^(scan|lesen|auslesen|neu auslesen|read)$/, "scan"],
    [/^(l(ö|oe)schen|alle l(ö|oe)schen|alles l(ö|oe)schen|clear|clear all|04|14 ?ff ?ff ?ff)$/, "clear_all"],
    [/^(trennen|ende|disconnect|exit)$/, "disconnect"],
    [/^(info|stecker|stecker info|adapter)$/, "adapter_info"],
    [/^(bereit|bereitschaft|pr(ü|ue)fbereitschaft|readiness|mkl)$/, "readiness"]
  ];
  function typed(form) {
    var input = form.querySelector("input[name=line]"), line = input.value.trim().toLowerCase().replace(/\s+/g, " ");
    var hit = WORDS.filter(function (w) { return w[0].test(line); })[0];
    if (!hit) { return typedUnit(form, input, line); }
    if (hit[1] === "clear_all") { input.blur(); }  // the question comes: the keyboard goes
    var button = root.querySelector('form[data-cmd="' + hit[1] + '"] button');
    if (!button || button.disabled) { say(false, root.getAttribute("data-t-nothing"), "warn"); return true; }
    form.reset();
    button.click();
    return true;
  }

  // "lesen 03" / "löschen 03": the buttons of that control unit's window further down (clearing asks first, like a tap on it). No such button: the app says so in the terminal.
  function typedUnit(form, input, line) {
    var m = line.match(/^(scan|lesen|auslesen|read|löschen|loeschen|clear) ([0-9a-z][0-9a-z._-]{0,15})$/);
    if (!m) { return false; }
    var clearing = /^(l|clear)/.test(m[1]) && m[1] !== "lesen";
    var unit = Array.prototype.filter.call(root.querySelectorAll("details.dg-unit"), function (d) { return d.id.slice(5).toLowerCase() === m[2]; })[0];
    var button = unit && unit.querySelector(clearing ? ".dg-act form[data-cmd-dialog] button" : ".dg-act form:not([data-cmd-dialog]) button");
    if (!button) { return false; }
    if (button.disabled) { say(false, root.getAttribute("data-t-nothing"), "warn"); return true; }
    form.reset();
    if (clearing) { input.blur(); }
    button.click();
    return true;
  }

  // app.js asks first where a question belongs (data-cmd-dialog, data-confirm) and stops the event: then nothing is sent here until the person has said yes
  function onSubmit(event) {
    var form = event.target;
    if (event.defaultPrevented || !root.contains(form) || (form.getAttribute("method") || "").toLowerCase() !== "post") { return; }
    event.preventDefault();
    if (form.classList.contains("dg-send") && typed(form)) { return; }
    send(form, event.submitter);
  }

  function onClick(event) {
    var t = event.target;
    if (t.closest && t.closest("#diag-seek button")) { store.set(null); tries = 0; left = 0; seek(); return; }
    var link = t.closest && t.closest("#diag a[href]");
    if (!link || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey) { return; }
    var url = new URL(link.href, location.href);
    var here = url.pathname === location.pathname || url.searchParams.get("tab") === "diagnosis";
    if (!here || (!url.searchParams.get("scan") && !location.search) || link.closest(".tabs, .section-tabs")) { return; }  // only a scan of the history: shown here
    event.preventDefault();
    event.stopPropagation();
    var scan = url.searchParams.get("scan");
    history.replaceState(history.state, "", location.pathname + (scan ? "?scan=" + encodeURIComponent(scan) : ""));
    refresh();
    window.scrollTo(0, 0);
  }

  document.addEventListener("submit", onSubmit);
  document.addEventListener("click", onClick, true);
  document.addEventListener("ca:leave", function () {
    gone = true;
    document.removeEventListener("focusin", onFocus);
    document.removeEventListener("focusout", onFocus);
    document.removeEventListener("mousedown", keep);
    document.removeEventListener("pointerdown", onPoint, true);
    document.removeEventListener("click", onOpen, true);
    html.classList.remove("dg-open");
    window.removeEventListener("resize", fit);
    if (view) { view.removeEventListener("resize", settle); view.removeEventListener("scroll", fit); }
    document.documentElement.classList.remove("dg-typing");
    ["--vvh", "--dg-y", "--dg-h"].forEach(function (n) { html.style.removeProperty(n); });
    window.clearInterval(poll); window.clearInterval(second);
    document.removeEventListener("submit", onSubmit);
    document.removeEventListener("click", onClick, true);
  }, { once: true });
  seek();
})();
