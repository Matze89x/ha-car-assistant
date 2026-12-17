/* Receipt and odometer photos: a photo or a file fills in the form it was chosen in (the server reads it, see receipt.py / odometer_scan.py). Nothing is saved
   before the person presses save.
   - A form of a refuel has two buttons: [data-scan-btn="camera"] (the camera at once) and [data-scan-btn="file"] (a photo from the library or a PDF), each with
     its hidden input [data-scan-file="camera|file"] beside it. The address and the words come from the nearest ancestor with [data-scan].
   - The odometer box has one button [data-scan-btn] and one input [data-scan-file] (the phone offers camera or library). */
(function () {
  var FIELDS = ['date', 'amount', 'price_per_unit', 'price_total', 'station', 'notes', 'odometer', 'odometer_km', 'fuel_kind'];

  /* A picture longer than 2600 px goes as a JPEG of 2000 px: exactly what the server does with it anyway (receipt.clean brings every photo to 2000 px unless
     it is within 0.7 ... 1.3 times of that), so the reading is the same and the upload small. What is shorter, a PDF and every format the browser cannot
     draw go as they are. The picture is read with a FileReader (a data: address): the page's rules (CSP) do not let an <img> load a blob: address, so a
     picture that was made from one never loaded and nothing was ever scaled. */
  var SIDE = 1600, ABOVE = 1700, KEEP = 700 * 1024; /* (a receipt or a counter is read well from 1600 px: ~0.5 MB instead of 3-5 MB from a phone camera; a picture that is smaller already stays as it is) */
  function shrink(file, done) {
    if (!/^image\/(jpeg|png|webp)$/.test(file.type) || !window.FileReader) { done(file); return; }
    var finished = false, reader = new FileReader(), img = new Image(), timer = setTimeout(function () { end(file); }, 20000);
    function end(out) { if (finished) return; finished = true; clearTimeout(timer); done(out); }
    reader.onerror = function () { end(file); };
    reader.onload = function () { img.src = reader.result; };
    img.onerror = function () { end(file); };
    img.onload = function () {
      var side = Math.max(img.naturalWidth, img.naturalHeight), k = side > ABOVE ? SIDE / side : 1, c = document.createElement('canvas'), g;
      if (k === 1 && file.size < KEEP) { end(file); return; } /* as the server would take it: no second JPEG pass for nothing */
      c.width = Math.max(1, Math.round(img.naturalWidth * k)); c.height = Math.max(1, Math.round(img.naturalHeight * k));
      g = c.getContext('2d');
      g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); /* (a PNG with a see-through part would turn black in a JPEG) */
      g.imageSmoothingQuality = 'high';
      g.drawImage(img, 0, 0, c.width, c.height);
      c.toBlob(function (b) { end(b && b.type === 'image/jpeg' && b.size < file.size ? b : file); }, 'image/jpeg', 0.85);
    };
    reader.readAsDataURL(file);
  }

  function show(note, text, tone) {
    if (!note) return;
    note.textContent = '';
    if (text && (tone === 'ok' || tone === 'warn') && note.closest('.fuel-scan')) { /* a result in the strip above the buttons: a round symbol, then the words (the paths are those of check-circle and alert in icons.py) */
      var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), path = document.createElementNS('http://www.w3.org/2000/svg', 'path'), span = document.createElement('span');
      svg.setAttribute('class', 'ico'); svg.setAttribute('width', '20'); svg.setAttribute('height', '20'); svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('fill', 'currentColor'); svg.setAttribute('aria-hidden', 'true');
      path.setAttribute('d', tone === 'ok' ? 'M12 2C6.5 2 2 6.5 2 12S6.5 22 12 22 22 17.5 22 12 17.5 2 12 2M10 17L5 12L6.41 10.59L10 14.17L17.59 6.58L19 8L10 17Z' : 'M13 14H11V10H13M13 18H11V16H13M1 21H23L12 2L1 21Z');
      svg.appendChild(path); span.textContent = text; note.appendChild(svg); note.appendChild(span);
    } else note.textContent = text || '';
    note.hidden = !text;
    note.className = 'hint scan-note' + (tone ? ' ' + tone : '');
  }

  /* The fuel receipt runs as a short job (receipt_web.py): the photo goes with the percent reported (static/scanup.js), the answer of the POST is a job number and the
     page asks for it - the fields arrive while the rest is still read (date, amount, price, total, station: provisional, marked, replaced by the final reading)
     and what the person types meanwhile is never overwritten. */
  var TICK = 700, GIVE_UP = 300000; /* ms between two questions; the page stops asking after five minutes (the server forgets a job after ten) */

  function put(form, d, mem, final) { /* the fields of a (partial) reading into the form; mem: {before, placed} of THIS scan; returns how many fields it filled */
    var hits = 0;
    FIELDS.forEach(function (name) {
      var el = form.elements[name], v = d[name];
      if (!el || !v) return;
      if (Object.prototype.hasOwnProperty.call(mem.placed, name)) { if (el.value !== mem.placed[name]) return; } /* the person changed what the scan wrote: theirs stays */
      else {
        if (el.value !== mem.before[name]) return; /* typed while the scan runs: theirs stays */
        if ((name === 'notes' || name === 'odometer_km') && el.value) return; /* never overwrite what somebody typed - or what the car's own reading gave */
      }
      if (el.value !== v) el.value = v;
      mem.placed[name] = v;
      el.classList.add('scan-hit');
      el.addEventListener('input', function () { el.classList.remove('scan-hit'); }, { once: true });
      hits++;
    });
    return hits;
  }

  function finish(d, form, note, t, mem) { /* the final answer: the words under the fields */
    var hits = put(form, d, mem, true);
    if (!hits && !Object.keys(mem.placed).length) { show(note, t('none'), 'warn'); return; }
    var sure = d.checked && !(d.derived && d.derived.length), station = form.elements.station && d.station_ok === false && t('station'); /* a station that was only half read: the person completes it */
    show(note, t('ok') + ' ' + (d.amount && d.price_per_unit && d.price_total ? (d.derived && d.derived.length ? (t('derived_' + d.derived[0]) || t('derived')) : (d.checked ? t('fit') : t('nofit'))) : '') + (station ? ' ' + station : ''), sure && !station ? 'ok' : 'warn');
  }

  function job(input, root, form, note, buttons, t, file) {
    var url = root.getAttribute('data-scanjob'), parts = url.split('?'), prog = (input.parentNode && input.parentNode.querySelector('[data-scan-prog]')) || root.querySelector('[data-scan-prog]') || form.querySelector('[data-scan-prog]');
    var me = { stopped: false, sending: null, timer: 0, blob: null }, mem = { before: {}, placed: {} }, bar = window.CAScan.bar(prog, t, { cancel: stop, retry: function () { upload(me.blob); } });
    FIELDS.forEach(function (name) { if (form.elements[name]) mem.before[name] = form.elements[name].value; });
    function busy(on) { buttons.forEach(function (b) { b.disabled = on; }); }
    function over() { me.stopped = true; busy(false); input.value = ''; if (prog.getAttribute('data-seen') && /done$/.test(prog.getAttribute('data-seen'))) setTimeout(bar.hide, 1200); else bar.hide(); }
    function stop() { me.stopped = true; clearTimeout(me.timer); if (me.sending) me.sending.abort(); busy(false); input.value = ''; bar.hide(); show(note, t('p_cancelled'), ''); }
    function follow(id, began, fails) {
      me.timer = setTimeout(function () {
        if (me.stopped) return;
        fetch(parts[0] + '/' + encodeURIComponent(id), { credentials: 'same-origin', cache: 'no-store' })
          .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
          .then(function (d) {
            if (me.stopped) return;
            if (d.phase === 'done') { bar.phase('done'); finish(d.result || {}, form, note, t, mem); over(); return; }
            if (d.phase === 'error') { show(note, t('err'), 'warn'); over(); return; }
            bar.phase(d.phase === 'checking' ? 'checking' : 'reading', { secs: d.elapsed, found: (d.found || []).length, readings: d.readings });
            if (d.result) put(form, d.result, mem, false);
            if (Date.now() - began > GIVE_UP) { show(note, t('err'), 'warn'); over(); return; }
            follow(id, began, 0);
          })
          .catch(function () {
            if (me.stopped) return;
            if (fails >= 3 || Date.now() - began > GIVE_UP) { show(note, t('err'), 'warn'); over(); return; } /* a network that hiccups is asked again, three times */
            follow(id, began, fails + 1);
          });
      }, TICK);
    }
    function upload(blob) { /* a dropped connection offers another try with the same photo */
      me.blob = blob; me.stopped = false;
      bar.phase('upload', { sent: 0, total: blob.size });
      me.sending = window.CAScan.send(url, blob, { 'Content-Type': blob.type || 'application/octet-stream' }, {
        progress: function (sent, total) { if (!me.stopped) bar.phase('upload', { sent: sent, total: total }); },
        done: function (text) {
          var d; try { d = JSON.parse(text); } catch (x) { d = null; }
          if (me.stopped) return;
          if (!d || !d.id) { show(note, t('err'), 'warn'); over(); return; }
          bar.phase('reading', { secs: 0 });
          follow(d.id, Date.now(), 0);
        },
        fail: function (kind) {
          if (me.stopped) return;
          if (kind === 'network') { me.stopped = true; bar.interrupted(); return; } /* the buttons stay locked: Try again or Cancel */
          show(note, t('err'), 'warn'); over();
        }
      });
    }
    show(note, '', '');
    busy(true);
    bar.reset();
    bar.phase('prepare');
    shrink(file, function (blob) { if (!me.stopped) upload(blob); });
  }

  document.addEventListener('change', function (e) {
    var input = e.target;
    if (!input || !input.matches || !input.matches('[data-scan-file]') || !input.files || !input.files[0]) return;
    var root = input.closest('[data-scan]'), form = input.form || input.closest('form'), file = input.files[0]; /* (input.form: the form of a field that lies outside of it - form="...") */
    if (!root || !form) return;
    var note = (input.parentNode && input.parentNode.querySelector('[data-scan-note]')) || root.querySelector('[data-scan-note]') || form.querySelector('[data-scan-note]');
    var buttons = Array.prototype.slice.call(form.querySelectorAll('[data-scan-btn]')).concat(Array.prototype.slice.call(root.querySelectorAll('[data-scan-btn]')));
    function t(k) { return root.getAttribute('data-t-' + k) || ''; }
    function busy(on) { buttons.forEach(function (b) { b.disabled = on; }); }
    if (root.hasAttribute('data-scanjob') && window.CAScan && ((input.parentNode && input.parentNode.querySelector('[data-scan-prog]')) || root.querySelector('[data-scan-prog]') || form.querySelector('[data-scan-prog]'))) {
      job(input, root, form, note, buttons, t, file);
      return;
    }
    show(note, t('busy'), 'busy');
    busy(true);
    shrink(file, function (blob) {
      fetch(root.getAttribute('data-scan'), { method: 'POST', body: blob, headers: { 'Content-Type': blob.type || 'application/octet-stream' }, credentials: 'same-origin' })
        .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
        .then(function (d) {
          var hits = 0;
          FIELDS.forEach(function (name) {
            var el = form.elements[name], v = d[name];
            if (!el || !v) return;
            if ((name === 'notes' || name === 'odometer_km') && el.value) return; /* never overwrite what somebody typed - or what the car's own reading gave */
            el.value = v;
            el.classList.add('scan-hit');
            el.addEventListener('input', function () { el.classList.remove('scan-hit'); }, { once: true });
            hits++;
          });
          if (!hits) { show(note, t('none'), 'warn'); return; }
          if ('plausible' in d) { /* the odometer: always to be checked; a warning when it is below the last reading or far above it */
            show(note, d.plausible ? t('ok') : t('odd').replace('{n}', d.last === null ? '' : String(d.last)), d.plausible ? 'ok' : 'warn');
            return;
          }
          var sure = d.checked && !(d.derived && d.derived.length), station = form.elements.station && d.station_ok === false && t('station'); /* a station that was only half read: the person completes it */
          show(note, t('ok') + ' ' + (d.amount && d.price_per_unit && d.price_total ? (d.derived && d.derived.length ? (t('derived_' + d.derived[0]) || t('derived')) : (d.checked ? t('fit') : t('nofit'))) : '') + (station ? ' ' + station : ''), sure && !station ? 'ok' : 'warn');
        })
        .catch(function () { show(note, t('err'), 'warn'); })
        .then(function () { busy(false); input.value = ''; });
    });
  });

  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest && e.target.closest('[data-scan-btn]');
    if (!b) return;
    var kind = b.getAttribute('data-scan-btn'), scope = b.parentNode;
    var f = (kind && scope && scope.querySelector('[data-scan-file="' + kind + '"]')) || (scope && scope.querySelector('[data-scan-file]')) || (b.closest('[data-scan]') && b.closest('[data-scan]').querySelector('[data-scan-file]'));
    if (f) f.click();
  });
})();
