(function () {
  /* ONE place for every notice: the slot under the page header. Page introductions (the hint under the header), "saved" messages, warnings and errors
     all land there in the same tile, with an icon and the tint of their kind. */
  var main = document.querySelector("main"), slot = main && main.querySelector(".notice-slot"), icons = document.getElementById("notice-icons");
  if (!main) { return; }
  var tpl = icons;
  function icon(kind) { var s = icons && icons.content.querySelector('[data-k="' + kind + '"]'); return s ? s.firstElementChild.cloneNode(true) : null; }
  function tile(kind, nodes, cls) {
    var box = document.createElement("div"), body = document.createElement("span");
    box.className = "notice " + kind + (cls ? " " + cls : "");
    box.setAttribute("role", kind === "err" || kind === "warn" ? "alert" : "status");
    var ic = icon(kind); if (ic) { box.appendChild(ic); }
    nodes.forEach(function (n) { body.appendChild(n); });
    box.appendChild(body);
    return box;
  }
  /* ONE feedback for every save that happens without a page load (a switch, a choice, a Save in a window): a toast at the top that leaves by itself.
     window.caSaved(true) says "Saved", window.caSaved(false) says that it failed (the caller puts the control back). */
  var saveHost = null, saveTimer = 0, saveGone = 0;
  window.caSaved = function (ok, text, level) {  /* level (optional): ok, info, warn or err - the tint of the tile; a text of the plugin says what happened */
    var msg = text || (tpl && tpl.getAttribute(ok ? "data-saved" : "data-failed")) || "";
    if (!msg) { return; }
    if (!saveHost) { saveHost = document.createElement("div"); saveHost.className = "toast-host"; document.body.appendChild(saveHost); }
    saveHost.querySelectorAll(".notice").forEach(function (old) { old.remove(); });  /* one at a time: the newest replaces the old - nothing is laid over another */
    clearTimeout(saveTimer); clearTimeout(saveGone);  /* the clock of the old one must not take the new one away early, nor leave one standing */
    var kind = level || (ok ? "ok" : "err"), box = tile(kind, [document.createTextNode(msg)], "toast");
    saveHost.appendChild(box);
    function leave() { box.classList.add("fading"); saveGone = setTimeout(function () { box.remove(); }, 400); }
    box.addEventListener("click", leave);
    saveTimer = setTimeout(leave, kind === "ok" ? 1000 : kind === "info" ? 4000 : 7000);  /* "Saved" stays ONE second, a message of a plugin or a failure long enough to read */
  };
  try { if (sessionStorage.getItem("ca.saved")) { sessionStorage.removeItem("ca.saved"); window.caSaved(true); } } catch (e) { /* no memory: no notice */ }
  if (!slot) {  /* a page without a header (Home): the messages float in as a toast and leave again - they take no room and stick to nothing */
    var host = null;
    main.querySelectorAll(".flash").forEach(function (el) {
      if (el.hidden || el.id || el.closest("dialog")) { return; }
      var kind = el.classList.contains("err") ? "err" : el.classList.contains("warn") ? "warn" : "ok";
      var box = tile(kind, Array.prototype.slice.call(el.childNodes), "toast");
      if (!host) { host = document.createElement("div"); host.className = "toast-host"; document.body.appendChild(host); }
      host.appendChild(box); el.remove();
      function leave() { box.classList.add("fading"); setTimeout(function () { box.remove(); }, 600); }
      box.addEventListener("click", leave);  /* a tap sends it away */
      setTimeout(leave, kind === "ok" ? 4000 : 9000);
    });
    return;
  }
  /* messages: ?m=saved and every old .flash in the page */
  main.querySelectorAll(".flash").forEach(function (el) {
    if (el.hidden || el.id || el.closest(".notice-slot") || el.closest("dialog")) { return; }
    var kind = el.classList.contains("err") ? "err" : el.classList.contains("warn") ? "warn" : "ok";
    var box = tile(kind, Array.prototype.slice.call(el.childNodes), "");
    slot.appendChild(box); el.remove();
    if (kind === "ok") { setTimeout(function () { box.classList.add("fading"); setTimeout(function () { box.remove()  /* gone for good: an empty slot takes no room (.notice-slot:empty) */; }, 600); }, 4000); }
  });
  /* the introduction of the page: the hint right under the header (and the tabs) becomes the info tile */
  var next = slot.nextElementSibling;
  if (next) {
    var hint = null;
    if (next.matches("p.hint, span.hint")) { hint = next; }
    else if (next.matches(".set-scope")) { hint = next; }
    else if (next.matches(".pk-bar") && next.children.length === 1 && next.firstElementChild.classList.contains("hint")) { hint = next; }
    if (hint) {
      var nodes = Array.prototype.slice.call(hint.childNodes).filter(function (n) { return !(n.nodeType === 1 && n.tagName === "svg"); });
      var info = tile("info", nodes, ""), help = info.querySelector(".help-link");
      if (help) { info.appendChild(help); }  /* the (?) of the introduction: a column of its own at the right end of the tile, in the middle of its height (docs/design.md, "Help link") */
      slot.appendChild(info); hint.remove();
    }
  }
  /* "saved" fades away after a moment (the server placed it already) */
  slot.querySelectorAll(".notice.ok").forEach(function (box) {
    setTimeout(function () { box.classList.add("fading"); setTimeout(function () { box.remove()  /* gone for good: an empty slot takes no room (.notice-slot:empty) */; }, 600); }, 4000);
  });
})();
