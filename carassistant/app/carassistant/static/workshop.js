/* The plugin workshop (workshop.py): the text of a plugin.json is sent to the app a moment after the last key, and the settings page it makes is put in on the right.
   Nothing is saved. The examples come with the page (#ws-examples); the tabs of the preview are switched here (the real page does it in app.js). */
(function () {
  "use strict";
  var root = document.querySelector("[data-ws]");
  if (!root) { return; }
  var text = root.querySelector("[data-ws-text]");
  var out = root.querySelector("[data-ws-out]");
  var examples = {};
  try { examples = JSON.parse(document.getElementById("ws-examples").textContent); } catch (e) { examples = {}; }
  var timer = 0, seq = 0;

  function show(html) {
    out.innerHTML = html; // the answer of our own server: a piece of a page whose texts were escaped by the template
    var nav = out.querySelector("[data-ws-tabs]");
    if (!nav) { return; }
    nav.addEventListener("click", function (ev) {
      var a = ev.target.closest("a[data-tab]");
      if (!a) { return; }
      ev.preventDefault();
      Array.prototype.forEach.call(nav.querySelectorAll("a"), function (x) { x.classList.toggle("on", x === a); });
      Array.prototype.forEach.call(out.querySelectorAll("[data-ws-panel]"), function (p) { p.hidden = p.getAttribute("data-ws-panel") !== a.getAttribute("data-tab"); });
    });
  }

  function refresh() {
    var mine = ++seq;
    fetch(root.getAttribute("data-url"), { method: "POST", body: text.value, credentials: "same-origin", headers: { "Content-Type": "text/plain; charset=utf-8" } })
      .then(function (r) { return r.text(); })
      .then(function (html) { if (mine === seq) { show(html); } })
      .catch(function () { /* the page stays as it was; the next key tries again */ });
  }

  text.addEventListener("input", function () { window.clearTimeout(timer); timer = window.setTimeout(refresh, 600); });
  text.addEventListener("keydown", function (ev) { // Tab writes two spaces instead of leaving the field
    if (ev.key !== "Tab" || ev.shiftKey || ev.ctrlKey || ev.metaKey) { return; }
    ev.preventDefault();
    var s = text.selectionStart;
    text.value = text.value.slice(0, s) + "  " + text.value.slice(text.selectionEnd);
    text.selectionStart = text.selectionEnd = s + 2;
    text.dispatchEvent(new Event("input"));
  });
  root.addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-ws-example]");
    if (!b || !examples[b.getAttribute("data-ws-example")]) { return; }
    text.value = examples[b.getAttribute("data-ws-example")];
    refresh();
  });
})();
