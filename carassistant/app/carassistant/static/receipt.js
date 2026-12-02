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
  var SIDE = 2000, ABOVE = 2600, KEEP = 8 * 1024 * 1024; /* (a picture within the limits is only made smaller when it comes near what the server takes: 12 MB) */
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
      c.toBlob(function (b) { end(b && b.type === 'image/jpeg' && b.size < file.size ? b : file); }, 'image/jpeg', 0.88);
    };
    reader.readAsDataURL(file);
  }

  function show(note, text, tone) {
    if (!note) return;
    note.textContent = text || '';
    note.hidden = !text;
    note.className = 'hint scan-note' + (tone ? ' ' + tone : '');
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
