// A web app on the home screen that was in the background comes back with the page it showed when it left - possibly hours old. When the person returns
// after a while, the page is read again in the background and put in place without a reload
// (the scroll position is kept; a full reload only where that cannot be done). Nothing is lost: not while something is typed, not while a list is being put in order,
// not while a video or a form with unsaved input is there.
(function () {
  var AWAY = 60;      // seconds in the background after which the page is read again
  var KEY = "ca.resume";
  var left = null, dirtyAt = null;  // dirtyAt: the page (path) where something was typed and not sent yet

  document.addEventListener("input", function (e) {
    var t = e.target;
    if (t && t.form && !t.hasAttribute("data-no-dirty") && !/^(search|hidden)$/.test(t.type || "")) { dirtyAt = location.pathname; }
  }, true);

  document.addEventListener("sortchange", function (e) {  // rows of a form moved and not saved yet: a page read again would put them back
    if (e.target && e.target.closest && e.target.closest("form")) { dirtyAt = location.pathname; }
  }, true);

  function busy() {
    var a = document.activeElement;
    if (dirtyAt === location.pathname || (a && /^(input|textarea|select)$/i.test(a.tagName))) { return true; }
    if (document.querySelector("#wgrid.editing, #wgrid .dragging, dialog[open]")) { return true; }
    if (document.querySelector("main[data-posted], [data-update-all][disabled]")) { return true; }  // the answer to a form (what was typed would be lost), or an update that runs
    return Array.prototype.some.call(document.querySelectorAll("video, audio"), function (m) { return !m.paused && !m.ended; });
  }

  function leave() { if (left === null) { left = Date.now(); } }

  function reload() {
    try { sessionStorage.setItem(KEY, JSON.stringify({ p: location.pathname + location.search, y: window.scrollY, t: Date.now() })); } catch (e) { /* no storage: the page just starts at the top */ }
    location.reload();
  }

  function back() {
    if (left === null) { return; }
    var away = (Date.now() - left) / 1000;
    left = null;
    if (away < AWAY || busy() || !navigator.onLine) { return; }
    var soft = window.__ca && window.__ca.refresh;
    if (!soft) { reload(); return; }
    soft(function () { return !busy(); }).then(function (done) { if (!done) { reload(); } }).catch(function () { /* no connection: the page stays as it is */ });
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
