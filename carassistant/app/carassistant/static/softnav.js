// Instant page changes: a click on a link of the app loads the next page in the background and swaps it in, without a browser reload. Nothing
// flashes, the styles and scripts stay loaded, and with the browser's page transition the change is a short fade. Everything else (forms,
// downloads, the login) stays an ordinary page load; anything unexpected falls back to one.
(function () {
  var ca = window.__ca;
  if (!ca || !window.fetch || !window.DOMParser || !document.querySelector(".shell:not(.setup)")) { return; }
  ca.keep = true;  // this file's own listeners are never removed
  var NO = /^\/(login|logout|setup|auth|passkey|static|icon|api|backup|export)(\/|$)|\/(export|backup|download|files(?=\/)|photo|video|media|ics|csv|json)(\/|$|\.)|\.[a-z0-9]{2,5}$/i;
  var token = 0, pending = null, scrolls = {}, shown = location.href.split("#")[0];

  function sameApp(a) {
    if (a.origin !== location.origin || a.target && a.target !== "_self" || a.hasAttribute("download") || a.hasAttribute("data-hard")) { return false; }
    if (a.pathname === location.pathname && a.search === location.search) { return false; }  // a jump inside the page
    // the system and every car differ in design, icon, manifest and title: syncHead / swap below take them over, so a change between them is as instant as any
    // other (a real page load flashed, made the bar glide twice and faded the page in a second time - most visible in the installed web app)
    return !NO.test(a.pathname.replace(/^\/api\/hassio_ingress\/[^/]+/, ""));  // behind Home Assistant the address starts with its ingress path
  }

  function fetchPage(url) {
    return fetch(url, { credentials: "same-origin", headers: { "X-Soft-Nav": "1" } }).then(function (r) {
      var type = r.headers.get("content-type") || "";
      if (!r.ok || type.indexOf("text/html") < 0 || /\/(login|logout|setup)(\/|$|\?)/.test(r.url)) { return null; }
      return r.text().then(function (html) { return { url: r.url, html: html }; });
    });
  }

  function loadStyles(doc) {
    var have = {};
    Array.prototype.forEach.call(document.head.querySelectorAll('link[rel="stylesheet"]'), function (l) { have[l.getAttribute("href")] = l; });
    var wait = [], want = {};
    Array.prototype.forEach.call(doc.head.querySelectorAll('link[rel="stylesheet"]'), function (l) {
      var href = l.getAttribute("href");
      want[href] = true;
      if (have[href]) { return; }
      var n = document.createElement("link");
      n.rel = "stylesheet"; n.href = href; if (l.media) { n.media = l.media; }
      wait.push(new Promise(function (ok) { n.onload = n.onerror = ok; }));
      document.head.appendChild(n);
    });
    Object.keys(have).forEach(function (href) { if (!want[href]) { have[href].parentNode.removeChild(have[href]); } });
    return Promise.all(wait);
  }

  // The navigation (side bar / bottom bar) stays in the page for good, like in a one-page app: only its state changes (active entry, dots),
  // so the marker glides once by itself. Replacing the bar with a new copy made it jump, flash and glide twice. Returns false when the bar
  // differs (other entries) - then the whole body is replaced as before.
  function keepNav(body) {
    var oldSide = document.querySelector(".shell > .side"), newSide = body.querySelector(".shell > .side");
    var oc = document.querySelector(".shell > .content"), nc = body.querySelector(".shell > .content");
    if (!oldSide || !newSide || !oc || !nc) { return false; }
    var ob = oldSide.querySelector("#tabbar"), nb = newSide.querySelector("#tabbar");
    if (!ob || !nb) { return false; }
    var ot = ob.querySelectorAll(".tab"), nt = nb.querySelectorAll(".tab");
    if (ot.length !== nt.length) { return false; }
    for (var i = 0; i < ot.length; i++) { if (ot[i].getAttribute("href") !== nt[i].getAttribute("href")) { return false; } }
    ob.className = nb.className;
    ["data-i", "data-d", "style"].forEach(function (n) { var v = nb.getAttribute(n); if (v === null) { ob.removeAttribute(n); } else { ob.setAttribute(n, v); } });
    for (var j = 0; j < ot.length; j++) {
      ot[j].classList.toggle("on", nt[j].classList.contains("on"));
      ["data-alert", "aria-label", "aria-current"].forEach(function (n) { var v = nt[j].getAttribute(n); if (v === null) { ot[j].removeAttribute(n); } else { ot[j].setAttribute(n, v); } });
    }
    ob.setAttribute("data-kept", "1");
    var of = oldSide.querySelector(".sb-foot"), nf = newSide.querySelector(".sb-foot");
    // the notes above the foot (a newer version, plugin updates, *New*: a package that is offered): they follow the page - what the page just showed (the Add tab marks
    // the offers as seen) is gone at once, not only after a reload
    var ou = oldSide.querySelector(".sb-upd"), nu = newSide.querySelector(".sb-upd");
    if (ou && nu) { ou.innerHTML = nu.innerHTML; }
    else if (ou) { ou.parentNode.removeChild(ou); }
    else if (nu && of) { of.parentNode.insertBefore(document.importNode(nu, true), of); }
    if (of && nf) { of.innerHTML = nf.innerHTML; }
    oc.replaceWith(nc);
    ["data-compact", "data-haptics", "data-live-poll", "data-live-v", "data-live-every", "data-nozoom", "data-sweep", "data-view-only", "data-limited"].forEach(function (n) { var v = body.getAttribute(n); if (v === null) { document.body.removeAttribute(n); } else { document.body.setAttribute(n, v); } });
    return true;
  }

  // what the head of a page of another car (or of the system) says about itself: the picture of the page, the manifest, the title of the app, the viewport (the zoom lock), the colour behind
  // the page - copied over so the tab, the bookmark and the first paint belong to the page that is shown
  function syncHead(doc) {
    [['link[rel="icon"][sizes="48x48"]', "href"], ['link[rel="icon"][type="image/svg+xml"]', "href"], ['link[rel="apple-touch-icon"]', "href"], ['link[rel="manifest"]', "href"], ['meta[name="apple-mobile-web-app-title"]', "content"], ['meta[name="viewport"]', "content"]].forEach(function (p) {
      var n = doc.head.querySelector(p[0]), o = document.head.querySelector(p[0]);
      if (n && o && n.getAttribute(p[1]) !== o.getAttribute(p[1])) { o.setAttribute(p[1], n.getAttribute(p[1])); }
    });
    var ns = doc.head.querySelector("style:not([id])"), os = document.head.querySelector("style:not([id])");
    if (ns && os && ns.textContent !== os.textContent) { os.textContent = ns.textContent; }
  }

  function swap(doc, url, push) {
    try { document.dispatchEvent(new Event("ca:leave")); } catch (e) { /* the old page may keep a still of its video (media.js) */ }
    ca.reset();
    Array.prototype.forEach.call(document.querySelectorAll("body > dialog.ifp-pop, body > dialog.jin-dlg"), function (d) { d.remove(); });  // (windows the old page moved to the body)
    var root = document.documentElement;
    ["lang", "dir", "data-theme"].forEach(function (n) { var v = doc.documentElement.getAttribute(n); if (v === null) { root.removeAttribute(n); } else { root.setAttribute(n, v); } });
    var accentNew = doc.getElementById("accent-custom"), accentOld = document.getElementById("accent-custom");
    if (accentNew && accentOld) { accentOld.textContent = accentNew.textContent; }
    var live = document.getElementById("theme-live");  // the colours a live switch of the design painted (settings): the page that comes brings its own design
    if (live && live.parentNode) { live.parentNode.removeChild(live); }
    document.title = doc.title;
    syncHead(doc);
    Array.prototype.forEach.call(doc.head.querySelectorAll('meta[name="color-scheme"],meta[name="theme-color"]'), function (m) {
      var old = document.head.querySelector('meta[name="' + m.getAttribute("name") + '"]' + (m.getAttribute("media") ? '[media="' + m.getAttribute("media") + '"]' : ""));
      if (old) { old.setAttribute("content", m.getAttribute("content")); }
    });
    var body = document.adoptNode(doc.body);
    var scripts = Array.prototype.slice.call(doc.head.querySelectorAll("script[src]")).concat(Array.prototype.slice.call(body.querySelectorAll("script[src]")));
    Array.prototype.forEach.call(document.head.querySelectorAll("script[src]"), function (o) {  // the page scripts of the old page: they run again below
      if (!/\/static\/(embed|softnav)\.js/.test(o.getAttribute("src"))) { o.parentNode.removeChild(o); }
    });
    if (!keepNav(body)) { document.body.replaceWith(body); }
    if (push) { history.pushState({ soft: 1 }, "", url); }
    window.scrollTo(0, 0);
    scripts.forEach(function (s) {
      var src = s.getAttribute("src");
      if (/\/static\/(embed|softnav)\.js/.test(src)) { return; }
      var n = document.createElement("script");
      n.src = src; n.async = false;
      document.head.appendChild(n);
    });
  }

  // The same page read again without a reload (resume.js, after the app was in the background): the old page stays on the screen until the new one is
  // there, the reader stays where he is. ``still`` says whether the page may still be swapped (nothing typed meanwhile). false = it cannot be done this way.
  ca.refresh = function (still) {
    var mine = token, here = location.href.split("#")[0];  // the address as it is NOW (a page may have tidied it, e.g. closed an edit card)
    return fetchPage(here).then(function (page) {
      var doc = page && new DOMParser().parseFromString(page.html, "text/html");
      if (!doc || !doc.querySelector(".shell:not(.setup)")) { return false; }
      return loadStyles(doc).then(function () {
        if (mine !== token || here !== location.href.split("#")[0] || !still()) { return true; }  // the reader went elsewhere or started to type: his page stays
        var y = window.scrollY;
        swap(doc, page.url, false);
        var put = function () { window.scrollTo({ top: y, left: 0, behavior: "instant" }); };
        put();
        setTimeout(put, 60); setTimeout(put, 300);  // (the page's own scripts run after the swap and may change its height, e.g. the tabs)
        return true;
      });
    });
  };

  function go(url, push) {
    var mine = ++token;
    var job = pending && pending.url === url && Date.now() - pending.at < 5000 ? pending.job : fetchPage(url);  // (only the download of THIS tap)
    pending = null;
    job.then(function (page) {
      if (mine !== token) { return; }
      if (!page) { location.assign(url); return; }
      var doc = new DOMParser().parseFromString(page.html, "text/html");
      if (!doc.querySelector(".shell:not(.setup)")) { location.assign(url); return; }
      scrolls[location.href] = window.scrollY;
      loadStyles(doc).then(function () {
        if (mine !== token) { return; }
        var run = function () {
          swap(doc, page.url, push);
          shown = page.url.split("#")[0];
          var hash = new URL(url, location.href).hash;  // a link with an anchor (#rp-list) keeps the reader at that card instead of the top
          var target = hash.length > 1 ? document.getElementById(decodeURIComponent(hash.slice(1))) : null;
          if (target || hash.indexOf("#tab-") === 0) { history.replaceState(history.state, "", shown + hash); }  // (a tab of a settings page: app.js, which runs again now, reads it from the address)
          if (target) { target.scrollIntoView(); }
        };
        run();  // no page transition: the bar stays, the content is swapped at once (a fade of the whole page made the bar flash)
      });
    }).catch(function () { location.assign(url); });
  }

  document.addEventListener("click", function (e) {
    if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) { return; }
    var a = e.target.closest && e.target.closest("a[href]");
    if (a && a.closest("#tabbar, .side") && a.origin === location.origin && a.pathname === location.pathname && a.search === location.search && !a.hash && !e.defaultPrevented) {
      e.preventDefault();  // the page you are on: a second tap on its entry takes you to the top, nothing reloads or glides
      window.scrollTo({ top: 0, behavior: "smooth" });
      return;
    }
    if (!a || !a.closest(".shell") || !sameApp(a)) { return; }
    e.preventDefault();
    go(a.href, true);
  });

  // start loading while the finger / mouse is still going down: the page is often there by the time the click ends
  function early(e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || !a.closest(".shell") || !sameApp(a) || (pending && pending.url === a.href && Date.now() - pending.at < 5000)) { return; }
    pending = { url: a.href, job: fetchPage(a.href), at: Date.now() };
    pending.job.catch(function () { pending = null; });
  }
  document.addEventListener("pointerdown", early, { passive: true });
  document.addEventListener("pointercancel", function () { pending = null; }, { passive: true });  // (the finger scrolled: no tap, the download is not kept)

  window.addEventListener("popstate", function () { if (location.href.split("#")[0] !== shown) { go(location.href, false); } });
  ca.keep = false;
})();
