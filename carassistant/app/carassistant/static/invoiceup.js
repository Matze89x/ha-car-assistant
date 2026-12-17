/* The upload of invoices, policies and other papers (the window templates/_invoice_up.html): every file goes as a job with the bar of static/scanup.js - made smaller
   (a page is read from 3000 px; PDFs go as they are), sent with the real percent, read on the server (invoice_web.py) - and the page of the result opens when it is done.
   Several files follow one after the other (the bar starts again for each, the note says which one). A file that is too big for a raw body, or a browser without
   the scripts, uses the form of the window as before. */
(function () {
  var dlg = document.getElementById('invdlg'), SHRINK = { side: 3000, above: 3200, keep: 1536 * 1024 }, MAX = 15 * 1024 * 1024, MORE = 10;
  if (!dlg || !window.CAScan) return;
  var root = dlg.querySelector('[data-invscan]'), prog = dlg.querySelector('[data-scan-prog]'), note = dlg.querySelector('[data-scan-note]'), buttons = dlg.querySelectorAll('.fuel-scan label.button');
  function t(k) { return root.getAttribute('data-t-' + k) || ''; }
  function busy(on) { Array.prototype.forEach.call(buttons, function (b) { var i = b.querySelector('input'); b.classList.toggle('busy', on); i.disabled = on; if (!on) i.value = ''; }); }
  function go(files, i, failed, last) { /* file i of the list; last: the page of the paper read before */
    var file = files[i], one = files.length === 1;
    function next(ok, to) { if (i + 1 < files.length) go(files, i + 1, failed + (ok ? 0 : 1), ok ? to : last); else leave(failed + (ok ? 0 : 1), ok ? to : last, one); }
    if (!one) window.CAScan.note(note, t('file_n').replace('{n}', String(i + 1)).replace('{total}', String(files.length)), '');
    window.CAScan.run(file, {
      url: root.getAttribute('data-invscan'), headers: { 'X-File-Name': encodeURIComponent(file.name) }, prog: prog, t: t, shrink: SHRINK,
      done: function (d) { next(true, (d.result || {}).go); },
      settle: i + 1 < files.length ? 0 : 500, keep: 0, /* (the last one shows its full bar for a moment before the page opens) */
      fail: function () { if (one) window.CAScan.note(note, t('inv_err'), 'warn'); else next(false); },
      cancelled: function () { window.CAScan.note(note, t('p_cancelled'), ''); },
      end: function () { if (one || i + 1 === files.length) busy(false); }
    });
  }
  function leave(failed, last, one) {
    if (one) { if (last) { window.CAScan.note(note, t('inv_ok'), 'ok'); setTimeout(function () { window.location.href = last; }, 700); } return; } /* (the calm tile stands for a moment, then the page of the result opens) */
    window.location.href = root.getAttribute('data-invmany') + (failed ? 'inv_some' : 'inv_many');
  }
  dlg.addEventListener('change', function (e) { /* (before the handler of the page that sends the form: the files go as jobs instead) */
    var input = e.target, files;
    if (!input || !input.matches || !input.matches('input[type=file][data-send]') || !input.files || !input.files.length) return;
    files = Array.prototype.slice.call(input.files, 0, MORE);
    if (files.some(function (f) { return f.size > MAX; })) return; /* too big for a raw body: the form of the window takes it */
    e.stopPropagation();
    window.CAScan.note(note, '', '');
    busy(true);
    go(files, 0, 0, '');
  });
})();
