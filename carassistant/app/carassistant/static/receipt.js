/* Receipt and odometer photos: a photo or a file fills in the form it was chosen in (the server reads it, see receipt.py / odometer_scan.py). Nothing is saved
   before the person presses save.
   - A form of a refuel has two buttons: [data-scan-btn="camera"] (the camera at once) and [data-scan-btn="file"] (a photo from the library or a PDF), each with
     its hidden input [data-scan-file="camera|file"] beside it. The address and the words come from the nearest ancestor with [data-scan].
   - The odometer box has one button [data-scan-btn] and one input [data-scan-file] (the phone offers camera or library). */
(function () {
  var FIELDS = ['date', 'amount', 'price_per_unit', 'price_total', 'station', 'notes', 'odometer', 'odometer_km', 'fuel_kind'];

  /* A picture longer than 1700 px goes as a JPEG of 1600 px (receipt.clean brings every photo to 2000 px anyway unless it is within 0.7 ... 1.3 times of that; a receipt or a counter is read well from 1600 px: ~0.5 MB instead of 3-5 MB from a phone camera); one that is smaller already stays as it is.
     A page of an invoice or policy is read from 3000 px (static/invoiceup.js; measured: 2400 px or less lost a premium and a sender here and there). */
  var SHRINK = { side: 1600, above: 1700, keep: 700 * 1024 };
  function shrink(file, done) { if (window.CAScan) window.CAScan.shrink(file, done, SHRINK); else done(file); }

  function show(note, text, tone) { window.CAScan.note(note, text, tone); } /* (the words under or instead of the bar: static/scanup.js) */

  /* The fuel receipt and the odometer run as a short job (receipt_web.py): the photo goes with the percent reported and is followed to its end by static/scanup.js
     (CAScan.run, the bar). The answer of the POST is a job number and the page asks for it - the fields of a receipt arrive while the rest is still read (date, amount,
     price, total, station: provisional, marked, replaced by the final reading) and what the person types meanwhile is never overwritten. */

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
    if ('plausible' in d) { show(note, d.plausible ? t('ok') : t('odd').replace('{n}', d.last === null ? '' : String(d.last)), d.plausible ? 'ok' : 'warn'); return; } /* the odometer: always to be checked; a warning when it is below the last reading or far above it */
    var sure = d.checked && !(d.derived && d.derived.length), station = form.elements.station && d.station_ok === false && t('station'); /* a station that was only half read: the person completes it */
    show(note, t('ok') + ' ' + (d.amount && d.price_per_unit && d.price_total ? (d.derived && d.derived.length ? (t('derived_' + d.derived[0]) || t('derived')) : (d.checked ? t('fit') : t('nofit'))) : '') + (station ? ' ' + station : ''), sure && !station ? 'ok' : 'warn');
  }

  function job(input, root, form, note, buttons, t, file) {
    var prog = (input.parentNode && input.parentNode.querySelector('[data-scan-prog]')) || root.querySelector('[data-scan-prog]') || form.querySelector('[data-scan-prog]'),
        mem = { before: {}, placed: {} }, strip = !!note.closest('.fuel-scan');
    FIELDS.forEach(function (name) { if (form.elements[name]) mem.before[name] = form.elements[name].value; });
    function busy(on) { buttons.forEach(function (b) { b.disabled = on; }); }
    show(note, '', '');
    busy(true);
    window.CAScan.run(file, {
      url: root.getAttribute('data-scanjob'), prog: prog, t: t, shrink: SHRINK,
      partial: function (d) { if (d.result) put(form, d.result, mem, false); },
      done: function (d) { finish(d.result || {}, form, note, t, mem); },
      settle: strip ? 0 : 600, keep: strip ? 1200 : 0, /* (a result in the strip stands under the bar; the note of an odometer takes the place of it) */
      fail: function () { show(note, t('err'), 'warn'); },
      cancelled: function () { show(note, t('p_cancelled'), ''); },
      end: function () { busy(false); input.value = ''; }
    });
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
