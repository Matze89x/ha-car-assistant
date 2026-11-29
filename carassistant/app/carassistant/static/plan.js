/* The plan page of a reminder (docs/integrations.md, "Reminders and plans"): the stops of the round as tiles - tap one to make it the next refuel (the page
   asks first, that is the confirmation of app.js) - and the editor for the stops and the additives. All of it is one normal form: "Save" sends the stops as
   "0,1,0,2" (0 = a plain refuel, 1... = that additive) and the additives as cn1.. / ca1.. / cu1..; the server cleans what it gets.
   The wrapper: [data-plan] (data-max = the most stops, data-rows-max = the most additives; it gets .is-editing while the plan is made) around the form
   [data-plan-form] with its three windows - the stops [data-track], the additives [data-addrows], the reminder - and the bar. */
(function () {
  var root = document.querySelector('[data-plan]');
  if (!root) return;
  var track = root.querySelector('[data-track]'), rows = root.querySelector('[data-addrows]'), stops = root.querySelector('[data-stops]');
  var addStop = root.querySelector('[data-add-stop-li]'), addRow = root.querySelector('[data-add-row]');
  var max = parseInt(root.getAttribute('data-max'), 10) || 12, rowsMax = parseInt(root.getAttribute('data-rows-max'), 10) || 4;

  function tiles() { return Array.prototype.slice.call(track.querySelectorAll('.pl-tile')); }
  function rowList() { return Array.prototype.slice.call(rows.querySelectorAll('.pl-addrow')); }
  function shown() { return rowList().filter(function (r) { return !r.hidden; }); }
  function pick(li) { return li.querySelector('select[data-stop]'); }
  function say(key, n) { return (root.getAttribute('data-t-' + key) || '').replace('{n}', String(n)); }

  function numberTiles() { /* the numbers in front of the tiles, and the words a screen reader says */
    tiles().forEach(function (li, i) {
      Array.prototype.forEach.call(li.querySelectorAll('.pl-n'), function (b) { b.textContent = String(i + 1); });
      var sel = pick(li), rm = li.querySelector('[data-remove-stop]');
      if (sel) sel.setAttribute('aria-label', say('choose', i + 1));
      if (rm) rm.setAttribute('aria-label', say('remove', i + 1));
    });
    addStop.hidden = tiles().length >= max;
  }

  function nameOf(row) {
    var field = row.querySelector('[data-name]');
    return field.value.trim() || field.getAttribute('placeholder');
  }

  function syncOptions() { /* what a stop can be follows the additives: the name that is typed, and only the rows that are there */
    var list = rowList();
    tiles().forEach(function (li) {
      var sel = pick(li);
      if (!sel) return;
      Array.prototype.forEach.call(sel.options, function (o) {
        var slot = parseInt(o.getAttribute('data-slot'), 10);
        if (!slot) return;
        var row = list[slot - 1], on = !!row && !row.hidden;
        o.hidden = !on; o.disabled = !on;
        if (row) o.textContent = nameOf(row);
      });
      if (sel.selectedOptions[0] && sel.selectedOptions[0].disabled) sel.value = '0';
    });
    addRow.hidden = shown().length >= rowsMax;
  }

  function newTile() {
    var proto = track.querySelector('.pl-tile .pl-ed'), li = document.createElement('li');
    li.className = 'pl-tile';
    var ed = proto.cloneNode(true);
    pick(ed).value = '0';
    li.appendChild(ed);
    return li;
  }

  function removeRow(index) { /* additive number ``index`` (1...) is gone: the ones behind move up, a stop that used it becomes a plain refuel, later ones get their new number */
    var list = shown(), last = list[list.length - 1];
    for (var i = index; i < list.length; i++) {
      var from = list[i], to = list[i - 1];
      to.querySelector('[data-name]').value = from.querySelector('[data-name]').value;
      to.querySelector('[data-amount]').value = from.querySelector('[data-amount]').value;
      to.querySelector('select').value = from.querySelector('select').value;
    }
    last.querySelector('[data-name]').value = ''; last.querySelector('[data-amount]').value = ''; last.querySelector('select').value = 'ml';
    last.hidden = true;
    tiles().forEach(function (li) {
      var sel = pick(li), v = sel ? parseInt(sel.value, 10) : 0;
      if (!v) return;
      if (v === index) { sel.value = '0'; } else if (v > index) { sel.value = String(v - 1); }
    });
    syncOptions();
  }

  root.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target : null;
    if (!t) return;
    if (t.closest('[data-plan-edit]')) { root.classList.add('is-editing'); return; }
    if (t.closest('[data-plan-cancel]')) { window.location.assign(window.location.pathname); return; }
    if (t.closest('[data-add-stop]')) {
      if (tiles().length < max) { track.insertBefore(newTile(), addStop); numberTiles(); syncOptions(); }
      return;
    }
    var rmStop = t.closest('[data-remove-stop]');
    if (rmStop) {
      if (tiles().length > 1) { rmStop.closest('.pl-tile').remove(); numberTiles(); }
      return;
    }
    if (t.closest('[data-add-row]')) {
      var next = rowList().filter(function (r) { return r.hidden; })[0];
      if (next) { next.hidden = false; syncOptions(); next.querySelector('[data-name]').focus(); }
      return;
    }
    var rmRow = t.closest('[data-remove-row]');
    if (rmRow) { removeRow(rowList().indexOf(rmRow.closest('.pl-addrow')) + 1); }
  });

  root.addEventListener('input', function (e) { if (e.target && e.target.matches && e.target.matches('[data-name]')) syncOptions(); });

  root.querySelector('[data-plan-form]').addEventListener('submit', function () {
    stops.value = tiles().map(function (li) { var sel = pick(li); return sel ? sel.value : '0'; }).join(',');
  });

  numberTiles();
  syncOptions();
})();
