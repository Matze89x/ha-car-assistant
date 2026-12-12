// Vehicle photos & videos.
// Home: the car's video plays ONCE and then stands still on its last frame (it is copied into a canvas, so leaving and coming back never
// shows the start again); tapping it plays it again. It starts when the picture is really visible, pauses when it is not, and falls back to the
// photo when it cannot play (power saving, errors, "reduce motion").
// Library page: thumbnails of videos load their first frame only when they are scrolled into view; a chosen file uploads at once (a big picture is scaled down first).
(function () {
  // ---- what Home shows and the car's photo: every choice is saved at once (no Save button)
  var choose = document.getElementById("mediasel");
  if (choose) {
    Array.prototype.forEach.call(document.querySelectorAll('input[form="mediasel"]'), function (r) {
      r.addEventListener("change", function () { choose.submit(); });
    });
  }
  // ---- the library page
  // A chosen video: take one picture of it (about the middle, 640 px wide) and send it along as its preview; any failure just skips it.
  function takePoster(file, slot, done) {
    var url, vid = document.createElement("video"), finished = false;
    function end() { if (finished) { return; } finished = true; if (url) { URL.revokeObjectURL(url); } done(); }
    try {
      url = URL.createObjectURL(file); vid.muted = true; vid.preload = "metadata"; vid.setAttribute("playsinline", "");
      vid.addEventListener("loadedmetadata", function () { try { vid.currentTime = vid.duration > 1 ? vid.duration / 2 : 0; } catch (e) { end(); } }, { once: true });
      vid.addEventListener("seeked", function () {
        try {
          var w = Math.min(640, vid.videoWidth), h = Math.round(w * vid.videoHeight / vid.videoWidth), c = document.createElement("canvas");
          c.width = w; c.height = h; c.getContext("2d").drawImage(vid, 0, 0, w, h);
          c.toBlob(function (b) {
            try { if (b && window.DataTransfer) { var dt = new DataTransfer(); dt.items.add(new File([b], "poster.jpg", { type: "image/jpeg" })); slot.files = dt.files; } } catch (e) { /* no preview */ }
            end();
          }, "image/jpeg", 0.8);
        } catch (e) { end(); }
      }, { once: true });
      vid.addEventListener("error", end, { once: true });
      setTimeout(end, 4000); vid.src = url;
    } catch (e) { end(); }
  }
  // A chosen picture is scaled down in the browser before it is sent: a big one (a cut-out of 4000 px is 10 MB and more) would take long to upload, and the
  // app shows a car about 500 px wide at most (MAX_SIDE = 1920 in media.py, which scales again when this does not run). The picture keeps its type - a PNG stays a PNG with its
  // transparency, the page puts the glow under a PNG - and what is sent is the new one only when it is really smaller; any failure sends the original.
  var MAX_SIDE = 1920, SHRINK_FROM = 2 * 1024 * 1024;
  function shrinkPhoto(file, el, done) {
    var type = file.type;
    if (!/^image\/(png|jpeg|webp)$/.test(type) || !window.DataTransfer || !window.File) { done(); return; }
    var img = new Image(), finished = false;
    function end() { if (finished) { return; } finished = true; done(); }
    img.onload = function () {
      try {
        var w = img.naturalWidth, h = img.naturalHeight, k = Math.min(1, MAX_SIDE / Math.max(w, h));
        if (!w || !h || (k === 1 && file.size < SHRINK_FROM)) { end(); return; }  // small already: as it is
        var c = document.createElement("canvas"), x;
        c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(h * k));
        x = c.getContext("2d"); x.imageSmoothingEnabled = true; x.imageSmoothingQuality = "high";
        x.drawImage(img, 0, 0, c.width, c.height);
        c.toBlob(function (b) {
          try {
            if (b && b.type === type && b.size < file.size) {  // a browser that cannot write this type gives another one: then the original goes
              var dt = new DataTransfer(); dt.items.add(new File([b], file.name, { type: type })); el.files = dt.files;
            }
          } catch (e) { /* the original goes */ }
          end();
        }, type, 0.9);
      } catch (e) { end(); }
    };
    img.onerror = end;  // a format the browser cannot draw: as it is
    // The picture is read as a data address, not as a blob address: the page's rules (img-src 'self' data:) do not let it draw a blob. An <img> also turns a
    // camera photo upright by itself (its orientation), which the canvas then copies.
    try {
      var rd = new FileReader(); rd.onload = function () { img.src = String(rd.result); }; rd.onerror = end; rd.readAsDataURL(file);
      setTimeout(end, 20000);
    } catch (e) { end(); }
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-autosubmit]"), function (el) {
    el.addEventListener("change", function () {
      var go = function () { if (el.form) { el.form.submit(); } else { el.submit(); } };
      var tile = el.closest(".media-add");
      if (tile && el.files && el.files[0]) { tile.classList.add("busy"); }  // a big file takes a while: the tile says so until the page comes back
      var f = el.files && el.files[0], slot = el.form && el.form.querySelector(".poster-slot");
      if (el.hasAttribute("data-poster") && f && slot && /^video\//.test(f.type)) { takePoster(f, slot, go); }
      else if (el.hasAttribute("data-shrink") && f) { shrinkPhoto(f, el, go); }
      else { go(); }
    });
  });
  var thumbs = document.querySelectorAll(".media-pick video[data-src]");
  if (thumbs.length) {
    var load = function (v) {
      v.preload = "metadata";
      v.addEventListener("loadedmetadata", function () { try { if (v.duration > 1) { v.currentTime = v.duration / 2; } } catch (e) { /* keeps the first frame */ } }, { once: true });  // the preview is the middle of the video
      v.src = v.getAttribute("data-src"); v.removeAttribute("data-src");
    };
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); load(e.target); } }); });
      Array.prototype.forEach.call(thumbs, function (v) { io.observe(v); });
    } else { Array.prototype.forEach.call(thumbs, load); }
  }

  // ---- the hero video
  var v = document.querySelector("video.hero-video");
  if (!v) { return; }
  var wrap = v.parentNode, kind = v.getAttribute("data-kind") || "adapt";
  var SRC = v.getAttribute("data-src") || "", POSTER = v.getAttribute("data-poster") || "";
  // The muted PROPERTY, not only the attribute: a video that a page swap put in has the attribute but not the property, and a phone refuses to start it.
  v.muted = true; v.defaultMuted = true; v.loop = false; v.removeAttribute("loop"); v.setAttribute("playsinline", "");
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) { giveUp(); return; }

  var done = false, seeking = false, canvas = null, shown = false, sampled = false, tries = 0, watchdog = null, started = false, kept = null;
  // The video cannot start (an error, no permission, low power, too slow): a picture stands - the last frame of the earlier visit, else the video's own
  // picture - and the box is never empty. Only when there is no picture at all, the car photo takes over (as it always did).
  // A picture that is still ON ITS WAY (the poster, the last frame) is waited for (four seconds at most): a phone that refuses the video at once - before the
  // picture has arrived - must not fall back to the car photo and then show the picture on top of it.
  var pending = 0, patience = null, tapped = false, blobTried = false, blobBusy = false, diag = "";
  // Why the video does not play, in words the person can read out: the video's own error, else the name of what the browser refused with, and what the
  // server really answered for the address of the video (see probe()).
  var WHY = v.getAttribute("data-why") || "";
  function reason(e) {
    var er = v.error, r = "";
    if (er && er.code) { r = { 1: "aborted", 2: "network", 3: "decode", 4: "format not supported" }[er.code] || ("code " + er.code); } else { r = (e && e.name) || ""; }
    return r + (diag ? (r ? " - " : "") + diag : "");
  }
  function whyNote(e) {  // after a tap that did not help: a line over the picture for a few seconds (the phone's own answer is the one thing we cannot see from here)
    if (!WHY) { return; }
    var old = wrap.querySelector(".hero-why"); if (old) { old.parentNode.removeChild(old); }
    var n = document.createElement("span"), r = reason(e); n.className = "hero-why"; n.setAttribute("role", "status");
    n.textContent = WHY + (r ? " (" + r + ")" : "");
    wrap.appendChild(n); setTimeout(function () { if (n.parentNode) { n.parentNode.removeChild(n); } }, 12000);
  }
  // What the server really delivers for the video's address, asked the way the page itself asks (same address, same sign-in): a phone's video player
  // makes its own request, which can be refused (no sign-in, a proxy that ignores ranges) although the file is fine.
  function probe(done_) {
    if (!window.fetch) { done_(null); return; }
    fetch(SRC, { headers: { Range: "bytes=0-4095" }, credentials: "same-origin", cache: "no-store" }).then(function (r) {
      return r.arrayBuffer().then(function (buf) {
        var b = new Uint8Array(buf), mp4 = b.length > 11 && String.fromCharCode(b[4], b[5], b[6], b[7]) === "ftyp";
        var webm = b.length > 3 && b[0] === 0x1a && b[1] === 0x45 && b[2] === 0xdf && b[3] === 0xa3;
        done_({ status: r.status, type: (r.headers.get("content-type") || "").split(";")[0], redirected: r.redirected, video: mp4 || webm });
      });
    }).catch(function () { done_(null); });
  }
  function said(p) { return p ? "server " + p.status + " " + (p.type || "?") + (p.redirected ? " (redirected)" : "") + (p.video ? "" : ", not a video") : "server not reached"; }
  // The player refused the address, but the server delivers a real video: the page fetches the file itself and plays it from memory (it is at most
  // 40 MB, and only done when the direct way failed).
  function viaFetch(fromTap) {
    blobTried = true; blobBusy = true; clearTimeout(watchdog);
    probe(function (p) {
      diag = said(p);
      if (!p || !p.video || (p.status !== 200 && p.status !== 206)) { blobBusy = false; giveUp(); return; }
      fetch(SRC, { credentials: "same-origin" }).then(function (r) {
        if (!r.ok) { throw new Error("status " + r.status); }
        return r.blob();
      }).then(function (blob) {
        var type = /^video\//.test(p.type) ? p.type : "video/mp4";
        blobBusy = false; started = false; done = false; diag += ", from memory too";
        v.muted = true; v.src = URL.createObjectURL(new Blob([blob], { type: type }));
        watchdog = setTimeout(function () { if (!started && !done) { diag += ", still not playing"; giveUp(); } }, 9000);
        if (fromTap) { shown = true; tapped = true; }
        go();
      }).catch(function () { blobBusy = false; diag += ", download failed"; giveUp(); });
    });
  }
  function refuse() {  // the video could not start: first the way over fetch (once), then the picture stays
    if (started || done || blobBusy) { return; }
    var er = v.error;
    if (!blobTried && ((er && (er.code === 2 || er.code === 4)) || (!er && v.readyState === 0 && v.networkState === 3))) { viaFetch(false); return; }
    giveUp();
  }
  function giveUp() {
    clearTimeout(watchdog);
    if (canvas) { wrap.classList.add("vplay"); if (tapped) { whyNote(null); } return; }
    if (pending > 0) {
      if (!patience) { patience = setTimeout(function () { pending = 0; giveUp(); }, 4000); }
      return;
    }
    clearTimeout(patience); patience = null;
    wrap.classList.add("failed"); try { v.pause(); } catch (e) { /* stays */ }  // the video element stays (hidden): a tap tries again
    if (tapped) { whyNote(null); }
  }
  function stillSettled() {  // a picture arrived (or could not): a video that gave up meanwhile now looks at what there is
    if (pending > 0) { pending--; }
    if (patience && pending === 0) { clearTimeout(patience); patience = null; giveUp(); }
  }
  // The video plays once per visit of the app. Its last frame is kept (as a picture, in the browser's session storage); coming back to Home shows
  // that picture at once - the video is not loaded or started again until it is tapped.
  var KEY = "ca.vp:" + (v.getAttribute("data-src") || ""), saved = null, usedSaved = false;
  try { saved = sessionStorage.getItem(KEY + ":img"); } catch (e) { saved = null; }
  var savedT = null, resumeAt = 0;  // the second the video had reached when the page was left before its end
  try { savedT = sessionStorage.getItem(KEY + ":t"); } catch (e) { savedT = null; }

  // "Match": the page rebuilds the video's background from its left and right edge colours (top to bottom), behind the video.
  function sampleBg(el) {
    var c = document.createElement("canvas"); c.width = 96; c.height = 54;
    var x = c.getContext("2d"); x.drawImage(el || v, 0, 0, 96, 54);
    var d = x.getImageData(0, 0, 96, 54).data, stops = [], r, rr, k, col, i, R, G, B, n, seen = 0;
    for (r = 0; r < 54; r += 4) {
      R = G = B = n = 0;
      for (rr = r; rr < Math.min(r + 4, 54); rr++) {
        for (k = 0; k < 8; k++) {
          col = k < 4 ? k : 92 + k; i = (rr * 96 + col) * 4;
          if (d[i + 3] > 0) { seen++; }
          R += d[i]; G += d[i + 1]; B += d[i + 2]; n++;
        }
      }
      stops.push("rgb(" + Math.round(R / n) + "," + Math.round(G / n) + "," + Math.round(B / n) + ") " + ((r + 2) / 54 * 100).toFixed(1) + "%");
    }
    return seen ? "linear-gradient(to bottom," + stops.join(",") + ")" : null;
  }
  function reveal() {
    if (kind === "adapt" && !sampled) {
      var g = null; try { g = sampleBg(); } catch (e) { g = null; }
      if (g) { wrap.style.setProperty("--hero-bg", g); sampled = true; }
      else if (tries++ < 6) { setTimeout(reveal, 120); return; }
      else { wrap.classList.remove("adapt"); wrap.classList.add("black"); }  // could not read the edges: blend like "Black"
    }
    wrap.classList.remove("failed"); wrap.classList.add("vplay");
  }
  function freeze() {
    if (canvas) { return true; }
    try {
      var w = v.videoWidth, h = v.videoHeight; if (!w || !h) { return false; }
      var c = document.createElement("canvas"); c.width = w; c.height = h;
      var x = c.getContext("2d"); x.drawImage(v, 0, 0, w, h);
      if (!x.getImageData(w >> 1, h >> 1, 1, 1).data[3] && !x.getImageData(2, 2, 1, 1).data[3]) { return false; }
      c.className = "hero-video hero-frozen"; c.setAttribute("aria-hidden", "true");
      v.parentNode.insertBefore(c, v.nextSibling); v.classList.add("vgone"); canvas = c; return true;
    } catch (e) { return false; }
  }
  function unfreeze() {
    v.style.transition = "none"; v.classList.remove("vgone");
    if (canvas) { kept = canvas; canvas.parentNode.removeChild(canvas); canvas = null; }
    setTimeout(function () { v.style.transition = ""; }, 60);
  }
  // The picture of an earlier visit stands in until the video really plays (and again when it cannot).
  function showStill(src, bg) {
    var pic = new Image();
    pic.className = "hero-video hero-frozen"; pic.alt = ""; pic.setAttribute("aria-hidden", "true");
    pic.onload = function () {
      if (started || (canvas && canvas !== pic)) { if (pic.parentNode) { pic.parentNode.removeChild(pic); } stillSettled(); return; }  // the video was faster
      if (kind === "adapt") {
        if (bg) { wrap.style.setProperty("--hero-bg", bg); }
        else { try { var g = sampleBg(pic); if (g) { wrap.style.setProperty("--hero-bg", g); } } catch (e) { /* the video rebuilds it */ } }
      }
      v.classList.add("vgone"); canvas = pic; usedSaved = true; sampled = true; wrap.classList.add("vplay");
      stillSettled();
    };
    pic.onerror = function () { if (pic.parentNode) { pic.parentNode.removeChild(pic); } stillSettled(); };
    pending++; v.parentNode.insertBefore(pic, v.nextSibling); pic.src = src;
  }
  // The last frame of the last visit, kept for good (not only for the session): after days without the app the picture is there before the video is.
  var LAST = "ca.hero.last";
  function lastStill() {
    try { var o = JSON.parse(localStorage.getItem(LAST) || "null"); return o && o.src === SRC && o.img ? o : null; } catch (e) { return null; }
  }
  // A picture of what the video shows right now (or of its frozen last frame): kept when Home is left, so coming back never shows an empty box.
  function stillOf() {
    if (canvas && canvas.toDataURL) { try { return canvas.toDataURL("image/jpeg", 0.85); } catch (e) { return ""; } }
    try {
      var w = v.videoWidth, h = v.videoHeight; if (!w || !h || v.readyState < 2) { return ""; }
      var k = Math.min(1, 960 / w), c = document.createElement("canvas"); c.width = Math.round(w * k); c.height = Math.round(h * k);
      var x = c.getContext("2d"); x.drawImage(v, 0, 0, c.width, c.height);
      if (!x.getImageData(c.width >> 1, c.height >> 1, 1, 1).data[3] && !x.getImageData(2, 2, 1, 1).data[3]) { return ""; }
      return c.toDataURL("image/jpeg", 0.85);
    } catch (e) { return ""; }
  }
  function remember(partial) {
    var img = stillOf(); if (!img) { return; }
    try {
      sessionStorage.setItem(KEY + ":img", img);
      sessionStorage.setItem(KEY + ":bg", wrap.style.getPropertyValue("--hero-bg") || "");
      if (partial) { sessionStorage.setItem(KEY + ":t", String(v.currentTime || 0)); } else { sessionStorage.removeItem(KEY + ":t"); }
    } catch (e) { /* too big or no storage */ }
    if (!partial) { try { localStorage.setItem(LAST, JSON.stringify({ src: SRC, img: img, bg: wrap.style.getPropertyValue("--hero-bg") || "" })); } catch (e) { /* no room: the next visit starts from the video's own picture */ } }
  }
  function leaving() { if (!done) { remember(true); } }
  document.addEventListener("ca:leave", leaving);
  window.addEventListener("pagehide", leaving);
  // Without a canvas: when Home comes back and the video no longer stands at its end, jump to the last frame (hidden meanwhile).
  function reseek() {
    if (!done || canvas || !isFinite(v.duration) || Math.abs(v.currentTime - v.duration) < 0.15) { return; }
    wrap.classList.remove("vplay"); seeking = true;
    try { v.currentTime = Math.max(0, v.duration - 0.04); } catch (e) { seeking = false; wrap.classList.add("vplay"); }
  }
  v.addEventListener("loadedmetadata", function () {
    if (v.videoWidth && v.videoHeight) { wrap.style.aspectRatio = v.videoWidth + " / " + v.videoHeight; }
    if (resumeAt > 0 && isFinite(v.duration)) {  // Home was left in the middle of the video: go on where it stopped (the picture of that moment stands meanwhile)
      if (resumeAt >= v.duration - 0.2) { done = true; seeking = true; try { v.currentTime = Math.max(0, v.duration - 0.04); } catch (e) { seeking = false; } }
      else { try { v.currentTime = resumeAt; } catch (e) { /* plays from the start */ } }
      resumeAt = 0;
    }
  });
  v.addEventListener("seeked", function () { if (seeking) { seeking = false; freeze(); wrap.classList.add("vplay"); } });
  v.addEventListener("loadeddata", reveal);  // the first frame shows at once: no empty box, and no photo, before the video starts
  v.addEventListener("playing", function () { started = true; clearTimeout(watchdog); reveal(); if (usedSaved && !done && canvas) { unfreeze(); usedSaved = false; } });  // the resumed video takes over from the picture
  v.addEventListener("ended", function () {
    done = true; started = true; clearTimeout(watchdog); v.pause(); freeze();
    remember(false);
    if (kind === "adapt" && sampled) { try { var g = sampleBg(); if (g) { wrap.style.setProperty("--hero-bg", g); } } catch (e) { /* keep the first sample */ } }
  });
  v.addEventListener("error", refuse);
  function go() {
    if (done || v.ended || !shown || document.hidden) { return; }
    v.muted = true;
    var p = v.play(); if (p && p.catch) { p.catch(function () { if (!started) { refuse(); } }); }
  }
  // From the page's start on: when the video has not really played after nine seconds, the picture stays (and a tap tries again).
  watchdog = setTimeout(function () {
    if (started || done || blobBusy) { return; }
    // The player asked and nothing arrived at all (loading, or no source): the page asks for the file itself. A phone that does not load on purpose (power
    // or data saving: the player stands idle) is left alone - no download in the background.
    if (!blobTried && v.readyState === 0 && (v.networkState === 2 || v.networkState === 3)) { viaFetch(false); } else { giveUp(); }
  }, 9000);
  // Tap: plays again from the start (only when it is not running); the standing last frame is replaced at that very moment.
  wrap.addEventListener("click", function () {
    if (!v.parentNode) { return; }
    if (blobBusy) { return; }
    if (v.error && !blobTried) { tapped = true; viaFetch(true); return; }  // the player refused the address: ask for the file ourselves
    if (v.ended || v.paused) {
      var retry = wrap.classList.contains("failed");  // nothing could be shown: the tap is a new try, from the start
      if (!v.getAttribute("src")) { v.src = v.getAttribute("data-src"); }
      else if (v.error) { try { v.load(); } catch (e) { /* the next play() says why */ } }
      var held = canvas;
      unfreeze(); try { v.currentTime = 0; } catch (e) { /* not seekable yet */ }
      if (retry) { wrap.classList.remove("failed"); wrap.classList.add("vplay"); }
      done = false; shown = true; started = false; usedSaved = !!held; v.muted = true; tapped = true;
      var p = v.play();
      if (p && p.catch) {
        p.catch(function (e) {
          whyNote(e);
          if (held && !canvas && !started) { v.classList.add("vgone"); wrap.insertBefore(held, v.nextSibling); canvas = held; done = true; }
          else if (retry && !started) { wrap.classList.remove("vplay"); wrap.classList.add("failed"); }
        });
      }
    }
  });
  document.addEventListener("visibilitychange", function () { if (document.hidden) { if (!done) { remember(true); v.pause(); } } else if (done) { reseek(); } else { go(); } });
  window.addEventListener("pageshow", function () { if (done) { reseek(); } else { go(); } });  // a page the phone kept and brings back: the video starts again
  setTimeout(function () {  // the observer below reports nothing on some phones when the page was restored: then look for ourselves
    if (shown || done || document.hidden) { return; }
    var r = wrap.getBoundingClientRect();
    if (r.bottom > 0 && r.top < (window.innerHeight || 800)) { shown = true; go(); }
  }, 1500);
  if (saved) {
    var pic = new Image();
    pic.className = "hero-video hero-frozen"; pic.alt = ""; pic.setAttribute("aria-hidden", "true");
    var partial = savedT !== null && isFinite(parseFloat(savedT));  // left before the end: the video goes on from there
    pic.onload = function () {
      var bg = ""; try { bg = sessionStorage.getItem(KEY + ":bg") || ""; } catch (e) { bg = ""; }
      if (bg && kind === "adapt") { wrap.style.setProperty("--hero-bg", bg); }
      v.classList.add("vgone"); canvas = pic; done = !partial; usedSaved = true; sampled = true;
      wrap.classList.add("vplay");
      stillSettled();
    };
    pic.onerror = function () { try { sessionStorage.removeItem(KEY + ":img"); } catch (e) { /* ignore */ } stillSettled(); };
    pending++; v.parentNode.insertBefore(pic, v.nextSibling);
    pic.src = saved;
    if (!partial) { return; }
    resumeAt = parseFloat(savedT);
  }
  var last = lastStill();
  if (!saved) { if (last) { showStill(last.img, last.bg); } else if (POSTER) { showStill(POSTER, ""); } }  // (a picture of this very session is already standing)
  v.src = SRC;
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (es) {
      es.forEach(function (e) { shown = e.isIntersecting; if (shown) { if (done) { reseek(); } else { go(); } } else if (!done) { v.pause(); } });
    }).observe(wrap);
  } else { shown = true; go(); }
})();
