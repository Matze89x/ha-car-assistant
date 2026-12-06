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
  function say(text) { if (msg) { msg.textContent = text; msg.hidden = !text; } }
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
    navigator.geolocation.getCurrentPosition(function (p) {
      if (addrIn) { addrIn.value = ""; }  // the position of the phone is the place now, not an address typed before
      lat.value = p.coords.latitude.toFixed(5);
      lon.value = p.coords.longitude.toFixed(5);
      form.submit();
    }, function () { me.classList.remove("off"); addressOnly(); say(form.getAttribute("data-denied")); }, { enableHighAccuracy: false, timeout: 12000, maximumAge: 60000 });
  });
  // an address that is sent (Enter or the button) is the place: a position of the phone from before is forgotten
  form.addEventListener("submit", function () { if (addrIn && addrIn.value.trim()) { lat.value = ""; lon.value = ""; } });
  // the car button must search around the car: forget a position that came from the phone
  if (car) { car.addEventListener("click", function () { lat.value = ""; lon.value = ""; if (addrIn) { addrIn.value = ""; } }); }
})();
