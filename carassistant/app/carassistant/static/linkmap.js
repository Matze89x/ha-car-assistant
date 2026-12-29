/* The connection map (Plugins -> Connections): the plugins on the left, the Plugin API in the middle, the integrations on the right, one line per
   plugin and area. Signals are loaded only when somebody opens one. Everything that comes from a plugin (names, values) is put in with textContent,
   never as HTML. Light on purpose: no timers except one refresh every 20 seconds while the page is in front, no animation loop. */
(function () {
  var root = document.getElementById('lm');
  if (!root) return;
  var board = document.getElementById('lm-board'), svg = document.getElementById('lm-wires'), detail = document.getElementById('lm-detail');
  var rowsBox = document.getElementById('lm-rows'), moreBtn = document.getElementById('lm-more'), emptyBox = document.getElementById('lm-empty');
  var base = root.getAttribute('data-base'), canRaw = root.getAttribute('data-raw') === '1', edges = [];
  try { edges = JSON.parse(root.getAttribute('data-edges') || '[]'); } catch (e) { edges = []; }
  function t(k) { return root.getAttribute('data-t-' + k) || ''; }
  function fmt(s, o) { return s.replace(/\{(\w+)\}/g, function (m, k) { return o[k] !== undefined ? o[k] : m; }); }
  var tint = {}, NS = 'http://www.w3.org/2000/svg';
  Array.prototype.forEach.call(root.querySelectorAll('.lm-plugin'), function (n) { tint[n.getAttribute('data-id')] = n.getAttribute('data-tint'); });
  var sel = { plugin: '', area: '' };

  /* ---- the lines: one per plugin, area and direction, drawn from the middle of a card to the middle of the other */
  function narrow() { return window.matchMedia && window.matchMedia('(max-width: 860px)').matches; }
  function el(name, attrs) { var n = document.createElementNS(NS, name); for (var k in attrs) { n.setAttribute(k, attrs[k]); } return n; }
  function draw() {
    while (svg.firstChild) { svg.removeChild(svg.firstChild); }
    if (narrow()) { return; }
    var b = board.getBoundingClientRect(), pos = {};
    Array.prototype.forEach.call(board.querySelectorAll('.lm-node'), function (n) { /* read everything first, write after */
      var r = n.getBoundingClientRect();
      pos[n.getAttribute('data-kind') + ':' + n.getAttribute('data-id')] = { l: r.left - b.left, r: r.right - b.left, y: r.top - b.top + r.height / 2 };
    });
    svg.setAttribute('width', b.width); svg.setAttribute('height', b.height); svg.setAttribute('viewBox', '0 0 ' + b.width + ' ' + b.height);
    var defs = el('defs', {});
    for (var i = 1; i <= 7; i++) {
      var m = el('marker', { id: 'lm-m' + i, viewBox: '0 0 10 10', refX: '8', refY: '5', markerWidth: '7', markerHeight: '7', orient: 'auto-start-reverse' });
      m.appendChild(el('path', { d: 'M1 1L9 5L1 9z', fill: 'var(--chip-' + i + ')' })); defs.appendChild(m);
    }
    svg.appendChild(defs);
    edges.forEach(function (e, idx) {
      var p = pos['p:' + e.plugin], a = pos['a:' + e.area];
      if (!p || !a) return;
      var off = e.dir === 'get' ? 6 : -6, x1 = p.r, y1 = p.y + off, x2 = a.l, y2 = a.y + off, dx = Math.max(50, (x2 - x1) * 0.5);
      var d = 'M' + x1 + ' ' + y1 + ' C' + (x1 + dx) + ' ' + y1 + ' ' + (x2 - dx) + ' ' + y2 + ' ' + x2 + ' ' + y2;
      var cls = 'w t' + (tint[e.plugin] || 1) + ' ' + e.state + ' ' + e.dir;
      var path = el('path', { d: d, 'class': cls, 'data-plugin': e.plugin, 'data-area': e.area, 'data-i': idx });
      path.setAttribute(e.dir === 'get' ? 'marker-start' : 'marker-end', 'url(#lm-m' + (tint[e.plugin] || 1) + ')');
      var hit = el('path', { d: d, 'class': 'hit', 'data-plugin': e.plugin, 'data-area': e.area });
      svg.appendChild(path); svg.appendChild(hit);
    });
    paintSelection();
  }

  /* ---- what is related to the selection */
  function related() {
    var rp = {}, ra = {};
    edges.forEach(function (e) {
      if ((sel.plugin && e.plugin === sel.plugin && (!sel.area || e.area === sel.area)) || (sel.area && e.area === sel.area && (!sel.plugin || e.plugin === sel.plugin))) {
        rp[e.plugin] = 1; ra[e.area] = 1;
      }
    });
    return { p: rp, a: ra };
  }
  function paintSelection() {
    var any = !!(sel.plugin || sel.area), r = related();
    board.classList.toggle('has-sel', any);
    Array.prototype.forEach.call(board.querySelectorAll('.lm-node'), function (n) {
      var k = n.getAttribute('data-kind'), id = n.getAttribute('data-id');
      var on = any && ((k === 'p' && (id === sel.plugin || r.p[id])) || (k === 'a' && (id === sel.area || r.a[id])));
      n.classList.toggle('sel', on); n.setAttribute('aria-pressed', (k === 'p' && id === sel.plugin) || (k === 'a' && id === sel.area) ? 'true' : 'false');
    });
    Array.prototype.forEach.call(board.querySelectorAll('.lm-tile[data-area]'), function (n) {
      var on = sel.plugin === n.getAttribute('data-plugin') && sel.area === n.getAttribute('data-area');
      n.classList.toggle('sel', on); n.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    Array.prototype.forEach.call(svg.querySelectorAll('path.w'), function (w) {
      var pl = w.getAttribute('data-plugin'), ar = w.getAttribute('data-area');
      var on = any && ((!sel.plugin || pl === sel.plugin) && (!sel.area || ar === sel.area));
      w.classList.toggle('sel', on);
    });
  }

  /* ---- the signals of the selection: a window of its own that scrolls */
  var loaded = [], shown = 0, PAGE = 60, token = 0;
  var find = document.getElementById('lm-dfind'), query = document.getElementById('lm-dq'), scroller = detail.querySelector('.lm-scroll');
  function nameOf(kind, id) { var n = board.querySelector('.lm-node[data-kind="' + kind + '"][data-id="' + id + '"] b'); return n ? n.textContent : id; }
  function open(plugin, area, term) {
    sel = { plugin: plugin || '', area: area || '' };
    paintSelection();
    var title = plugin && area ? fmt(t('dlink'), { plugin: nameOf('p', plugin), area: nameOf('a', area) }) : plugin ? fmt(t('dplugin'), { name: nameOf('p', plugin) }) : fmt(t('darea'), { name: nameOf('a', area) });
    document.getElementById('lm-dtitle').textContent = title;
    var hint = document.getElementById('lm-dex');
    hint.textContent = canRaw ? '' : t('masked'); hint.hidden = canRaw;
    loaded = []; shown = 0; query.value = ''; find.hidden = true; rowsBox.textContent = ''; moreBtn.hidden = true; emptyBox.hidden = true;
    if (!detail.open) { detail.showModal(); }
    scroller.focus();  /* not the search field: a phone would open its keyboard over the list */
    var mine = ++token;
    fetch(base + '/signals.json?limit=500&plugin=' + encodeURIComponent(plugin || '') + '&area=' + encodeURIComponent(area || ''), { credentials: 'same-origin', cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : { signals: [] }; })
      .then(function (d) {
        if (mine !== token) return;
        loaded = d.signals || []; shown = 0;
        term = term ? shortName({ name: term, plugin: plugin }) : '';
        var wanted = term && loaded.some(function (s) { return s.name.toLowerCase().indexOf(term.toLowerCase()) >= 0; }) ? term : '';  /* (the search of the page hands its channel on) */
        query.value = wanted; find.hidden = loaded.length < 8 && !wanted; render();
        var rows = rowsBox.querySelectorAll('.lm-rowbtn');
        if (wanted && rows.length === 1) { rows[0].click(); }
      })
      .catch(function () { if (mine === token) { loaded = []; render(); } });
  }
  function close() { if (detail.open) { detail.close(); } }
  root.caOpen = open;
  detail.addEventListener('close', function () { sel = { plugin: '', area: '' }; paintSelection(); token++; });
  detail.addEventListener('click', function (e) { if (e.target === detail) { close(); } });  /* a tap beside the window */

  /* the name without what every channel of a plugin starts with ("signals.<plugin>.") */
  /* the name of a value of its own without "signals." - and without the plugin's own name in front of it (no other part is dropped) */
  function shortName(s) {
    var name = s.name.replace(/^signals\./, ''), first = name.split('.')[0];
    function bare(x) { return String(x || '').toLowerCase().replace(/[^a-z0-9]/g, ''); }
    return name.indexOf('.') > 0 && bare(first) === bare(s.plugin) ? name.slice(first.length + 1) : name;
  }
  /* a text in quotes is shown without them */
  function plain(v) { if (v === null || v === undefined) { return ''; } if (v.length > 1 && v.charAt(0) === '"' && v.charAt(v.length - 1) === '"') { try { return JSON.parse(v); } catch (e) { return v.slice(1, -1); } } return v; }
  function flat(x) {
    if (x === null || typeof x !== 'object') { return String(x); }
    if (Array.isArray(x)) { return x.map(flat).join(', '); }
    return Object.keys(x).map(function (k) { return k + ': ' + flat(x[k]); }).join(' · ');
  }
  /* a value in one line, readable: the fields of an object as "name: value", the parts of a list of settings apart (a value the server cut short stays readable too) */
  function nice(v) {
    var text = String(plain(v));
    if (text.charAt(0) === '{') {  // only the structure is rewritten, never what a text holds (a time of day, an address)
      try { return flat(JSON.parse(text)); } catch (e) { return text.slice(1).replace(/\}$/, '').replace(/,"/g, ' · "').replace(/"([^"]*)":/g, '$1: ').replace(/"/g, ''); }
    }
    return text.indexOf('=') > 0 && text.indexOf(';') > 0 ? text.split(';').filter(Boolean).join(' · ') : text;
  }
  /* a name may break at its dots and underscores */
  function breakable(node, text) { text.split(/([._])/).forEach(function (part) { if (!part) { return; } node.appendChild(document.createTextNode(part)); if (part === '.' || part === '_') { node.appendChild(document.createElement('wbr')); } }); }

  function render() {
    var q = query.value.trim().toLowerCase();
    var list = q ? loaded.filter(function (s) { return (s.name + ' ' + (s.value || '')).toLowerCase().indexOf(q) >= 0; }) : loaded;
    rowsBox.textContent = '';
    emptyBox.hidden = list.length > 0;  /* nothing seen yet: the compact empty state of the design (symbol and one centred sentence) */
    emptyBox.querySelector('p').textContent = q ? t('none') : emptyBox.getAttribute('data-text');
    if (!list.length) { moreBtn.hidden = true; return; }
    var upto = Math.min(list.length, Math.max(shown, PAGE)); shown = upto;
    for (var i = 0; i < upto; i++) { rowsBox.appendChild(row(list[i])); }
    moreBtn.hidden = list.length <= upto;
    if (list.length > upto) { moreBtn.textContent = fmt(t('more'), { n: list.length - upto }); }
  }
  function add(parent, tag, cls, text) { var n = document.createElement(tag); if (cls) { n.className = cls; } if (text !== undefined) { n.textContent = text; } parent.appendChild(n); return n; }
  function row(s) {
    var li = document.createElement('li'), btn = add(li, 'button', 'lm-rowbtn'), value = nice(s.value);
    li.className = 'lm-row t' + (tint[s.plugin] || 1);
    btn.type = 'button'; btn.setAttribute('aria-expanded', 'false');
    breakable(add(btn, 'span', 'lm-name'), shortName(s));
    add(btn, 'span', 'lm-val' + (value.length > 16 ? ' long' : ''), value);
    var line = add(btn, 'span', 'lm-sub');
    add(line, 'time', '', s.when || s.ago).setAttribute('datetime', s.ts || '');
    add(line, 'span', '', ' · ' + t(s.dir === 'get' ? 'read' : 'sent') + (sel.plugin ? '' : ' · ' + s.plugin_name));
    var more = add(li, 'div', 'lm-raw'); more.hidden = true;
    btn.addEventListener('click', function () {
      var openNow = more.hidden; more.hidden = !openNow; btn.setAttribute('aria-expanded', openNow ? 'true' : 'false');
      if (openNow && !more.getAttribute('data-done')) { more.setAttribute('data-done', '1'); history(s, more); }
    });
    return li;
  }
  function pretty(v) { try { var o = JSON.parse(v); if (typeof o === 'string') { return o.indexOf(';') >= 0 ? o.split(';').filter(Boolean).join('\n') : o; } return JSON.stringify(o, null, 2); } catch (e) { return String(v); } }
  function history(s, box) {
    fetch(base + '/history.json?plugin=' + encodeURIComponent(s.plugin) + '&name=' + encodeURIComponent(s.name) + '&dir=' + s.dir, { credentials: 'same-origin', cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d) return;
        if (s.name !== shortName(s)) { add(box, 'p', 'lm-full', s.name); }
        if (!d.raw) { add(box, 'p', 'hint', t('masked')); }
        else if (d.value === null) { add(box, 'p', 'hint', t('novalue')); }
        else if (String(plain(d.value)).length > 16) { add(box, 'h3', '', t('raw')); add(box, 'pre', '', pretty(d.value)); }
        if (d.history && d.history.length) {
          add(box, 'h3', '', t('history'));
          var ol = add(box, 'ol', 'lm-hist');
          d.history.forEach(function (x) {
            var li = add(ol, 'li', ''), v = nice(x.value);
            add(li, 'time', '', x.when || x.ago).setAttribute('datetime', x.ts || '');
            if (v) { add(li, 'code', '', v.length > 140 ? v.slice(0, 139) + '…' : v); }
          });
        }
      }).catch(function () { });
  }
  query.addEventListener('input', function () { shown = 0; render(); });
  moreBtn.addEventListener('click', function () { shown += PAGE; render(); });
  document.getElementById('lm-dclose').addEventListener('click', close);

  /* ---- clicks: a plugin, an integration, a chip (phone) or a line */
  board.addEventListener('click', function (e) {
    var n = e.target.closest ? e.target.closest('.lm-node, .lm-tile') : null, p = e.target.closest ? e.target.closest('path.hit') : null;
    if (p) { open(p.getAttribute('data-plugin'), p.getAttribute('data-area')); return; }
    if (!n) { return; }
    var kind = n.getAttribute('data-kind');
    if (kind === 'l') { open(n.getAttribute('data-plugin'), n.getAttribute('data-area')); return; }
    var id = n.getAttribute('data-id');
    if (kind === 'p') { if (sel.plugin === id && !sel.area) { close(); } else { open(id, ''); } }
    else if (kind === 'a') { if (sel.area === id && !sel.plugin) { close(); } else { open('', id); } }
  });

  /* ---- the lines follow the layout (a changed window, loaded fonts) */
  var pending = 0;
  function later() { if (pending) return; pending = window.requestAnimationFrame(function () { pending = 0; draw(); }); }
  window.addEventListener('resize', later);
  // turned or widened past the phone layout: the window lies in a part that is hidden there, and a modal window nobody sees would block the page
  window.addEventListener('resize', function () { if (!narrow()) { close(); } });
  if (document.fonts && document.fonts.ready) { document.fonts.ready.then(later); }
  window.addEventListener('load', later);
  draw();

  /* ---- a refresh every 20 seconds while the page is in front: only the texts and states; a new plugin or area reloads the page */
  function refresh() {
    if (document.hidden) return;
    fetch(base + '/graph.json', { credentials: 'same-origin', cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d) return;
      if (d.version !== root.getAttribute('data-version')) { window.location.reload(); return; }
      d.plugins.forEach(function (p) {
        var n = board.querySelector('.lm-plugin[data-id="' + p.id + '"]'); if (!n) return;
        n.querySelector('.lm-meta').textContent = p.meta; ['live', 'recent', 'idle', 'none'].forEach(function (c) { n.classList.remove(c); n.querySelector('.lm-dot').classList.remove(c); }); n.classList.add(p.state); n.querySelector('.lm-dot').classList.add(p.state);
      });
      d.areas.forEach(function (a) {
        var n = board.querySelector('.lm-area[data-id="' + a.key + '"]'); if (!n) return;
        n.querySelector('.lm-meta').textContent = a.meta; ['live', 'recent', 'idle', 'none'].forEach(function (c) { n.classList.remove(c); n.querySelector('.lm-dot').classList.remove(c); }); n.classList.add(a.state); n.querySelector('.lm-dot').classList.add(a.state);
      });
      d.edges.forEach(function (e, i) { edges[i] && (edges[i].state = e.state); });
      Array.prototype.forEach.call(svg.querySelectorAll('path.w'), function (w) { var e = edges[parseInt(w.getAttribute('data-i'), 10)]; if (e) { w.setAttribute('class', 'w t' + (tint[e.plugin] || 1) + ' ' + e.state + ' ' + e.dir + (w.classList.contains('sel') ? ' sel' : '')); } });
    }).catch(function () { });
  }
  window.setInterval(refresh, 20000);
})();
