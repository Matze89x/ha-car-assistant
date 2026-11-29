/* The plan page of a reminder (docs/integrations.md, "Reminders and plans"): three windows - the additives, the stops of the round (tiles; tap one to make it the next
   refuel - the page asks first, that is the confirmation of app.js), the reminder. Each window has its own Edit and its own Save: Edit turns the window into
   its editor (.is-editing), Save sends only that window (``part`` = adds / stops / rem), Cancel reads the page again. The stops go as "0,1,0,2" (0 = a plain
   refuel, 1... = that additive), the additives as cn1.. / ca1.. / cu1..; the server cleans what it gets.
   The wrapper [data-plan] (data-max = the most stops, data-rows-max = the most additives, data-saved-stops = the stops as they are saved) holds the windows
   [data-win="adds|stops|rem"], the stops [data-track], the additives [data-addrows]. */
(function () {
  var root = document.querySelector('[data-plan]');
  if (!root) return;
  var track = root.querySelector('[data-track]'), rows = root.querySelector('[data-addrows]'), stops = root.querySelector('[data-stops]');
  var addStop = root.querySelector('[data-add-stop-li]'), addRow = root.querySelector('[data-add-row]'), addsStops = root.querySelector('[data-adds-stops]');
  var max = parseInt(root.getAttribute('data-max'), 10) || 12, rowsMax = parseInt(root.getAttribute('data-rows-max'), 10) || 4;
  var removed = []; /* the additives taken away in this edit, in order: the saved stops follow them */

  function tiles() { return Array.prototype.slice.call(track.querySelectorAll('.pl-tile')); }
  function rowList() { return Array.prototype.slice.call(rows.querySelectorAll('.pl-addrow')); }
  function shown() { return rowList().filter(function (r) { return !r.hidden; }); }
  function pick(li) { return li.querySelector('select[data-stop]'); }
  function say(key, n) { return (root.getAttribute('data-t-' + key) || '').replace('{n}', String(n)); }

  function numberTiles() { /* the numbers in front of the tiles, the words a screen reader says, and the position that is "next" (it stays on its number) */
    var cur = parseInt(root.getAttribute('data-current'), 10);
    if (isNaN(cur)) cur = -1;
    tiles().forEach(function (li, i) {
      Array.prototype.forEach.call(li.querySelectorAll('.pl-n'), function (b) { b.textContent = String(i + 1); });
      var sel = pick(li), rm = li.querySelector('[data-remove-stop]'), grip = li.querySelector('[data-grip]');
      if (sel) sel.setAttribute('aria-label', say('choose', i + 1));
      if (rm) rm.setAttribute('aria-label', say('remove', i + 1));
      if (grip) grip.setAttribute('aria-label', say('move', i + 1));
      li.classList.toggle('on', i === cur);
      li.classList.toggle('past', i < cur);
    });
    addStop.hidden = tiles().length >= max;
  }

  /* The numbers are the handles: grab one (mouse or finger) and the stop moves in the round - the tile follows the pointer, a bar shows where it will land, and
     it is put there when it is let go (the tile is not moved in the page while it is held: a finger would lose it). The arrow keys do it one step at a time.
     The position that is "next" stays on its number (numberTiles marks it again). */
  var drag = null;
  function marker() {
    if (!drag.bar) { drag.bar = document.createElement('span'); drag.bar.className = 'pl-drop'; drag.bar.setAttribute('aria-hidden', 'true'); track.appendChild(drag.bar); }
    return drag.bar;
  }
  function overTile() { /* the tile under the pointer (not the one that is held), else the nearest one */
    var hit = document.elementsFromPoint(drag.x, drag.y), found = null, i;
    for (i = 0; i < hit.length && !found; i++) {
      var t = hit[i].closest && hit[i].closest('.pl-tile');
      if (t && t !== drag.li && track.contains(t)) found = t;
    }
    if (found) return found;
    var best = Infinity;
    tiles().forEach(function (t) {
      if (t === drag.li) return;
      var r = t.getBoundingClientRect(), d = Math.hypot(drag.x - (r.left + r.width / 2), drag.y - (r.top + r.height / 2));
      if (d < best) { best = d; found = t; }
    });
    return found;
  }
  function aim() { /* where the held tile would land: in front of ``drag.ref`` (null = at the end), with the bar drawn there */
    var target = overTile();
    if (!target) return;
    var tr = target.getBoundingClientRect(), mine = drag.li.getBoundingClientRect(), box = track.getBoundingClientRect();
    var sameRow = Math.abs(tr.top - mine.top) < tr.height / 2;  /* tiles side by side: left or right half; one under the other: upper or lower half */
    var after = sameRow ? drag.x > tr.left + tr.width / 2 : drag.y > tr.top + tr.height / 2;
    drag.ref = after ? target.nextElementSibling : target;
    var bar = marker(), size = 3, gap = 4;
    if (sameRow) {
      bar.style.width = size + 'px'; bar.style.height = tr.height + 'px';
      bar.style.left = (tr.left - box.left + (after ? tr.width + gap / 2 : -gap / 2 - size) + track.scrollLeft) + 'px'; bar.style.top = (tr.top - box.top) + 'px';
    } else {
      bar.style.height = size + 'px'; bar.style.width = tr.width + 'px';
      bar.style.left = (tr.left - box.left + track.scrollLeft) + 'px'; bar.style.top = (tr.top - box.top + (after ? tr.height + gap / 2 : -gap / 2 - size)) + 'px';
    }
  }
  function chase() { /* the held tile goes with the pointer; the page scrolls when the pointer is near its top or bottom edge */
    if (!drag) return;
    var edge = 70, step = drag.y < edge ? -14 : (drag.y > window.innerHeight - edge ? 14 : 0);
    if (step) window.scrollBy(0, step);
    drag.li.style.transform = 'translate(' + (drag.x - drag.x0) + 'px,' + (drag.y + window.scrollY - drag.y0) + 'px)';
    aim();
    drag.frame = window.requestAnimationFrame(chase);
  }
  function drop(e) {
    if (!drag || (e && e.pointerId !== drag.id)) return;
    var li = drag.li;
    window.cancelAnimationFrame(drag.frame);
    if (e && e.type === 'pointerup' && drag.ref !== undefined && drag.ref !== li && drag.ref !== li.nextElementSibling) track.insertBefore(li, drag.ref || addStop);
    if (drag.bar) drag.bar.remove();
    li.style.transform = ''; li.classList.remove('is-dragging'); document.body.classList.remove('is-sorting');
    window.removeEventListener('pointermove', hold); window.removeEventListener('pointerup', drop); window.removeEventListener('pointercancel', drop);
    var grip = li.querySelector('[data-grip]');
    drag = null;
    numberTiles(); syncOptions();
    if (grip) grip.focus({ preventScroll: true });
  }
  function hold(e) { if (drag && e.pointerId === drag.id) { drag.x = e.clientX; drag.y = e.clientY; } }
  track.addEventListener('pointerdown', function (e) {
    var grip = e.target.closest && e.target.closest('[data-grip]');
    if (!grip || drag || (e.pointerType === 'mouse' && e.button !== 0)) return;
    var li = grip.closest('.pl-tile');
    drag = { li: li, id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY + window.scrollY, ref: undefined, bar: null, frame: 0 };
    li.classList.add('is-dragging'); document.body.classList.add('is-sorting');
    window.addEventListener('pointermove', hold); window.addEventListener('pointerup', drop); window.addEventListener('pointercancel', drop);
    e.preventDefault();
    chase();
  });
  track.addEventListener('keydown', function (e) { /* the arrow keys on a number: one place earlier / later */
    var grip = e.target.closest && e.target.closest('[data-grip]');
    if (!grip) return;
    var back = e.key === 'ArrowUp' || e.key === 'ArrowLeft', forth = e.key === 'ArrowDown' || e.key === 'ArrowRight';
    if (!back && !forth) return;
    e.preventDefault();
    var li = grip.closest('.pl-tile'), all = tiles(), at = all.indexOf(li), to = all[at + (back ? -1 : 1)];
    if (!to) return;
    track.insertBefore(li, back ? to : to.nextElementSibling);
    numberTiles(); syncOptions();
    grip.focus({ preventScroll: true });
  });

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

  function follow(v, index) { return v === index ? 0 : (v > index ? v - 1 : v); } /* a stop that used the additive taken away becomes a plain refuel, later ones get their new number */

  function removeRow(index) { /* additive number ``index`` (1...) is gone: the ones behind move up */
    var list = shown(), last = list[list.length - 1];
    for (var i = index; i < list.length; i++) {
      var from = list[i], to = list[i - 1];
      to.querySelector('[data-name]').value = from.querySelector('[data-name]').value;
      to.querySelector('[data-amount]').value = from.querySelector('[data-amount]').value;
      to.querySelector('select').value = from.querySelector('select').value;
    }
    last.querySelector('[data-name]').value = ''; last.querySelector('[data-amount]').value = ''; last.querySelector('select').value = 'ml';
    last.hidden = true;
    removed.push(index);
    tiles().forEach(function (li) {
      var sel = pick(li), v = sel ? parseInt(sel.value, 10) : 0;
      if (v) sel.value = String(follow(v, index));
    });
    syncOptions();
  }

  root.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target : null;
    if (!t) return;
    var edit = t.closest('[data-win-edit]');
    if (edit) { edit.closest('[data-win]').classList.add('is-editing'); root.classList.add('is-busy'); return; } /* (the others wait: one window is made at a time) */
    if (t.closest('[data-win-cancel]')) { window.location.assign(window.location.pathname); return; }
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

  root.addEventListener('submit', function (e) {
    var form = e.target;
    if (form.querySelector('[data-stops]')) { /* the stops window: the stops as they are chosen */
      stops.value = tiles().map(function (li) { var sel = pick(li); return sel ? sel.value : '0'; }).join(',');
    }
    if (form.querySelector('[data-adds-stops]')) { /* the additives window: the stops AS SAVED, following the additives taken away (they are not saved here) */
      addsStops.value = (root.getAttribute('data-saved-stops') || '').split(',').map(function (x) {
        var v = parseInt(x, 10) || 0;
        removed.forEach(function (index) { if (v) v = follow(v, index); });
        return String(v);
      }).join(',');
    }
  });

  function showNext() { /* a long round scrolls: the next stop is brought into view */
    var on = track.querySelector('.pl-tile.on');
    if (on && track.scrollWidth > track.clientWidth + 1) track.scrollLeft = Math.max(0, on.offsetLeft - (track.clientWidth - on.offsetWidth) / 2);
  }

  numberTiles();
  syncOptions();
  showNext();
  window.addEventListener('load', showNext);
})();
