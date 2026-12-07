// Loaded in the <head> without defer, so the class is set before the first paint (no layout jump on every page).
// Embedded in Home Assistant (iframe): the surrounding app already handles the notch, so drop our own safe-area margins.
// An installed web app (home screen): ``is-app`` (spacing below the status bar). Only the web app OF ONE CAR (``car-app`` on <html>, from the cookie of /app/<car>) also drops the
// "change car" sign and the car line; everywhere else - Home Assistant, a browser tab, the system web app - the car can be switched.
try { if (window.navigator.standalone === true || (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches)) { document.documentElement.classList.add("is-app"); } } catch (e) { /* no class */ }
try { if (window.self !== window.top) { document.documentElement.classList.add("embedded"); } } catch (e) { document.documentElement.classList.add("embedded"); }
// A browser that is too old for the pages (docs/install.md, "System requirements"): the pages need :has(), container queries and color-mix(). A browser that cannot
// answer CSS.supports("selector(...)") at all is older than every one of them. The class shows the notice at the top of the page (pc-core.css, .ob-note);
// "Understood" (oldbrowser.js) keeps it away for good in this browser. Plain old JavaScript only: it has to run exactly where the rest does not.
(function () {
  try {
    var css = window.CSS && window.CSS.supports ? window.CSS : null, seen = false;
    var old = !css || !css.supports("selector(:has(*))") || !css.supports("container-type", "inline-size") || !css.supports("color", "color-mix(in srgb, red, blue)");
    try { seen = window.localStorage.getItem("ca-old-browser") === "1"; } catch (e) { /* no storage: the notice comes with every page */ }
    if (old && !seen) { document.documentElement.classList.add("old-browser"); }
  } catch (e) { /* no notice */ }
})();
// No zoom until a person allows it (Settings -> User): the iPhone ignores the viewport tag, so the two-finger gesture itself is stopped while the page carries
// body[data-nozoom]. (The tag and app.css do the same for the other browsers.) It is put on the document BEFORE the next block on purpose: a listener added after it
// is taken away with every instant page change, and this one has to stay.
document.addEventListener("gesturestart", function (e) { if (document.body && document.body.hasAttribute("data-nozoom")) { e.preventDefault(); } }, { passive: false });
// Instant page changes (softnav.js) replace the page without a browser reload. For that every listener a page script puts on the document /
// window and every timer it starts is remembered here, so the next page can start from a clean state (no handler runs twice, no old timer goes on).
(function () {
  var add = EventTarget.prototype.addEventListener, setI = window.setInterval, setT = window.setTimeout;
  var listeners = [], timers = [];
  window.__ca = { keep: false, listeners: listeners, timers: timers, add: add };
  EventTarget.prototype.addEventListener = function (type, fn, opts) {
    if (!window.__ca.keep && (this === document || this === window || this === document.documentElement)) { listeners.push([this, type, fn, opts]); }
    return add.call(this, type, fn, opts);
  };
  window.setInterval = function () { var id = setI.apply(window, arguments); if (!window.__ca.keep) { timers.push(id); } return id; };
  window.setTimeout = function () { var id = setT.apply(window, arguments); if (!window.__ca.keep) { timers.push(id); } return id; };
  window.__ca.reset = function () {
    listeners.splice(0).forEach(function (l) { l[0].removeEventListener(l[1], l[2], l[3]); });
    timers.splice(0).forEach(function (id) { clearInterval(id); clearTimeout(id); });
  };
})();
