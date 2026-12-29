// A car that gets live values (a plugin, Home Assistant, the demo car): the page asks every few seconds whether they changed and
// updates just the parts that differ (no reload, so nothing flashes and the navigation stays put). Home and Security; on the Charging page the card of the wallbox.
(function () {
  var url = document.body && document.body.getAttribute("data-live-poll");
  var path = location.pathname.replace(/\/+$/, "").replace(/^.*?(\/v\/)/, "/v/");
  if (!url || !window.fetch || !window.DOMParser || !/^\/v\/[^/]+(\/security|\/fuel)?$/.test(path)) { return; }
  if (/[?&]msg=/.test(location.search) && history.replaceState) { history.replaceState(null, "", location.pathname); }
  // The marker of the moment the page was drawn (data-live-v): the very first look at the server is compared with it, so that whatever came in since - also within
  // the first seconds - is shown. A page without it (an old one) takes the first answer for the start.
  var last = document.body.getAttribute("data-live-v") || null, busy = false;

  // An open odometer box that holds something - a typed or read number, the words of a photo with their buttons, the bar of a reading - is not drawn anew under it.
  // An open box with nothing in it does not stop the page from following the car.
  function entering() {
    return Array.prototype.some.call(document.querySelectorAll(".odo-flip.open .odo-entry, .odo-edit .odo-entry:not([hidden])"), function (form) {
      var field = form.querySelector("input[name=odometer]");
      return !!((field && field.value) || form.querySelector("[data-scan-note]:not([hidden]), [data-scan-prog]:not([hidden])"));
    });
  }

  function idle() {
    var a = document.activeElement;
    return !document.hidden && !document.querySelector("dialog[open]") && !(a && /^(input|textarea|select)$/i.test(a.tagName)) && !document.querySelector("#wgrid.editing, #wgrid .dragging") && !entering();
  }

  // Walk both trees together and replace only the smallest parts that differ (the widget grid keeps its element and its handlers).
  function sync(a, b) {
    if (a.outerHTML === b.outerHTML || (a.hasAttribute && a.hasAttribute("data-keep"))) { return; }  // data-keep: the car video runs by itself
    if (a.classList && b.classList && a.classList.contains("wchip") && b.classList.contains("wchip")) {  // a field of the warning bar: as a whole (its colour, words, link and blinking belong together)
      if (a.outerHTML !== b.outerHTML) { a.replaceWith(b); }
      return;
    }
    if (a.classList && b.classList && a.classList.contains("car-top") && b.classList.contains("car-top")) {  // the car as a whole: its alarm, glow and flash belong together (armed -> gone off stayed green)
      if (a.outerHTML.replace(" still", "") !== b.outerHTML.replace(" still", "")) { a.replaceWith(b); }
      return;
    }
    if (a.classList && b.classList && a.classList.contains("odo-drum") && b.classList.contains("odo-drum")) {  // the odometer: the digits just count on, no roll-in
      var ca = a.querySelectorAll("i"), cb = b.querySelectorAll("i");
      if (ca.length === cb.length && a.getAttribute("data-odo") === b.getAttribute("data-odo")) { return; }  // the same figure: leave the rolled strips alone
      if (ca.length === cb.length) {
        ["data-odo", "aria-label"].forEach(function (n) { a.setAttribute(n, b.getAttribute(n)); });
        for (var k = 0; k < ca.length; k++) { ca[k].textContent = cb[k].textContent; }
        return;
      }
      b.classList.add("still");  // another number of digits: replace it, but without the effect
      a.replaceWith(b);
      return;
    }
    if (a.id === "wgrid") {
      // The map stays the SAME element (its zoom, its loaded tiles): it moves into the new tile and follows the car.
      var map = a.querySelector("#posmap"), next = b.querySelector("#posmap");
      Array.prototype.forEach.call(b.querySelectorAll(".odo-drum"), function (d) { d.classList.add("still"); });  // a rebuilt grid must not play the roll-in again
      var at = next && next.getAttribute("data-lat") + "," + next.getAttribute("data-lon");
      a.innerHTML = b.innerHTML;
      var drawn = a.querySelector("#posmap");
      if (drawn && map && map.caMove) {
        drawn.replaceWith(map);
        var p = at.split(",");
        map.caMove(parseFloat(p[0]), parseFloat(p[1]));
      } else if (drawn && window.caMap) { window.caMap(drawn); }
      tick();
      return;
    }
    if (a.tagName === b.tagName && a.children.length === b.children.length && a.children.length > 0) {
      if (a.classList && a.classList.contains("wd") && a.className !== b.className) { a.className = b.className; }  // a tile's state colour (charging -> fault)
      state(a, b);  // the colour of a tile or a card that stays: the status tile of the Security page was green with "Front left door open" - only its words and its picture moved
      // The parts are taken BEFORE anything is replaced: a part that is put into the page leaves the tree it came from, and with a live list the next one
      // would be the wrong one (a card with the pill of one state and the note of another).
      var pa = parts(a), pb = parts(b);
      if (pa.length !== pb.length || pa.some(function (p, n) { return p.nodeType !== pb[n].nodeType; })) { a.replaceWith(b); return; }  // other words between the elements
      for (var i = 0; i < pa.length; i++) {
        if (pa[i].nodeType === 3) { if (pa[i].nodeValue !== pb[i].nodeValue) { pa[i].nodeValue = pb[i].nodeValue; } } else { sync(pa[i], pb[i]); }
      }
      return;
    }
    a.replaceWith(b);
  }

  // The STATE of an element that stays (st-ok -> st-warn: the colour of a status tile or of a chip, a message that became a stored one) is carried over; every other class
  // stays as it is (a class a script put there, an open fold-out).
  var STATE = /^(st-[a-z]+|muted-row|has-body)$/;
  function state(a, b) {
    if (!a.classList || !b.classList || a.className === b.className) { return; }
    var want = Array.prototype.filter.call(b.classList, function (c) { return STATE.test(c); });
    Array.prototype.filter.call(a.classList, function (c) { return STATE.test(c) && want.indexOf(c) < 0; }).forEach(function (c) { a.classList.remove(c); });
    want.forEach(function (c) { if (!a.classList.contains(c)) { a.classList.add(c); } });
  }

  // The elements of a node and the words that stand between them (an icon and its label), without the blanks of the markup.
  function parts(n) {
    return Array.prototype.filter.call(n.childNodes, function (c) { return c.nodeType === 1 || (c.nodeType === 3 && /\S/.test(c.nodeValue)); });
  }

  // The attributes of an element that stays (the state of the card, the class of the ring, the length of the arc, the width of a bar) are changed in place, so that
  // what has a transition in the style sheet moves instead of jumping; an opened <details> stays open.
  function attrs(a, b) {
    if (a.nodeType !== 1 || b.nodeType !== 1 || a.tagName !== b.tagName) { return; }
    Array.prototype.forEach.call(b.attributes, function (x) { if (a.getAttribute(x.name) !== x.value) { a.setAttribute(x.name, x.value); } });
    Array.prototype.slice.call(a.attributes).forEach(function (x) { if (x.name !== "open" && !b.hasAttribute(x.name)) { a.removeAttribute(x.name); } });
    if (a.children.length === b.children.length) { for (var i = 0; i < a.children.length; i++) { attrs(a.children[i], b.children[i]); } }
  }

  // Whatever is put into the page, the page stays where the reader is: a part that is drawn again (a picture that is not loaded yet, a map, a list that is shorter for a
  // moment) must not make the page shorter, or the browser pushes the reading position up. The height of the page is held while the parts are replaced and a little
  // after (pictures and fonts settle), then let go; the position is put back if it moved anyway.
  var hold = 0;
  function keepPlace(work) {
    var root = document.documentElement, y = window.scrollY, h = root.scrollHeight;
    root.style.minHeight = h + "px";
    clearTimeout(hold);
    try { work(); } finally {
      if (Math.abs(window.scrollY - y) > 1 && window.scrollTo) { window.scrollTo({ top: y, left: 0, behavior: "instant" }); }
      hold = setTimeout(function () { root.style.minHeight = ""; }, 1500);
    }
  }

  function apply(html) { keepPlace(function () { draw(html); if (window.caFitTiles) { window.caFitTiles(); } }); }

  function draw(html) {
    var doc = new DOMParser().parseFromString(html, "text/html");
    if (/\/fuel$/.test(path)) {  // the Charging page holds forms: only the card of the wallbox is read again, never what somebody is typing
      var card = document.getElementById("wb"), fresh = doc.getElementById("wb");
      if (card && fresh) {
        try {
          attrs(card, fresh);
          sync(card, fresh);
        } catch (e) {  // whatever went wrong: the card as the server says it, whole
          if (window.console) { console.error("livepoll: " + e); }
          card.replaceWith(new DOMParser().parseFromString(html, "text/html").getElementById("wb"));
        }
      }
      return;
    }
    var co = document.querySelector(".content"), cn = doc.querySelector(".content");
    if (!co || !cn) { return; }
    Array.prototype.forEach.call(cn.querySelectorAll(".car-top"), function (c) { c.classList.add("still"); });  // the car faded in when the page opened: not again at every change
    Array.prototype.forEach.call(co.querySelectorAll(".flash"), function (f) { f.parentNode.removeChild(f); });
    // the field of the warning bar that is open stays open, wherever it stands after the change (a field that turns red moves to the right)
    var chip = co.querySelector("[data-wbar] .wchip.open"), open = chip && chip.getAttribute("data-chip");
    if (chip) { chip.classList.remove("open"); }
    sync(co, cn);
    var again = open && co.querySelector('[data-wbar] .wchip[data-chip="' + open + '"]');
    if (again) { again.classList.add("open"); }
    // the alert dots on the tabs
    Array.prototype.forEach.call(document.querySelectorAll(".tab[href]"), function (t) {
      var m = doc.querySelector('.tab[href="' + t.getAttribute("href") + '"]');
      if (!m) { return; }
      if (m.getAttribute("data-alert")) { t.setAttribute("data-alert", m.getAttribute("data-alert")); } else { t.removeAttribute("data-alert"); }
    });
  }

  // after a command for ONE control unit the address ends in #unit-<id>: the unit is not there while the page waits for the answer - when the result appears,
  // the page goes to that unit (once; the browser itself only looks for it when the page is loaded)
  var toldUnit = false;
  function toUnit() {
    var m = /^#unit-[A-Za-z0-9]+$/.test(location.hash) ? document.getElementById(location.hash.slice(1)) : null;
    if (!m || toldUnit) { return; }
    toldUnit = true;
    m.scrollIntoView({ block: "start" });
  }
  toUnit();

  // the seconds behind "Live" count on in the browser; a car that stays silent stops being live
  function tick() {
    Array.prototype.forEach.call(document.querySelectorAll(".wd-live b[data-age]"), function (b) {
      if (!b.caFrom) { b.caFrom = Date.now() - 1000 * parseInt(b.getAttribute("data-age"), 10); }
      var s = Math.max(0, Math.round((Date.now() - b.caFrom) / 1000));
      var words = "(" + (s < 120 ? s + " s" : Math.floor(s / 60) + " min") + ")";
      if (b.textContent !== words) { b.textContent = words; }
      b.parentNode.classList.toggle("stale", s > 180);
    });
  }
  setInterval(tick, 1000);

  var gone = false;  // the page was left: an answer still on its way must not paint the old page over the new one
  document.addEventListener("ca:leave", function () { gone = true; });

  setInterval(function () {
    if (busy || !idle()) { return; }
    busy = true;
    fetch(url, { credentials: "same-origin", cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
      var before = last, changed = last !== null && d.v !== last;
      last = d.v;
      if (!changed) { return null; }
      return fetch(location.pathname + location.search, { credentials: "same-origin", cache: "no-store" }).then(function (r) { return r.text(); }).then(function (html) {
        if (gone) { return; }
        if (!idle()) { last = before; return; }  // a window opened or a field was entered while the page was on its way: it is read again later
        apply(html); toUnit();
      });
    }).catch(function () { /* offline: try again next time */ }).then(function () { busy = false; });
  }, parseInt(document.body.getAttribute("data-live-every"), 10) || 4000);
})();
