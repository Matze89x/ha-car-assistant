/* The way a photo of a paper (the registration certificate, a fuel receipt, an odometer, an invoice or policy) goes to the server and what the person sees meanwhile - ONE place for both scans
   (static/registration.js, static/receipt.js, static/invoiceup.js load after this file). window.CAScan:
   - CAScan.shrink(file, done, {side, above, keep}): the photo made smaller before it goes (see below).
   - CAScan.run(file, o): shrink, send and follow a job to its end (see run below).
   - CAScan.send(url, blob, headers, hooks): the photo goes with an XMLHttpRequest, because only that reports how much of it has gone (fetch cannot). hooks.progress(sent,
     total) is called while it goes, hooks.done(text) with the answer of the server, hooks.fail(kind, status) when it did not work: kind "network" (the connection dropped or
     timed out - worth another try) or "http" (the server said no). Returns {abort()}.
   - CAScan.bar(el, t, hooks): the calm bar of the waiting (the .upd-prog of pc-core.css, built here once) with its phases - "prepare" (the photo is made smaller), "upload"
     (the real percent and "1.2 of 2.4 MB"), "reading" (the seconds), "checking" (the values found so far), "done" - one live line for screen readers, a Cancel button and,
     when the connection dropped, the message and a "Try again" button. t(key) gives the words of the page (data-t-p_* of the window). The bar remembers the phases it
     showed in data-seen (the order) and how far the upload came in data-up. */
(function () {
  var SHARE = { prepare: [0, 6], upload: [6, 40], reading: [40, 78], checking: [60, 94], done: [100, 100] }; /* the part of the bar a phase may fill (in percent) */

  /* A picture that is longer than o.above px (or, when it is shorter, bigger than o.keep bytes) goes as a JPEG of o.side px: what the server brings the picture to
     anyway, so the reading is the same and the upload small. What is smaller already, a PDF and every format the browser cannot draw go as they are. The picture is
     read with a FileReader (a data: address): the page's rules (CSP) do not let an <img> load a blob: address, so a picture made from one never loaded. */
  function shrink(file, done, o) {
    if (!/^image\/(jpeg|png|webp)$/.test(file.type) || !window.FileReader) { done(file); return; }
    var finished = false, reader = new FileReader(), img = new Image(), timer = setTimeout(function () { end(file); }, 20000);
    function end(out) { if (finished) return; finished = true; clearTimeout(timer); done(out); }
    reader.onerror = function () { end(file); };
    reader.onload = function () { img.src = reader.result; };
    img.onerror = function () { end(file); };
    img.onload = function () {
      var side = Math.max(img.naturalWidth, img.naturalHeight), k = side > (o.above || o.side) ? o.side / side : 1, c = document.createElement('canvas'), g;
      if (k === 1 && file.size < o.keep) { end(file); return; } /* as the server would take it: no second JPEG pass for nothing */
      c.width = Math.max(1, Math.round(img.naturalWidth * k)); c.height = Math.max(1, Math.round(img.naturalHeight * k));
      g = c.getContext('2d');
      g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); /* (a PNG with a see-through part would turn black in a JPEG) */
      g.imageSmoothingQuality = 'high';
      g.drawImage(img, 0, 0, c.width, c.height);
      c.toBlob(function (b) { end(b && b.type === 'image/jpeg' && b.size < file.size ? b : file); }, 'image/jpeg', 0.85);
    };
    reader.readAsDataURL(file);
  }

  function size(bytes, lang) { /* "1.2" and the unit of the whole: KB below a megabyte, else MB (the files of the app are counted the same way) */
    var mb = bytes >= 1048576, v = bytes / (mb ? 1048576 : 1024);
    return v.toLocaleString(lang || undefined, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  }

  function send(url, blob, headers, hooks) {
    var xhr = new XMLHttpRequest(), ended = false;
    function fail(kind, status) { if (ended) return; ended = true; hooks.fail(kind, status); }
    xhr.open('POST', url);
    Object.keys(headers || {}).forEach(function (k) { xhr.setRequestHeader(k, headers[k]); });
    xhr.withCredentials = true;
    xhr.upload.onprogress = function (e) { if (e.lengthComputable && hooks.progress) hooks.progress(e.loaded, e.total); };
    xhr.upload.onload = function () { if (hooks.progress) hooks.progress(blob.size, blob.size); }; /* (a small photo may go in one piece, without a single progress event) */
    xhr.onload = function () {
      if (ended) return;
      if (xhr.status >= 200 && xhr.status < 300) { ended = true; hooks.done(xhr.responseText); } else fail('http', xhr.status);
    };
    xhr.onerror = function () { fail('network', 0); };
    xhr.ontimeout = function () { fail('network', 0); };
    xhr.timeout = 120000;
    xhr.send(blob);
    return { abort: function () { ended = true; xhr.abort(); } };
  }

  /* The words of a scan under the bar (or, for a counter, in its place): a result in the strip above the buttons gets a round symbol first, then the words. */
  function note(el, text, tone) {
    if (!el) return;
    el.textContent = '';
    if (text && (tone === 'ok' || tone === 'warn') && el.closest('.fuel-scan')) { /* a result in the strip above the buttons: a round symbol, then the words (the paths are those of check-circle and alert in icons.py) */
      var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), path = document.createElementNS('http://www.w3.org/2000/svg', 'path'), span = document.createElement('span');
      svg.setAttribute('class', 'ico'); svg.setAttribute('width', '20'); svg.setAttribute('height', '20'); svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('fill', 'currentColor'); svg.setAttribute('aria-hidden', 'true');
      path.setAttribute('d', tone === 'ok' ? 'M12 2C6.5 2 2 6.5 2 12S6.5 22 12 22 22 17.5 22 12 17.5 2 12 2M10 17L5 12L6.41 10.59L10 14.17L17.59 6.58L19 8L10 17Z' : 'M13 14H11V10H13M13 18H11V16H13M1 21H23L12 2L1 21Z');
      svg.appendChild(path); span.textContent = text; el.appendChild(svg); el.appendChild(span);
    } else el.textContent = text || '';
    el.hidden = !text;
    el.className = 'hint scan-note' + (tone ? ' ' + tone : '');
  }

  function make(tag, cls, attr) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    Object.keys(attr || {}).forEach(function (k) { el.setAttribute(k, attr[k]); });
    return el;
  }

  function bar(el, t, hooks) {
    var label = make('span', 'upd-prog-label', { role: 'status', 'aria-live': 'polite' }), pct = make('span', 'upd-prog-pct'),
        fill = make('div', 'bar-fill'), detail = make('div', 'upd-prog-detail'), top = make('div', 'upd-prog-top'), track = make('div', 'bar', { 'aria-hidden': 'true' }),
        acts = make('div', 'scan-prog-acts'), cancel = make('button', 'button small', { type: 'button' }), retry = make('button', 'button small primary', { type: 'button' }),
        high = 0, shown = '';
    cancel.textContent = t('p_cancel'); retry.textContent = t('p_retry'); retry.hidden = true;
    top.appendChild(label); top.appendChild(pct); track.appendChild(fill); acts.appendChild(retry); acts.appendChild(cancel);
    el.textContent = '';
    [top, track, detail, acts].forEach(function (n) { el.appendChild(n); });
    el.classList.add('scan-prog');
    cancel.addEventListener('click', function () { if (hooks.cancel) hooks.cancel(); });
    retry.addEventListener('click', function () { if (hooks.retry) hooks.retry(); });

    function width(phase, within) { /* where the bar stands: inside the share of the phase, and never backwards */
      var s = SHARE[phase] || SHARE.reading, w = s[0] + (s[1] - s[0]) * Math.max(0, Math.min(1, within));
      high = Math.max(high, w);
      fill.style.width = high + '%';
    }

    return {
      reset: function () { high = 0; shown = ''; el.removeAttribute('data-seen'); el.removeAttribute('data-up'); el.removeAttribute('data-state'); retry.hidden = true; cancel.hidden = false; fill.style.width = '0%'; },
      show: function () { el.hidden = false; },
      hide: function () { el.hidden = true; el.removeAttribute('data-live'); },
      phase: function (phase, d) { /* d: {sent, total, secs, found, within} */
        d = d || {};
        var line = t('p_' + phase), within = d.within || 0;
        el.hidden = false;
        el.removeAttribute('data-state');
        retry.hidden = true; cancel.hidden = phase === 'done';
        if (phase === 'upload' && d.total) {
          within = d.sent / d.total;
          pct.textContent = Math.floor(100 * within) + ' %';
          var unit = d.total >= 1048576 ? 'MB' : 'KB', lang = document.documentElement.lang;
          detail.textContent = t('p_size').replace('{sent}', size(d.sent, lang).toString()).replace('{total}', size(d.total, lang)).replace('{unit}', unit);
          el.setAttribute('data-up', String(Math.floor(100 * within)));
        } else if (phase === 'reading' || phase === 'checking') {
          pct.textContent = Math.round(d.secs || 0) + ' s';
          detail.textContent = d.found ? t('p_found').replace('{n}', String(d.found)) : '';
          within = phase === 'reading' ? 1 - Math.exp(-(d.secs || 0) / 10) : Math.min(1, (d.readings || 1) / 5);
        } else { pct.textContent = ''; detail.textContent = ''; }
        if (phase === 'done') { pct.textContent = '100 %'; el.removeAttribute('data-live'); } else el.setAttribute('data-live', '');
        if (line !== shown) { label.textContent = line; shown = line; } /* (the words change with the phase only: a reader is told once, not at every tick) */
        var seen = (el.getAttribute('data-seen') || '').split(' ').filter(Boolean);
        if (seen[seen.length - 1] !== phase) { seen.push(phase); el.setAttribute('data-seen', seen.join(' ')); }
        width(phase, within);
      },
      interrupted: function () { /* the connection dropped: say so, offer another try with the same photo */
        el.hidden = false;
        el.removeAttribute('data-live');
        el.setAttribute('data-state', 'failed');
        label.textContent = t('p_interrupted'); shown = t('p_interrupted');
        pct.textContent = ''; detail.textContent = '';
        retry.hidden = false; cancel.hidden = false;
        retry.focus();
      },
    };
  }

  /* The whole way of ONE photo of a paper through the bar: made smaller (o.shrink), sent with the real percent to o.url (a job), then the job is asked for every
     0.7 s until it is done - the ONE flow of the receipt, the odometer and the invoice. o: {url (the address that starts the job; the state is asked at url/<id>),
     headers, shrink, prog (the element of the bar), t, partial(d) (every answer while it reads), done(d) (the final answer), fail() (nothing came of it),
     cancelled(), end() (always last: unlock the buttons), settle (ms the full bar is shown before done is called), keep (ms the bar stays after it)}.
     Returns {stop()}; a dropped connection while the photo goes offers Try again with the same photo. */
  function run(file, o) {
    var TICK = 700, GIVE_UP = 300000, me = { stopped: false, sending: null, timer: 0, blob: null }, parts = o.url.split('?'), b;
    function over(keep) { me.stopped = true; if (o.end) o.end(); if (keep) setTimeout(function () { if (o.prog.scanRun === me) b.hide(); }, keep); else b.hide(); } /* (a bar that was shown again for the next photo is left alone) */
    function stop() { clearTimeout(me.timer); if (me.sending) me.sending.abort(); over(0); if (o.cancelled) o.cancelled(); }
    function fail() { over(0); o.fail(); } /* (the bar is put away BEFORE the callback: that may start the next file in the same element) */
    o.prog.scanRun = me;
    b = bar(o.prog, o.t, { cancel: stop, retry: function () { upload(me.blob); } });
    function follow(id, began, fails) {
      me.timer = setTimeout(function () {
        if (me.stopped) return;
        fetch(parts[0] + '/' + encodeURIComponent(id) + (parts[1] ? '?' + parts[1] : ''), { credentials: 'same-origin', cache: 'no-store' })
          .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
          .then(function (d) {
            if (me.stopped) return;
            if (d.phase === 'done') {
              b.phase('done');
              setTimeout(function () { if (me.stopped) return; over(o.keep === undefined ? 1200 : o.keep); o.done(d); }, o.settle || 0);
              return;
            }
            if (d.phase === 'error' || Date.now() - began > GIVE_UP) { fail(); return; }
            b.phase(d.phase === 'checking' ? 'checking' : 'reading', { secs: d.elapsed, found: (d.found || []).length, readings: d.readings });
            if (o.partial) o.partial(d);
            follow(id, began, 0);
          })
          .catch(function () {
            if (me.stopped) return;
            if (fails >= 3 || Date.now() - began > GIVE_UP) { fail(); return; } /* a network that hiccups is asked again, three times */
            follow(id, began, fails + 1);
          });
      }, TICK);
    }
    function upload(blob) {
      me.blob = blob; me.stopped = false;
      b.phase('upload', { sent: 0, total: blob.size });
      var head = { 'Content-Type': blob.type || 'application/octet-stream' };
      Object.keys(o.headers || {}).forEach(function (k) { head[k] = o.headers[k]; });
      me.sending = send(o.url, blob, head, {
        progress: function (sent, total) { if (!me.stopped) b.phase('upload', { sent: sent, total: total }); },
        done: function (text) {
          var d; try { d = JSON.parse(text); } catch (x) { d = null; }
          if (me.stopped) return;
          if (!d || !d.id) { fail(); return; }
          b.phase('reading', { secs: 0 });
          follow(d.id, Date.now(), 0);
        },
        fail: function (kind) {
          if (me.stopped) return;
          if (kind === 'network') { me.stopped = true; b.interrupted(); return; } /* the buttons stay locked: Try again or Cancel */
          fail();
        }
      });
    }
    b.reset();
    b.phase('prepare');
    shrink(file, function (blob) { if (!me.stopped) upload(blob); }, o.shrink);
    return { stop: stop };
  }

  window.CAScan = { send: send, bar: bar, size: size, shrink: shrink, run: run, note: note };
})();
