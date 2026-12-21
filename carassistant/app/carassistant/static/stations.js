// Stations: "around me" asks the browser for the phone's position (only when the button is pressed) and searches there. Where the page may not ask
// (inside a frame that does not allow it, a connection that is not secure) or the phone does not tell, the field for an address opens instead - and where
// the car has no position either, the bar of the two tabs has nothing left to offer: it goes away and the field stands alone.
(function () {
  var form = document.getElementById("stform"), me = document.getElementById("st-me");
  if (!form || !me) { return; }
  var msg = document.getElementById("st-msg"), addr = document.getElementById("st-addr"), addrIn = document.getElementById("st-addr-in");
  var lat = document.getElementById("st-lat"), lon = document.getElementById("st-lon"), car = document.getElementById("st-car");
  var bar = document.getElementById("st-bar"), nocar = document.getElementById("st-nocar");
  var locked = me.classList.contains("off");  // the search waits for a key: nothing to open, nothing to take away
  var card = form.closest(".stn-card"), wait = document.getElementById("st-wait");
  // the box where the results appear: a problem (warning), or the search that runs (the results of before are hidden while it turns)
  function say(text) { if (msg) { msg.querySelector("p").textContent = text; msg.hidden = !text; } }
  function busy(what) {
    if (!wait || !card) { return; }
    var p = wait.querySelector("p");
    p.textContent = p.getAttribute("data-" + (what || "search"));
    say("");
    wait.hidden = false;
    card.classList.add("searching");
  }
  function idle() { if (wait && card) { wait.hidden = true; card.classList.remove("searching"); } }
  // the SAME search again (the tab that is chosen, the same address): the browser would only jump to the anchor and the ring would turn for good - load it again
  function same(url) { return url.pathname + url.search === location.pathname + location.search; }
  function formUrl() {
    var url = new URL(form.getAttribute("action"), location.href);
    url.search = new URLSearchParams(new FormData(form)).toString();
    return url;
  }
  function openAddress() { if (addr && !locked) { addr.hidden = false; } }
  // no position of the car and none of the phone: the address is the only way
  function addressOnly() {
    openAddress();
    if (locked || !bar || !car || !car.classList.contains("off")) { return; }
    bar.hidden = true;
    var text = nocar && nocar.querySelector("span");
    if (text) { text.textContent = form.getAttribute("data-none"); }
  }
  // can this page ask for the position at all? (Home Assistant shows the app in a frame: the frame must allow it; and only a secure address may ask)
  function mayAsk() {
    if (!navigator.geolocation || window.isSecureContext === false) { return false; }
    var policy = document.permissionsPolicy || document.featurePolicy;
    try { if (policy && policy.allowsFeature && !policy.allowsFeature("geolocation")) { return false; } } catch (e) { /* unknown: ask and see */ }
    return true;
  }
  var can = mayAsk();
  if (!can) { addressOnly(); }
  me.addEventListener("click", function (e) {
    e.preventDefault();
    if (locked) { return; }
    say("");
    if (!can) { addressOnly(); say(form.getAttribute("data-nogeo")); return; }
    me.classList.add("off");
    busy("locate");
    navigator.geolocation.getCurrentPosition(function (p) {
      if (addrIn) { addrIn.value = ""; }  // the position of the phone is the place now, not an address typed before
      lat.value = p.coords.latitude.toFixed(5);
      lon.value = p.coords.longitude.toFixed(5);
      busy();
      if (same(formUrl())) { location.reload(); } else { form.submit(); }
    }, function () { me.classList.remove("off"); idle(); addressOnly(); say(form.getAttribute("data-denied")); }, { enableHighAccuracy: false, timeout: 12000, maximumAge: 60000 });
  });
  // an address that is sent (Enter or the button) is the place: a position of the phone from before is forgotten
  form.addEventListener("submit", function (e) {
    if (!addrIn || !addrIn.value.trim()) { return; }
    lat.value = ""; lon.value = ""; busy();
    if (same(formUrl())) { e.preventDefault(); location.reload(); }
  });
  // every other way into a search (the car, the sort, the power): the box says at once that something happens
  if (card) {
    card.addEventListener("click", function (e) {
      var a = e.target.closest && e.target.closest("a[href*='go=1']");
      if (a && !locked && !e.button && !e.metaKey && !e.ctrlKey && !e.shiftKey && !a.classList.contains("off")) {
        busy();
        if (same(new URL(a.href, location.href))) { e.preventDefault(); location.reload(); }
      }
    });
  }
  window.addEventListener("pageshow", function (e) { if (e.persisted) { idle(); me.classList.remove("off"); } });  // "back" shows the page as it was left
  // the car button must search around the car: forget a position that came from the phone
  if (car) { car.addEventListener("click", function () { lat.value = ""; lon.value = ""; if (addrIn) { addrIn.value = ""; } }); }
})();
