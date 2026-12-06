(function () {
  /* The notice for a browser that is too old (embed.js decides whether it shows): "Understood" hides it for good in this browser - the browser does not get newer by itself. */
  var btn = document.querySelector("[data-old-browser-ok]");
  if (!btn) { return; }
  btn.addEventListener("click", function () {
    try { window.localStorage.setItem("ca-old-browser", "1"); } catch (e) { /* hidden until this page is left */ }
    document.documentElement.classList.remove("old-browser");
  });
})();
