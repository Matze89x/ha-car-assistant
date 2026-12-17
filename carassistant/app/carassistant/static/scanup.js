/* The way a photo of a paper (the registration certificate, a fuel receipt) goes to the server and what the person sees meanwhile - ONE place for both scans
   (static/registration.js, static/receipt.js load after this file). window.CAScan:
   - CAScan.send(url, blob, headers, hooks): the photo goes with an XMLHttpRequest, because only that reports how much of it has gone (fetch cannot). hooks.progress(sent,
     total) is called while it goes, hooks.done(text) with the answer of the server, hooks.fail(kind, status) when it did not work: kind "network" (the connection dropped or
     timed out - worth another try) or "http" (the server said no). Returns {abort()}.
   - CAScan.bar(el, t, hooks): the calm bar of the waiting (the .upd-prog of pc-core.css, built here once) with its phases - "prepare" (the photo is made smaller), "upload"
     (the real percent and "1.2 of 2.4 MB"), "reading" (the seconds), "checking" (the values found so far), "done" - one live line for screen readers, a Cancel button and,
     when the connection dropped, the message and a "Try again" button. t(key) gives the words of the page (data-t-p_* of the window). The bar remembers the phases it
     showed in data-seen (the order) and how far the upload came in data-up. */
(function () {
  var SHARE = { prepare: [0, 6], upload: [6, 40], reading: [40, 78], checking: [60, 94], done: [100, 100] }; /* the part of the bar a phase may fill (in percent) */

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

  window.CAScan = { send: send, bar: bar, size: size };
})();
