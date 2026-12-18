// A web app on the home screen that was in the background comes back with the page it showed when it left - possibly hours old. When the person returns
// after a while, the page is read again (the scroll position is kept). Nothing is lost: not while something is typed, not while a list is being put in order,
// not while a video or a form with unsaved input is there.
(function () {
  var AWAY = 60;      // seconds in the background after which the page is read again
  var KEY = "ca.resume";
  var left = null, dirtyAt = null;  // dirtyAt: the page (path) where something was typed and not sent yet

  document.addEventListener("input", function (e) {
    var t = e.target;
    if (t && t.form && !t.hasAttribute("data-no-dirty") && !/^(search|hidden)$/.test(t.type || "")) { dirtyAt = location.pathname; }
  }, true);

  function busy() {
    var a = document.activeElement;
    if (dirtyAt === location.pathname || (a && /^(input|textarea|select)$/i.test(a.tagName))) { return true; }
    if (document.querySelector("#wgrid.editing, #wgrid .dragging, dialog[open]")) { return true; }
    return Array.prototype.some.call(document.querySelectorAll("video, audio"), function (m) { return !m.paused && !m.ended; });
  }

  function leave() { if (left === null) { left = Date.now(); } }

  function back() {
    if (left === null) { return; }
    var away = (Date.now() - left) / 1000;
    left = null;
    if (away < AWAY || busy() || !navigator.onLine) { return; }
    try { sessionStorage.setItem(KEY, JSON.stringify({ p: location.pathname + location.search, y: window.scrollY, t: Date.now() })); } catch (e) { /* no storage: the page just starts at the top */ }
    location.reload();
  }

  // after the reload: the reader is where he was (only for the same page and only right after)
  try {
    var saved = JSON.parse(sessionStorage.getItem(KEY) || "null");
    sessionStorage.removeItem(KEY);
    if (saved && saved.p === location.pathname + location.search && Date.now() - saved.t < 15000 && saved.y > 0) {
      var put = function () { window.scrollTo({ top: saved.y, left: 0, behavior: "instant" }); };
      put();
      window.addEventListener("load", function () { put(); setTimeout(put, 300); });
    }
  } catch (e) { /* nothing saved */ }

  document.addEventListener("visibilitychange", function () { if (document.hidden) { leave(); } else { back(); } });
  window.addEventListener("pagehide", leave);
  window.addEventListener("pageshow", function (e) { if (e.persisted) { back(); } });
})();
