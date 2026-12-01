/* The About page keeps a small secret: five quick taps on the logo find a hidden design (themes.HIDDEN). The server unlocks it - it joins the choice of
   designs under Settings -> System -> Design - and says so in a line that appears in the notice slot. Nothing else on the page changes. */
(function () {
  var logo = document.querySelector("[data-egg]");
  if (!logo || !window.fetch) { return; }
  var taps = 0, last = 0;
  logo.addEventListener("click", function () {
    var now = Date.now();
    taps = now - last < 1500 ? taps + 1 : 1;
    last = now;
    if (taps < 5) { return; }
    taps = 0;
    var data = new FormData();
    data.append("key", logo.getAttribute("data-egg-key"));
    fetch(logo.getAttribute("data-egg"), { method: "POST", body: data, credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (found) {
        var slot = document.querySelector(".notice-slot");
        if (!found || !found.ok || !slot) { return; }
        var note = document.createElement("div");
        note.className = "notice ok";
        note.setAttribute("role", "status");
        note.textContent = found.text;
        slot.appendChild(note);
      });
  });
})();
