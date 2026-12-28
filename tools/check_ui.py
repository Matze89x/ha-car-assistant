"""The standing rules of the design on every page, measured in a headless Chrome (tools/pagecheck.py) - the things that kept slipping through by hand:

* **a button never wraps its label and the label stays inside the button** and **a row of buttons stays on ONE line** (docs/design.md, "Light buttons, one line"),
* **the buttons of one row are the same height**,
* **one main action** (``.primary``) per card or form,
* **the buttons of a form bar sit bottom right** (the bar is right aligned; only the guide's Back / Next bars spread out),
* **a thing you tap is big enough**: 30 px at least (the area that takes a tap counts, a ``::after`` that grows it too),
* **every button has a name** (text, ``aria-label`` or ``title``) and **every field a label**,
* **nothing is wider than the screen** (no sideways scrolling) and **no text runs out of its own box or is cut off by it**,
* **a number or a word is never broken in the middle** ("14 days" as 1 over 4, "gefunde / n" in a narrow tile): it moves down whole, or the box takes another shape,
* **the words of the design are never shortened with dots**: a choice (a select) shows what it chose in full, and the title of a page (three lines at most) or of a tile is written out - only what a person typed (a car's name, the title of an entry) may end in dots,
* **the space below the last thing in a card is only the card's padding** (the same distance below as at its left),
* **ONE DISTANCE: every window stands exactly `--sp-win` from the next** - in the column of a page, in a stack, in a grid (rows AND columns), under the page header and the
  tab bar, from a notice tile (docs/design.md, "One distance"): not 16, not 20, not 12 written by hand - change the one token and every page follows,
* **sub-windows (windows in windows) stand `--sp-sub` apart and are padded by the tokens** - the same one value (docs/design.md, 4c: spacing is measured),
* **headings have ONE rule: a section label stands `--sp-label-top` (double the one distance) under the window above it and `--sp-label-bottom` (half of it) above its first window** -
  on every page, whatever the label stands in (docs/design.md, "Headings have one rule, too"),
* **an explanation hangs** (the info symbol stands in a column of its own, a line that wraps begins exactly where the first one does),
* **no line of text runs under the symbol in front of it** - anywhere, inside a window or outside of one (an info bar, a notice, a heading): later lines begin where the first line's text begins,
* **a status tile is padded the same above and below** (its content stands in the middle),
* **a symbol stands the same distance from its text everywhere** (`--ico-gap` between the symbol of a heading, an explanation or a notice and its text - the text of a heading
  and of the explanation under it begin at the same place),
* **the explanation above a list of rows is the info tile on the grid of those rows** (its symbol centred over their chips, its text where their titles begin - never a bare line
  of text with a symbol; the list groups of the first steps on Home count, too: the page of a car without data is part of the crawl),
* **a line never sits on the label of a field** (a label stands at least 8 px under the line above it),
* **a line never touches a field, a button or a switch** (8 px above and under, measured by where they stand, not by who is whose neighbour in the page; a row with a line above AND
  below counts, hidden fields in between change nothing) - the lines and the form bars of every dialog are measured in the opened dialog, and the user page is drawn once more
  for a person who signed in over the port (sign out, passcode, passkeys, the other people),
* **every field with a segment looks like the date field** (the button, symbol or unit inside its frame: width, height, background, line, size of the symbol; the value never
  runs under it - docs/design.md, 4b),
* **an explanation or a tab bar never sticks to what follows it** (8 px, whatever wraps the field), **a date or time is not covered by the button of its field**, and the one-line
  rule holds in list groups, record cards and dialogs too,
* **no block reaches out of the screen** (not even where a wrapper clips it, so that the page itself does not scroll),
* **the label of a picker (`.tf-field`) has air above it** (at least 10 px: a label that sits on the tiles above reads as theirs - docs/design.md, 4b),
* **a switch is the last thing at the right end of its row** (like the settings of an iPhone; never on the left),
* **a thing you tap in a corner of a rounded box has rounded corners too** (no square flash behind a round card),
* **the buttons at the bottom of a plugin tile lie inside the tile** (nothing cut off, however many downloads and buttons the plugin has),
* **every button lies inside the box it belongs to** (a card, the panel of a new entry, a record) - the panels of a new entry are opened for the check, too.

Folded forms (the add form, the edit form of a card) are opened first so that the buttons inside are measured, too. German has the longest words, a
phone the least room: ``tests/test_page_ui.py`` runs German at phone width and English wide, when Chrome is installed.

``--win 20`` runs the same crawl with ANOTHER value of the one distance: whatever it reports is a number still written into the CSS instead of following the token
(``tests/test_page_ui.py`` does it, too: the proof that ONE value changes every page).

  python tools/check_ui.py [--width 360] [--lang de] [--win 20]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

MEASURE = r"""
(function () {
  var out = [];
  function vis(e) { var r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('[hidden], template, dialog:not([open])'); }
  var SKIP = '.page-head, nav, .tabbar, .more-pane, .vsw, .odo-card, .odo-flip, .wd-ctl';  /* round header buttons, bars, the dashboard's own controls */
  function where(e) { var p = e.parentElement; return p.tagName.toLowerCase() + '.' + String(p.className).split(' ').slice(0, 2).join('.'); }
  function name(e) { return (e.textContent || '').trim().slice(0, 24) || e.getAttribute('aria-label') || e.getAttribute('title') || ''; }
  var ctl = Array.prototype.filter.call(document.querySelectorAll('button, a.button, a.ghost-btn, input[type=submit]'), function (e) { return vis(e) && !e.closest(SKIP) && !e.classList.contains('grip'); });  /* the handle of a sortable row is the edge of the row (a strip as high as the row), not one of its buttons */

  ctl.forEach(function (e) {
    var w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), n, lines = 1;
    while ((n = w.nextNode())) {
      if (!n.textContent.trim()) { continue; }
      var r = document.createRange(); r.selectNodeContents(n);
      var tops = Array.prototype.map.call(r.getClientRects(), function (x) { return Math.round(x.top); });
      if (tops.length && Math.max.apply(null, tops) - Math.min.apply(null, tops) > 4) { lines = 2; }
    }
    if (lines > 1) { out.push('the label of a button wraps: "' + name(e) + '" (in ' + where(e) + ')'); }
    var br = e.getBoundingClientRect(), tw2 = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), tx;  /* the label must stay inside its button (squeezed buttons print over each other) */
    while ((tx = tw2.nextNode())) {
      if (!tx.textContent.trim() || tx.parentElement.closest('.sr, .sr-only') || getComputedStyle(tx.parentElement).textOverflow === 'ellipsis') { continue; }  /* a label that is shortened with "..." on purpose stays inside */  /* text for screen readers only is no label */
      var rr = document.createRange(); rr.selectNodeContents(tx);
      var lr = rr.getBoundingClientRect();
      if (lr.width && (lr.right > br.right + 1.5 || lr.left < br.left - 1.5)) { out.push('the label of a button runs out of the button: "' + name(e) + '" (in ' + where(e) + ')'); break; }
    }
    if (!name(e)) { out.push('a button without a name (in ' + where(e) + ')'); }
    var b = e.getBoundingClientRect(), w2 = b.width, h2 = b.height, ps = getComputedStyle(e, '::after');
    if (ps.content !== 'none' && ps.position === 'absolute') {  /* an ::after that grows the area that takes a tap */
      w2 += Math.max(0, -parseFloat(ps.left) || 0) + Math.max(0, -parseFloat(ps.right) || 0);
      h2 += Math.max(0, -parseFloat(ps.top) || 0) + Math.max(0, -parseFloat(ps.bottom) || 0);
    }
    if (w2 < 30 || h2 < 30) { out.push('too small to tap (' + Math.round(w2) + 'x' + Math.round(h2) + '): "' + (name(e) || e.className) + '" (in ' + where(e) + ')'); }
  });

  var de = document.documentElement, cw = de.clientWidth;  /* nothing may be wider than the screen: no sideways scrolling on a phone */
  if (de.scrollWidth > cw + 1) {
    var wide = Array.prototype.filter.call(document.body.querySelectorAll('*'), function (e) {
      var r = e.getBoundingClientRect();
      return r.width > 0 && r.right > cw + 1 && !e.closest('svg, [hidden], template, dialog:not([open]), .wd-ghost') && getComputedStyle(e).position !== 'fixed' && e.parentElement.getBoundingClientRect().right <= cw + 1;
    });
    out.push('the page is wider than the screen (' + de.scrollWidth + ' > ' + cw + ' px)' + (wide.length ? ': ' + wide[0].tagName.toLowerCase() + '.' + String(wide[0].className).split(' ').slice(0, 2).join('.') : ''));
  }

  /* a block that reaches out of the screen although the page does not scroll sideways: a wrapper with overflow: clip hides it from scrollWidth, and the card and its buttons are
     cut off at the edge (a form grid that a long minimum widened). A scroll area (a row of tiles that scrolls) is meant to reach out. */
  if (de.scrollWidth <= cw + 1) {
    var spill = Array.prototype.filter.call(document.body.querySelectorAll('main *'), function (e) {
      var r = e.getBoundingClientRect();
      if (!(r.width > 0 && r.right > cw + 1.5) || e.closest('svg, [hidden], template, dialog:not([open]), .wd-ghost, .leaflet-container') || getComputedStyle(e).position === 'fixed') { return false; }  /* (a map's tiles reach beyond the map; its box clips them) */
      if (e.parentElement.getBoundingClientRect().right > cw + 1.5) { return false; }  /* only the outermost block of a nest is told */
      for (var a = e.parentElement; a && a !== document.body; a = a.parentElement) { var ox = getComputedStyle(a).overflowX; if (ox === 'auto' || ox === 'scroll') { return false; } }
      return true;
    });
    if (spill.length) { out.push('a block reaches out of the screen by ' + Math.round(spill[0].getBoundingClientRect().right - cw) + ' px and is cut off (the page itself does not scroll): ' + spill[0].tagName.toLowerCase() + '.' + String(spill[0].className).split(' ').slice(0, 2).join('.')); }
  }

  var tw = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT), te, spilled = {};  /* text that runs out of its own box (a long address under a badge) */
  while ((te = tw.nextNode())) {
    if (te.closest('svg, template, [hidden], dialog:not([open]), script, style, .wd-ghost, pre, code, textarea, input, select, .about-slogan, .sb-slogan, .brand-lock')) { continue; }  /* the lockup's letter spacing is worked out from the real font */
    var ts = getComputedStyle(te);
    if (ts.display === 'inline' || ts.display === 'none' || ts.display === 'contents' || ts.overflowX !== 'visible') { continue; }
    var own = Array.prototype.some.call(te.childNodes, function (n) { return n.nodeType === 3 && n.textContent.trim(); });
    var spill = 0;
    if (own && te.clientWidth > 0) {  /* the text itself, not what else sticks out (a tap area that grows with ::after) */
      var ter = te.getBoundingClientRect(), edge = ter.right - (parseFloat(ts.borderRightWidth) || 0) - (parseFloat(ts.paddingRight) || 0);
      Array.prototype.forEach.call(te.childNodes, function (n) {
        if (n.nodeType !== 3 || !n.textContent.trim()) { return; }
        var rn = document.createRange(); rn.selectNodeContents(n);
        spill = Math.max(spill, rn.getBoundingClientRect().right - edge);
      });
    }
    if (own && spill > 6) {  /* 6 px: the trailing letter spacing of a spaced-out word is no spill */
      var k = te.tagName.toLowerCase() + '.' + String(te.className).split(' ').slice(0, 2).join('.');
      if (!spilled[k]) { spilled[k] = 1; out.push('text runs out of its box (' + Math.round(spill) + ' px too far): ' + k + ' "' + te.textContent.trim().slice(0, 30) + '"'); }
    }
  }

  var cw2 = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), tn, cut = {};  /* text that is cut off by a box with overflow hidden (not an ellipsis, not a scroll area) */
  while ((tn = cw2.nextNode())) {
    if (!tn.textContent.trim()) { continue; }
    var holder = tn.parentElement;
    if (!holder || holder.closest('svg, template, [hidden], dialog:not([open]), script, style, .wd-ghost, .odo-drum, .odo-plate, .odo-flip, .lmz-stage, .sr, .sr-only')) { continue; }
    var rg = document.createRange(); rg.selectNodeContents(tn);
    var tr = rg.getBoundingClientRect(); if (!tr.width) { continue; }
    var ellipsis = false;
    for (var a = holder; a && a !== document.body; a = a.parentElement) {
      var as = getComputedStyle(a);
      if (as.textOverflow === 'ellipsis') { ellipsis = true; }
      if (as.overflowX === 'auto' || as.overflowX === 'scroll') { break; }  /* a scroll area: nothing is cut off, it scrolls */
      if (as.overflowX === 'hidden' || as.overflowX === 'clip') {
        var ar = a.getBoundingClientRect();
        if (!ellipsis && (tr.right > ar.right + 1.5 || tr.left < ar.left - 1.5) && ar.width > 2) {  /* (a box of one pixel is a text for screen readers only: nothing to see, nothing cut off) */
          var ck = a.tagName.toLowerCase() + '.' + String(a.className).split(' ').slice(0, 2).join('.');
          if (!cut[ck]) { cut[ck] = 1; out.push('text is cut off by its box: ' + ck + ' "' + tn.textContent.trim().slice(0, 30) + '"'); }
        }
        break;
      }
    }
  }

  /* a number or a word is never broken in the middle: "14" stands on ONE line, "gefunden" is not "gefunde / n" - whatever the room (a count in a narrow tile had its
     digits one over the other, a state in a small tile lost its last letter to the next line). A break at a hyphen or a dot is a line break the text allows; a soft
     hyphen splits a word into two parts here; an address, what is typed into a field and code are no text of the design. The smallest phones (under 340 px) have
     words wider than a half tile: there only figures are held to it. */
  var wordWalk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), wordNode, brokenWords = {};
  while ((wordNode = wordWalk.nextNode())) {
    var wordHolder = wordNode.parentElement, wordText = wordNode.textContent;
    if (!wordHolder || wordText.trim().length < 2 || /:\/\/|\.com|\.org|\.de\b/.test(wordText) || wordHolder.closest('svg, template, [hidden], dialog:not([open]), script, style, .wd-ghost, .odo-drum, .odo-flip, .lmz-stage, .sr, .sr-only, input, textarea, code, pre, select, option, a[href^="http"]')) { continue; }
    if (getComputedStyle(wordHolder).visibility === 'hidden') { continue; }
    var kinds = [/[0-9][0-9.,:%+]*[0-9%]/g];
    if (cw >= 340) { kinds.push(/[A-Za-zÀ-ɏ0-9]{4,}/g); }
    var stop = false;
    kinds.forEach(function (re) {
      var found;
      while (!stop && (found = re.exec(wordText))) {
        var wr = document.createRange(); wr.setStart(wordNode, found.index); wr.setEnd(wordNode, found.index + found[0].length);
        var tops = {}; Array.prototype.forEach.call(wr.getClientRects(), function (rc) { if (rc.width > 0) { tops[Math.round(rc.top)] = 1; } });
        if (Object.keys(tops).length > 1) {
          var wordKey = wordHolder.tagName.toLowerCase() + '.' + String(wordHolder.className).split(' ').slice(0, 2).join('.');
          if (!brokenWords[wordKey]) { brokenWords[wordKey] = 1; out.push('a ' + (/^[0-9]/.test(found[0]) ? 'number' : 'word') + ' is broken in the middle: "' + found[0] + '" (' + wordKey + ')'); }
          stop = true;
        }
      }
    });
  }

  /* the words of the design are never shortened with dots: a choice shows what it chose in full, a page title (three lines at most) and a tile title are written out */
  var dots = {};
  Array.prototype.forEach.call(document.querySelectorAll('select'), function (sel) {
    var opt = sel.options[sel.selectedIndex];
    if (!opt || !vis(sel) || sel.closest('[hidden], dialog:not([open])')) { return; }
    var cs = getComputedStyle(sel), probe = document.createElement('span');
    if (cs.opacity === '0') { return; } /* a native select under the app's own picker: nobody reads it */
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;font:' + cs.font + ';letter-spacing:' + cs.letterSpacing;
    probe.textContent = opt.text; document.body.appendChild(probe);
    var need = probe.getBoundingClientRect().width; probe.remove();
    var room = sel.getBoundingClientRect().width - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0) - (parseFloat(cs.borderLeftWidth) || 0) - (parseFloat(cs.borderRightWidth) || 0);
    var sk = 'select.' + (sel.name || sel.id);
    if (need > room + 1 && !dots[sk]) { dots[sk] = 1; out.push('a choice is cut off: "' + opt.text.slice(0, 40) + '" needs ' + Math.round(need) + ' px, the box has ' + Math.round(room) + ' px (' + (sel.name || sel.id) + ')'); }
  });
  Array.prototype.forEach.call(document.querySelectorAll('.page-head h1 > span, .page-head h2 > span, .wd-t'), function (e) {
    if (!vis(e) || e.closest('.wd-ghost')) { return; }
    var es = getComputedStyle(e), shortened = (es.textOverflow === 'ellipsis' && e.scrollWidth > e.clientWidth + 1) || (es.webkitLineClamp !== 'none' && es.webkitLineClamp !== '' && e.scrollHeight > e.clientHeight + 6);
    var ek = e.tagName.toLowerCase() + '.' + String(e.className).split(' ').slice(0, 2).join('.') + ':' + e.textContent.trim();
    if (shortened && !dots[ek]) { dots[ek] = 1; out.push('a title ends in dots: "' + e.textContent.trim().slice(0, 40) + '" (' + e.tagName.toLowerCase() + '.' + String(e.className).split(' ').slice(0, 2).join('.') + ')'); }
  });

  /* the space below the last thing in a card is the card's own padding and nothing else: the same distance below as at its left */
  function inflow(e) { var cs = getComputedStyle(e); return cs.display !== 'none' && cs.position !== 'absolute' && cs.position !== 'fixed' && cs.visibility !== 'hidden' && !e.hidden && e.getBoundingClientRect().height > 0 && ['SCRIPT', 'STYLE', 'TEMPLATE', 'DIALOG'].indexOf(e.tagName) < 0; }
  function lastOf(e) { var k = Array.prototype.filter.call(e.children, inflow); return k.length ? k[k.length - 1] : null; }
  document.querySelectorAll('.card, .wd, .rec, .tile, .notice, .ov, .stn-card, .lm-card, .status-banner').forEach(function (box) {
    var br0 = box.getBoundingClientRect();
    if (br0.width < 60 || br0.height < 30 || !vis(box) || box.closest('.wd-ghost, .page-head')) { return; }
    var e = lastOf(box), pad = 0, mar = 0, neg = 0, name2 = '';
    while (e) {
      var ls = getComputedStyle(e), mb = parseFloat(ls.marginBottom) || 0;
      if (mb < 0) { neg += mb; } else { mar = Math.max(mar, mb); }
      name2 = e.tagName.toLowerCase() + '.' + String(e.className).split(' ').filter(Boolean)[0];
      var boxed = ls.backgroundColor !== 'rgba(0, 0, 0, 0)' || parseFloat(ls.borderLeftWidth) > 0 || parseFloat(ls.borderBottomWidth) > 0;
      if (boxed || ['svg', 'IMG', 'BUTTON', 'INPUT', 'SELECT', 'TEXTAREA', 'CANVAS'].indexOf(e.tagName) >= 0) { break; }  /* a chip, a row with a line, a control: its edge is the content */
      pad += parseFloat(ls.paddingBottom) || 0;
      e = lastOf(e);
    }
    var extra = Math.round(pad + mar + neg);
    if (extra > 6) { out.push('more space below the last thing of a card than its padding (' + extra + ' px extra): ' + box.tagName.toLowerCase() + '.' + String(box.className).split(' ').filter(Boolean).slice(0, 2).join('.') + ' ends with ' + name2); }
  });

  /* ONE DISTANCE (docs/design.md, "One distance"): the value of the token --sp-win is measured with a probe (a token may be a calc() or an alias: its text is no number) */
  var px = function (token) {
    var probe = document.createElement('div');
    probe.style.cssText = 'position:absolute;visibility:hidden;height:0;margin-top:var(' + token + ')';
    document.body.appendChild(probe);
    var v = parseFloat(getComputedStyle(probe).marginTop);
    probe.remove();
    return v;
  };
  var spwin = px('--sp-win') || 14;
  var tt = function (e) { return e.tagName.toLowerCase() + '.' + String(e.className).split(' ').filter(Boolean).slice(0, 2).join('.') + ' "' + ((e.querySelector('h2, h3') || e).textContent || '').trim().replace(/\s+/g, ' ').slice(0, 20) + '"'; };
  var nextCard = function (a) {  /* the next thing in the column; the cards of a form that saves several windows (.card-form, no box of its own) count as the cards of the column */
    var e = a;
    while (e) {
      var s = e.nextElementSibling;
      while (s) {
        if (s.matches('.card-form')) { var inner = s.querySelector(':scope > .card'); if (inner && vis(inner)) { return inner; } }
        else if (vis(s)) { return s; }  /* hidden things between do not count */
        s = s.nextElementSibling;
      }
      e = e.parentElement && e.parentElement.matches('.card-form') ? e.parentElement : null;
    }
    return null;
  };
  document.querySelectorAll('.card').forEach(function (a) {
    var b = nextCard(a);
    if (!b || !(b.matches('.card')) || !vis(a) || a.closest('[hidden], dialog')) { return; }
    var ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
    if (rb.left > ra.right - 10 || ra.left > rb.right - 10 || rb.top < ra.bottom - 1) { return; }  /* side by side, or not one under the other */
    var gap = Math.round(rb.top - ra.bottom);
    if (Math.abs(gap - spwin) > 1.5) { out.push('cards one under the other are ' + gap + ' px apart instead of ' + spwin + ' (--sp-win): ' + tt(a) + ' / ' + tt(b)); }
  });

  /* the label of a picker (docs/design.md, 4b, "Fields"): a .tf-field is a label with its tiles under it. It belongs to the tiles BELOW, so it stands at least 10 px (the row gap
     of a form) under whatever is above it - a label that sits right on the tiles above reads as theirs. In a form card the distance is exactly --sp-field. */
  document.querySelectorAll('.tf-field').forEach(function (f) {
    if (!vis(f) || f.closest('[hidden], dialog:not([open])')) { return; }
    var label = f.querySelector(':scope > .tf-l'), prev = f.previousElementSibling;
    while (prev && !vis(prev)) { prev = prev.previousElementSibling; }
    if (!label || !prev) { return; }
    var rf = f.getBoundingClientRect(), rp = prev.getBoundingClientRect();
    if (rp.left > rf.right - 10 || rf.left > rp.right - 10 || rf.top < rp.bottom - 1) { return; }  /* side by side, or not one under the other */
    var air = rf.top - rp.bottom;
    if (air < 10) { out.push('a field label sits ' + Math.round(air * 10) / 10 + ' px under what is above it - it needs at least 10 px of air (in a form card --sp-field), or it reads as belonging to the tiles above: "' + name(label) + '"'); }
  });

  /* the blocks of a flow (the column of a page, a section, a stack): two blocks one under the other stand EXACTLY --sp-win apart - the page header, the tab bar and the notice tile are blocks, too.
     A section label has its own distance (--sp-label-top, measured below): a group that opens with its label is skipped here. */
  var BLOCK = '.page-head, .notice-slot, .seg-tabs, .card, .stn-card, .rec, .tile, .mgroup-wrap, .tp-sec, .rec-grid, .pk-grid, .cards, .rp-bar, .rp-hero, .status-banner, .about-wrap, .vd, .tire-wrap, .za-grid, .eq-panel, .vrestore, .vform';
  var ident = function (e) { return e.tagName.toLowerCase() + '.' + String(e.className).split(' ').filter(Boolean).slice(0, 2).join('.'); };
  /* what a person SEES under a block: its first box. A wrapper of cards (a grid) has no box of its own; the card in it carries a margin of its own that does NOT merge with the
     one above (it does in the flow of a page, it does not in a grid or a flex box), so the distance a person sees is the wrapper's plus that margin. A heading first = no box to measure. */
  var firstBox = function (e) {
    var cur = e;
    for (var depth = 0; depth < 4 && cur; depth++) {
      var cs = getComputedStyle(cur);
      if (!transparent(cs.backgroundColor) || parseFloat(cs.borderTopWidth) > 0) { return cur; }
      cur = Array.prototype.find.call(cur.children, inflow) || null;
    }
    return null;
  };
  document.querySelectorAll('main, main .tp-sec, main .vd, main .vform, main .sys-col, main .cards, main .guide-stack').forEach(function (flow) {
    if (!vis(flow) || flow.closest('[hidden], dialog')) { return; }
    var kids = Array.prototype.filter.call(flow.children, inflow);
    for (var i = 1; i < kids.length; i++) {
      var a = kids[i - 1], b = kids[i];
      if (!a.matches(BLOCK) || !b.matches(BLOCK)) { continue; }
      var lead = Array.prototype.find.call(b.children, inflow);
      if (lead && lead.matches('.vd-group-h, .rec-month, .mg-head') && !firstBox(b)) { continue; }  /* a group that opens with its label: the label has its own distance (--sp-label-top), measured below */
      var seen = firstBox(b) || b, ra = a.getBoundingClientRect(), rb = seen.getBoundingClientRect();
      if (rb.left > ra.right - 10 || ra.left > rb.right - 10 || rb.top < ra.bottom - 1) { continue; }  /* side by side, or not one under the other */
      var gap = rb.top - ra.bottom;
      if (gap > 3 * spwin + 20) { continue; }  /* something that is not drawn lies between them (a layout of its own) */
      if (Math.abs(gap - spwin) > 1.5) { out.push('blocks one under the other are ' + Math.round(gap * 10) / 10 + ' px apart instead of ' + spwin + ' (--sp-win): ' + ident(a) + ' / ' + ident(b)); }
    }
  });
  /* the windows of a grid or a row stand --sp-win apart in BOTH directions (rows and columns): the gap of the container is the distance, the windows carry no margin of their own */
  var WINDOWS = '.card, .rec, .tile, .ov, .wd, .stn-card, .notice, .lm-card, .status-banner, .tp-sum, .about-stat, .trip-kpi, details.eq, .vd-col, .vd-group, .tg';
  var through = function (e) { return Array.prototype.reduce.call(e.children, function (all, c) { return all.concat(getComputedStyle(c).display === 'contents' ? through(c) : [c]); }, []); };  /* a column that is no box (display: contents) hands its windows to the grid */
  document.querySelectorAll('main *').forEach(function (g) {
    var gs = getComputedStyle(g);
    if ((gs.display !== 'grid' && gs.display !== 'inline-grid') || !vis(g) || g.closest('[hidden], dialog, .sub-card, form.fuel-form, .tp-form, .wgrid')) { return; }  /* (the widgets of the dashboard keep their own spacing) */
    var kids = through(g).filter(inflow).filter(function (k) { return k.matches(WINDOWS); });
    if (kids.length < 2) { return; }
    var rows = parseFloat(gs.rowGap) || 0, cols = parseFloat(gs.columnGap) || 0, tracks = gs.gridTemplateColumns.split(' ').length;
    var tops = [], lefts = [];
    kids.forEach(function (k) { var r = k.getBoundingClientRect(), t = Math.round(r.top), l = Math.round(r.left); if (tops.indexOf(t) < 0) { tops.push(t); } if (lefts.indexOf(l) < 0) { lefts.push(l); } });
    if ((tops.length > 1 && Math.abs(rows - spwin) > .5) || (tracks > 1 && lefts.length > 1 && Math.abs(cols - spwin) > .5)) {  /* (a single row has no row gap to look at, a single column no column gap) */
      out.push('the windows of a grid stand ' + gs.rowGap + ' / ' + gs.columnGap + ' apart instead of ' + spwin + 'px (--sp-win): ' + ident(g) + ' (' + kids.length + ' windows)');
    }
  });

  /* THE RULE FOR HEADINGS (docs/design.md, "Section labels"): a free-standing section label ('Today', 'Fuel', 'Vehicle' ...) stands --sp-label-top (double the one distance) under the window above it and
     --sp-label-bottom (half of it) above the first thing of its group - on every page, whatever the label stands in (a grid, a section, a column). A label that begins a column has no window above it:
     only the air under it is measured. The window above is found by geometry (the nearest box with a fill or a border that ends above the label); a label inside a box is a card title and is not looked at. */
  var labTop = px('--sp-label-top') || spwin * 2, labBottom = px('--sp-label-bottom') || spwin / 2;
  var paintedBox = function (e) {
    if (/^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName)) { return false; }
    var cs = getComputedStyle(e);
    return cs.opacity !== '0' && (!transparent(cs.backgroundColor) || parseFloat(cs.borderTopWidth) > 0 || cs.backgroundImage !== 'none');
  };
  var boxes = [];
  document.querySelectorAll('main *, .more-pane *').forEach(function (e) {
    if (!vis(e) || e.closest('[hidden], dialog, template')) { return; }
    var r = e.getBoundingClientRect();
    if (r.height >= 24 && r.width >= 60 && paintedBox(e)) { boxes.push({e: e, r: r}); }
  });
  document.querySelectorAll('main .vd-group-h, main .rec-month, main .mg-head, .more-pane .mg-head').forEach(function (l) {
    if (!vis(l) || l.closest('[hidden], dialog, template, .page-head, nav, .vsw')) { return; }
    for (var p = l.parentElement; p && p.tagName !== 'MAIN' && !p.matches('.more-pane'); p = p.parentElement) { if (vis(p) && paintedBox(p)) { return; } }  /* inside a box: a card title */
    var r = l.getBoundingClientRect(), above = null;
    boxes.forEach(function (b) {
      if (b.e.contains(l) || b.r.bottom > r.top + .5 || b.r.left > r.left + 40 || b.r.right < r.left) { return; }
      if (!above || b.r.bottom > above.r.bottom) { above = b; }
    });
    var up = above ? r.top - above.r.bottom : null, nxt = l.nextElementSibling;
    while (nxt && !vis(nxt)) { nxt = nxt.nextElementSibling; }
    var seenBelow = nxt && !nxt.matches('.vd-group-h, .rec-month, .mg-head') ? (firstBox(nxt) || nxt) : null, down = seenBelow ? seenBelow.getBoundingClientRect().top - r.bottom : null;
    var what = '"' + ((l.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24)) + '" (' + ident(l) + ')';
    if (up !== null && up < 3 * spwin + 20 && Math.abs(up - labTop) > 1.5) { out.push('a section label stands ' + Math.round(up * 10) / 10 + ' px under the window above it instead of ' + labTop + ' (--sp-label-top): ' + what); }
    if (down !== null && down < 3 * spwin && Math.abs(down - labBottom) > 1.5) { out.push('a section label stands ' + Math.round(down * 10) / 10 + ' px above its window instead of ' + labBottom + ' (--sp-label-bottom): ' + what); }
  });

  /* the sub-windows of a card (docs/design.md, 4c): one under the other they stand --sp-sub apart, and each one is padded by --sp-sub-pad-y / --sp-sub-pad-x - the spacing is a measure, not a taste */
  var spsub = px('--sp-sub') || spwin, padY = px('--sp-sub-pad-y') || spwin, padX = px('--sp-sub-pad-x') || spwin;
  document.querySelectorAll('.sub-card').forEach(function (a) {
    if (!vis(a) || a.closest('[hidden], dialog')) { return; }
    if (a.matches('.it-rows > .it-row.it-c')) { return; }  /* a row that folds is a LINE of a catalogue (6px 10px), not a sub-window */
    var cs = getComputedStyle(a), lab = ((a.querySelector('.sub-h') || a).textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24);
    var first = a.firstElementChild, band = first && first.classList.contains('sub-h') ? first : null;  /* the label is the header band: it sits at the top edge of the window, so the window has no padding on top (the band has its own) */
    if (band) {
      var bh = band.getBoundingClientRect(), ah = a.getBoundingClientRect();
      if (Math.abs(bh.top - ah.top - 1) > 1 || Math.abs(bh.height - 34) > 1 || Math.abs(bh.width - (ah.width - 2)) > 1.5) {
        out.push('the header band of a sub-window is not 34 px high and as wide as the window (' + Math.round(bh.height) + ' x ' + Math.round(bh.width) + ' px, ' + Math.round(bh.top - ah.top) + ' px from the top): "' + lab + '"');
      }
    }
    var last = a.lastElementChild, foot = last && last.matches('details.dg-foot');  /* (a window that ends with its foot - the band of the Archive - has no padding below: the foot sits at the bottom edge the way the band sits at the top) */
    if (Math.abs(parseFloat(cs.paddingTop) - (band ? 0 : padY)) > .5 || Math.abs(parseFloat(cs.paddingBottom) - (foot ? 0 : padY)) > .5 || Math.abs(parseFloat(cs.paddingLeft) - padX) > .5 || Math.abs(parseFloat(cs.paddingRight) - padX) > .5) {
      out.push('a sub-window is not padded by the tokens (' + cs.paddingTop + ' ' + cs.paddingRight + ' ' + cs.paddingBottom + ' ' + cs.paddingLeft + ' instead of ' + (band ? 0 : padY) + 'px ' + padX + 'px ' + (foot ? 0 : padY) + 'px ' + padX + 'px): "' + lab + '"');
    }
    var b = a.nextElementSibling;
    while (b && !vis(b)) { b = b.nextElementSibling; }
    if (!b || !b.matches('.sub-card')) { return; }
    var ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
    if (rb.left > ra.right - 10 || ra.left > rb.right - 10 || rb.top < ra.bottom - 1) { return; }
    var gap = Math.round(rb.top - ra.bottom);
    if (Math.abs(gap - spsub) > 1.5) { out.push('sub-windows one under the other are ' + gap + ' px apart instead of ' + spsub + ': "' + lab + '" / "' + ((b.querySelector('.sub-h') || b).textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24) + '"'); }
  });

  /* the lines of a window stand BETWEEN things (docs/design.md, 4c): none directly under its label (or hint, or tab bar), none at its bottom edge, none after the last row of a list unless buttons follow */
  document.querySelectorAll('.sub-card *').forEach(function (e) {
    if (!vis(e) || e.closest('dialog')) { return; }
    var cs = getComputedStyle(e), top = parseFloat(cs.borderTopWidth) > 0, bottom = parseFloat(cs.borderBottomWidth) > 0, sides = parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth);
    if (sides > 0 || !(top || bottom)) { return; }  /* a box has four sides, a line has none at its sides (a row may have one above AND one below) */
    var lab = ((e.closest('.sub-card').querySelector('.sub-h') || e).textContent || '').trim().slice(0, 24), what = e.tagName.toLowerCase() + '.' + String(e.className).split(' ').filter(Boolean).slice(0, 2).join('.') + ' "' + name(e) + '"';
    var p = e.previousElementSibling; while (p && !vis(p)) { p = p.previousElementSibling; }
    var n = e.nextElementSibling; while (n && !vis(n)) { n = n.nextElementSibling; }
    if (n && n.tagName === 'FORM') { var into = n.firstElementChild; while (into && !vis(into)) { into = into.nextElementSibling; } if (into && into.matches('.acct-fields')) { n = into; } }  /* (a form that only wraps the fields is not seen) */
    for (var fold = e.parentElement; !n && fold && fold.matches('details'); fold = fold.parentElement) { n = fold.nextElementSibling; while (n && !vis(n)) { n = n.nextElementSibling; } }  /* (the last thing of a fold: what follows the FOLD follows the line - the data of a unit, then its faults) */
    if (top && (!p || p.matches('.sub-h, .hint, .seg-tabs, h3'))) { out.push('a line directly under the label of a window ("' + lab + '"): ' + what); }
    if (bottom && !n) { out.push('a line at the bottom edge of a window ("' + lab + '"): ' + what); }
    else if (bottom && n.className !== e.className && !n.matches('.form-bar, .nm-actions, details, button, a.button, .acct-fields, .dg-codes, .empty-state, .it-in, .it-help')) { out.push('a line after the last row of a list, with no buttons after it ("' + lab + '"): ' + what); }
  });

  /* the rows of a list have the same air above and below their text (owner's order): a rule for hidden fields and the gap of a form once left three times as
     much below as above */
  document.querySelectorAll('label.sw-row').forEach(function (row) {
    if (!vis(row) || row.closest('dialog') || parseFloat(getComputedStyle(row).borderTopWidth) <= 0) { return; }
    var next = row.nextElementSibling; while (next && !vis(next)) { next = next.nextElementSibling; }
    if (!next || !next.matches('label.sw-row') || next.getBoundingClientRect().top < row.getBoundingClientRect().bottom - 2) { return; }  /* (two columns: the next one stands beside it, not under) */
    var top = Infinity, bottom = -Infinity;
    row.querySelectorAll('span, small, b').forEach(function (p) {
      if (!p.textContent.trim() || p.querySelector('input') || !p.getClientRects().length) { return; }
      var r = p.getBoundingClientRect(); top = Math.min(top, r.top); bottom = Math.max(bottom, r.bottom);
    });
    var above = top - row.getBoundingClientRect().top, below = next.getBoundingClientRect().top - bottom;
    if (isFinite(top) && Math.abs(below - above) > 5) { out.push('a row of a list has ' + Math.round(above) + ' px above its text and ' + Math.round(below) + ' px below: "' + name(row) + '"'); }
  });
  /* an explanation or a tab bar never sticks to what follows it: the field, its label, a list of facts, a button - whatever wraps it (a form, a grid, a panel of the tabs). Measured to the
     first thing a person sees under it; a line between them is its own separation (measured by the rules of the lines). */
  var seenTop = function (n) {
    var tops = [], w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT), t;
    while ((t = w.nextNode())) { if (t.textContent.trim() && vis(t.parentElement) && !t.parentElement.closest('option, .sr, .sr-only')) { var rg = document.createRange(); rg.selectNodeContents(t); var q = rg.getClientRects()[0]; if (q && q.width > 1) { tops.push(q.top); } } }
    var things = 'input:not([type=hidden]), select, textarea, button, a.button, .fld, .badge';
    Array.prototype.forEach.call((n.matches(things) ? [n] : []).concat(Array.prototype.slice.call(n.querySelectorAll(things))), function (c) { if (vis(c) && parseFloat(getComputedStyle(c).opacity) > 0.1) { tops.push(c.getBoundingClientRect().top); } });
    return tops.length ? Math.min.apply(null, tops) : null;
  };
  document.querySelectorAll('.card .hint, .sub-card .hint, .card .seg-tabs, .sub-card .seg-tabs').forEach(function (h) {
    if (!vis(h) || h.closest('dialog, [hidden]')) { return; }
    var win = h.closest('.sub-card, .card'), cur = h, n = null;
    while (cur && cur !== win && !n) { n = cur.nextElementSibling; while (n && !vis(n)) { n = n.nextElementSibling; } cur = cur.parentElement; }  /* (a hidden field in between is nothing to see) */
    if (!n || n.matches('.sw-row, .check') || parseFloat(getComputedStyle(n).borderTopWidth) > 0) { return; }
    var top = seenTop(n), hr = h.getBoundingClientRect(), nr = n.getBoundingClientRect();
    if (top === null || top < hr.top + hr.height / 2 || nr.left > hr.right - 10 || hr.left > nr.right - 10) { return; }  /* side by side */
    var air = top - hr.bottom;
    if (air < 8) { out.push((h.matches('.seg-tabs') ? 'a tab bar' : 'an explanation') + ' and what follows stick together (' + Math.round(air) + ' px): "' + name(n) + '"'); }
  });

  /* a date or a time is read whole: beside the button of its field there is room for it */
  var canvas = document.createElement('canvas').getContext('2d');
  document.querySelectorAll('.jin.pick > input[type=date], .jin.pick > input[type=time]').forEach(function (i) {
    var icon = i.parentElement.querySelector(':scope > .jin-a');
    if (!vis(i) || !icon || i.closest('dialog')) { return; }
    var cs = getComputedStyle(i); canvas.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
    var need = canvas.measureText(i.type === 'date' ? '00.00.0000' : '00:00').width, free = icon.getBoundingClientRect().left - i.getBoundingClientRect().left - parseFloat(cs.paddingLeft);
    if (need > free + 2) { out.push('a ' + i.type + ' field is too narrow, its value runs under its button (' + Math.round(free) + ' of ' + Math.round(need) + ' px): "' + i.name + '"'); }
  });

  /* above the first thing of a window stands only its padding (owner's order): a paragraph's own air once left a wide hole at the top */
  document.querySelectorAll('.card, .sub-card').forEach(function (win) {
    if (!vis(win) || win.closest('dialog, [hidden]') || win.matches('.empty-state, .dg-run')) { return; }
    var first = win.firstElementChild; while (first && !vis(first)) { first = first.nextElementSibling; }
    if (!first || first.matches('.sub-h, .empty-state, img, video, canvas, svg, .sh-art')) { return; }  /* (.sh-art: the picture of the security card stands in the middle on purpose) */
    var cs = getComputedStyle(win);
    if ((cs.display === 'flex' && cs.flexDirection.indexOf('row') === 0) || (cs.display === 'grid' && cs.alignItems === 'center')) { return; }  /* (a window that is one ROW: its parts stand in the middle of it) */
    var air = first.getBoundingClientRect().top - win.getBoundingClientRect().top - parseFloat(cs.borderTopWidth) - parseFloat(cs.paddingTop);
    if (air > 4) { out.push('a window starts ' + Math.round(air) + ' px below its own padding: "' + name(first) + '" (' + String(win.className).slice(0, 40) + ' / ' + first.tagName + '.' + String(first.className).slice(0, 40) + ')'); }
  });

  /* a line never touches a thing you fill in or tap (docs/design.md, 4b / 4c): a field, a button or a switch stands at least 8 px from every hairline above and under it -
     a line hard against the edge of a select looks like a rendering bug. Measured by GEOMETRY, window by window, never by who stands next to whom in the page: hidden
     fields, a form or a wrapper in between change nothing, and a row with a line above AND below (every switch row) is two lines. The dialogs are opened for it (below). */
  var WINDOWS_OF_LINES = '.card, .sub-card, details.eq, .tp-add, .stn-card, .rec';
  var outermost = function (e) { var w = e.closest(WINDOWS_OF_LINES), up; while (w && (up = w.parentElement.closest(WINDOWS_OF_LINES))) { w = up; } return w; };
  var THINGS = 'input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=file]), select, textarea, .fld, button, a.button, a.ghost-btn, .switch';
  function clipped(e, r) {  /* scrolled out of a list, or cut by a closed box: nobody sees it */
    for (var a = e.parentElement; a && a !== document.body; a = a.parentElement) {
      var cs = getComputedStyle(a); if (cs.overflowY === 'visible' && cs.overflowX === 'visible') { continue; }
      var q = a.getBoundingClientRect(); if (r.top < q.top - 1 || r.bottom > q.bottom + 1 || r.right <= q.left + 1 || r.left >= q.right - 1) { return true; }  /* (a tab scrolled out sideways, too) */
    }
    return false;
  }
  function lineAir(dlg, where2) {
    var winOf = function (e) { return dlg || (e.closest('dialog') ? null : outermost(e)); };
    var lines = [];
    (dlg || document.body).querySelectorAll('*').forEach(function (e) {
      var win = winOf(e);
      if (!win || e === win || !vis(e) || e.matches('hr, input, select, textarea, table, table *, .seg-tabs, .seg-tabs *')) { return; }
      var cs = getComputedStyle(e), r = e.getBoundingClientRect();
      if (parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth) > 0 || r.width < 60) { return; }
      var t = parseFloat(cs.borderTopWidth), b = parseFloat(cs.borderBottomWidth);
      if (t > 0 && cs.borderTopStyle !== 'none') { lines.push({e: e, win: win, top: r.top, bottom: r.top + t, l: r.left, r: r.right}); }
      if (b > 0 && cs.borderBottomStyle !== 'none') { lines.push({e: e, win: win, top: r.bottom - b, bottom: r.bottom, l: r.left, r: r.right}); }
    });
    var told = {};
    (dlg || document.body).querySelectorAll(THINGS).forEach(function (c) {
      var win = winOf(c), cs = getComputedStyle(c), r = c.getBoundingClientRect();
      if (!win || !vis(c) || parseFloat(cs.opacity) < 0.1 || c.matches('.fld-act') || (c.matches('input, select') && c.closest('.fld, .switch')) || clipped(c, r)) { return; }
      var field = c.matches('input, select, textarea, .fld'), kind = field ? 'field' : c.matches('.switch') ? 'switch' : 'button';
      lines.forEach(function (ln) {
        if (ln.win !== win || ln.e === c || Math.min(r.right, ln.r) - Math.max(r.left, ln.l) < 8) { return; }
        if (!field && ln.r - ln.l <= r.width + 2) { return; }  /* a button that is the row itself (a row of a menu): the line is its edge */
        var mid = (r.top + r.bottom) / 2, above = mid < ln.top, gap = above ? ln.top - r.bottom : mid > ln.bottom ? r.top - ln.bottom : null;
        if (gap === null || gap <= -6 || gap >= 7.5) { return; }
        var row = ln.e.tagName.toLowerCase() + '.' + String(ln.e.className).split(' ').filter(Boolean).slice(0, 2).join('.');
        var text = (field ? 'a line touches the field ' + (above ? 'above' : 'under') + ' it' : 'a ' + kind + ' sits on the line ' + (above ? 'under' : 'above') + ' it')
          + ' (' + Math.round(gap) + ' px' + where2 + '): ' + row + ' "' + (name(c) || c.getAttribute('name') || c.className) + '"';
        var once = kind + above + row;  /* (the same row of a long list is told once) */
        if (!told[once]) { told[once] = 1; out.push(text); }
      });
    });
  }
  lineAir(null, '');

  /* a line never sits on the label of a field (docs/design.md, 4b): the label of a field stands at least 8 px (--sp-field - 6) under the line above it - the line under a switch row,
     the line that begins a row - or it reads as glued to it */
  function labelOnLine(dlg) {
    var lines = [], inside = function (sel) { return (dlg || document).querySelectorAll(dlg ? sel : WINDOWS_OF_LINES.split(', ').map(function (w) { return w + ' ' + sel; }).join(', ')); };
    inside('*').forEach(function (e) {
      if (!vis(e) || (!dlg && e.closest('dialog'))) { return; }
      var cs = getComputedStyle(e), r = e.getBoundingClientRect();
      if (parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth) > 0 || e.matches('hr, summary, .seg-tabs, .seg-tabs *, table, td, th, tr, thead, tbody')) { return; }
      if (parseFloat(cs.borderBottomWidth) > 0) { lines.push([r.bottom, r.left, r.right]); }
      if (parseFloat(cs.borderTopWidth) > 0) { lines.push([r.top, r.left, r.right]); }
    });
    inside('label').forEach(function (lab) {
      if (!vis(lab) || (!dlg && lab.closest('dialog')) || lab.matches('.nm-row, .sp, .check, .fn-row, .media-pick, .photo-drop, .switch') || !lab.querySelector('input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select, textarea')) { return; }
      var r = lab.getBoundingClientRect(), own = getComputedStyle(lab), inner = r.top + (parseFloat(own.borderTopWidth) || 0) + (parseFloat(own.paddingTop) || 0);  /* where the words start, not the box */
      lines.forEach(function (ln) {
        var gap = inner - ln[0];
        if (gap >= -0.5 && gap < 8 && ln[1] <= r.right - 10 && ln[2] >= r.left + 10) { out.push('a line sits on the label of a field (' + Math.round(gap * 10) / 10 + ' px under it): "' + name(lab) + '"'); }
      });
    });
  }
  labelOnLine(null);

  /* an explanation hangs (docs/design.md, 4c): the info symbol is in a column of its own and a line that wraps begins exactly where the first one does */
  document.querySelectorAll('p.hint').forEach(function (h) {
    var ic = h.firstElementChild;
    if (!ic || !ic.matches('svg.ico') || !vis(h) || h.closest('dialog:not([open]), [hidden]')) { return; }
    if (getComputedStyle(ic).position !== 'absolute') { out.push('an explanation keeps its symbol in the line (a line that wraps runs under it, or a centred one drifts from it) - hang the symbol or make it the info tile: "' + name(h) + '"'); return; }
    var lefts = {}, tw = document.createTreeWalker(h, NodeFilter.SHOW_TEXT), n;
    while ((n = tw.nextNode())) {
      if (!n.textContent.trim()) { continue; }
      var rg = document.createRange(); rg.selectNodeContents(n);
      Array.prototype.forEach.call(rg.getClientRects(), function (q) { if (q.width < 2) { return; } var k = Math.round(q.top / 6); lefts[k] = lefts[k] === undefined ? q.left : Math.min(lefts[k], q.left); });
    }
    var keys = Object.keys(lefts).map(Number).sort(function (a, b) { return a - b; });
    if (keys.length < 2) { return; }
    keys.slice(1).forEach(function (k) {
      if (Math.abs(lefts[k] - lefts[keys[0]]) > 1.5) { out.push('the text of an explanation does not hang (a line that wraps begins ' + Math.round(lefts[k] - lefts[keys[0]]) + ' px from where the first one does): "' + name(h) + '"'); }
    });
  });

  /* NO LINE OF TEXT RUNS UNDER THE SYMBOL IN FRONT OF IT (docs/design.md, 4c - inside a window and outside of one, an info bar, a notice, a heading, whatever it is): when a symbol stands in front of the
     first line of a text, every later line begins where that first line's text begins - never at the left edge under the symbol. (A symbol ABOVE its text, as in an empty state, is not in front of the first line.) */
  (function () {
    var seen = new Set();
    document.querySelectorAll('svg.ico').forEach(function (ic) {
      var host = ic.parentElement;
      if (!host || seen.has(host) || !vis(ic) || ic.closest('dialog:not([open]), [hidden], template') || host.closest('svg')) { return; }
      var hcs = getComputedStyle(host);
      /* a row that does not wrap (flex) or a grid keeps the symbol in a column of its own: what wraps, wraps inside its own column, beside the symbol */
      if (/grid/.test(hcs.display) || (/flex/.test(hcs.display) && hcs.flexWrap === 'nowrap')) { return; }
      var tops = {}, tw = document.createTreeWalker(host, NodeFilter.SHOW_TEXT), n;
      while ((n = tw.nextNode())) {
        if (!n.textContent.trim() || n.parentElement.closest('svg, .sr, .sr-only, script, style')) { continue; }
        var rg = document.createRange(); rg.selectNodeContents(n);
        Array.prototype.forEach.call(rg.getClientRects(), function (q) { if (q.width < 2 || q.height < 4) { return; } var k = Math.round(q.top / 6); tops[k] = tops[k] === undefined ? q.left : Math.min(tops[k], q.left); });
      }
      var keys = Object.keys(tops).map(Number).sort(function (a, b) { return a - b; });
      if (keys.length < 2) { return; }
      var ib = ic.getBoundingClientRect(), first = tops[keys[0]], first_top = keys[0] * 6;
      if (Math.abs(ib.top - first_top) > 14 || first < ib.left - 1) { return; }  /* the symbol is not in front of the first line */
      var bad = keys.slice(1).filter(function (k) { return tops[k] < first - 2; });
      if (!bad.length) { return; }
      seen.add(host);
      out.push('a line of text runs under the symbol in front of it (it begins ' + Math.round(first - tops[bad[0]]) + ' px left of where the first line does): "' + name(host) + '" (' + host.tagName.toLowerCase() + '.' + String(host.className).split(' ').slice(0, 2).join('.') + ')');
    });
  })();

  /* a symbol stands the same distance from its text everywhere (docs/design.md, Tokens: --ico-slot and --ico-gap): the symbol of a heading, of an explanation and of a notice, whatever the page.
     An explanation ABOVE A LIST OF ROWS stands on the grid of the rows instead (--row-gap): its symbol is centred over their symbol chips and its text begins where their titles begin. */
  var cssvar = function (name, fallback) { return parseFloat(getComputedStyle(document.documentElement).getPropertyValue(name)) || fallback; };
  var ICO_SLOT = cssvar('--ico-slot', 20), ICO_GAP = cssvar('--ico-gap', 10), ROW_GAP = cssvar('--row-gap', 12), MI_GAP = cssvar('--mi-gap', 14);
  function textLeft(host) {
    var w = document.createTreeWalker(host, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) {
      if (!n.textContent.trim() || n.parentElement.closest('.sr, .sr-only')) { continue; }
      var at = n.textContent.search(/\S/), rg = document.createRange();
      rg.setStart(n, at); rg.setEnd(n, at + 1);
      var q = rg.getBoundingClientRect();
      if (q.width > 0) { return q.left; }
    }
    return null;
  }
  function listBelow(h) {  /* the list of rows the notice stands above: the one right after it, or - for the introduction under the header - the first one of the page */
    if (!h.matches('.notice')) { return null; }
    if (h.nextElementSibling && h.nextElementSibling.matches('.fn-list, .mgroup')) { return h.nextElementSibling; }  /* the guide's lists and a list group (the first steps on Home) */
    return h.closest('.notice-slot') ? document.querySelector('main .fn-list') : null;
  }
  document.querySelectorAll('main h2, main h3, main p.hint, main .notice').forEach(function (h) {
    if (!vis(h) || h.closest('dialog:not([open]), [hidden], .page-head, .wd, .lm-detail, .lmz-detail')) { return; }
    var ic = h.matches('.notice') ? (h.querySelector(':scope > svg.ico, :scope > span:first-child > svg.ico')) : h.firstElementChild;
    if (!ic || !ic.matches('svg.ico') || !vis(ic)) { return; }
    var tl = textLeft(h), ib = ic.getBoundingClientRect(), hb = h.getBoundingClientRect(), list = listBelow(h), row = list && list.querySelector('.fn-row, .mi');
    if (tl === null || getComputedStyle(h).textAlign === 'center' && h.matches('p.hint')) { return; }
    var gap = getComputedStyle(ic).position === 'absolute' ? tl - (hb.left + ICO_SLOT) : tl - ib.right;  /* a hanging symbol (an explanation) stands in its slot; the others in front of their text */
    var want = row ? (row.matches('.mi') ? MI_GAP : ROW_GAP) : ICO_GAP;
    if (Math.abs(gap - want) > 1.5) { out.push('a symbol stands ' + Math.round(gap * 10) / 10 + ' px from its text (the design says ' + want + '): "' + name(h) + '" (' + h.tagName.toLowerCase() + '.' + String(h.className).split(' ').slice(0, 2).join('.') + ')'); }
    var chip = row && row.querySelector('.mi-ic'), title = row && row.querySelector('.fn-t, .mi-t'), lead = title ? textLeft(title) : null;
    if (chip && lead !== null) {
      var cb = chip.getBoundingClientRect(), off = (ib.left + ib.right) / 2 - (cb.left + cb.right) / 2;
      if (Math.abs(off) > 1.5 || Math.abs(tl - lead) > 1.5) { out.push('an explanation above a list does not stand on the grid of its rows (symbol ' + Math.round(off * 10) / 10 + ' px, text ' + Math.round((tl - lead) * 10) / 10 + ' px off): "' + name(h) + '"'); }
    }
  });

  /* what explains a list of rows with symbol chips is the info tile (docs/design.md, "Explanation above a list"): never a bare line of text with a symbol standing over a list on the page itself.
     (Inside a card the explanation is the one sentence at the top of its window - the rule above.) */
  document.querySelectorAll('main .mgroup, main .fn-list').forEach(function (list) {
    if (!vis(list) || list.closest('dialog:not([open]), [hidden], .card, .sub-card, .wd, .notice')) { return; }
    var before = list.previousElementSibling;
    if (before && before.matches('p.hint, p.muted, span.hint') && vis(before)) { out.push('a bare line of text explains a list of rows - the explanation above a list is the info tile (.notice.info): "' + name(before) + '"'); }
  });

  /* a status tile is padded the same above and below (docs/design.md, status tile): its content stands in the middle - no empty row under it */
  document.querySelectorAll('.sh').forEach(function (t) {
    if (!vis(t) || t.closest('dialog, [hidden]')) { return; }
    var flat = function (el) { return Array.prototype.concat.apply([], Array.prototype.map.call(el.children, function (k) { return getComputedStyle(k).display === 'contents' ? flat(k) : [k]; })); };  /* (a box that is display: contents has no rectangle of its own: its children count) */
    var kids = flat(t).filter(vis);
    if (!kids.length) { return; }
    var tr = t.getBoundingClientRect(), cs = getComputedStyle(t), rd = function (x) { return Math.round(x * 10) / 10; };
    var above = Math.min.apply(null, kids.map(function (k) { return k.getBoundingClientRect().top; })) - tr.top - (parseFloat(cs.borderTopWidth) || 0);
    var below = tr.bottom - (parseFloat(cs.borderBottomWidth) || 0) - Math.max.apply(null, kids.map(function (k) { return k.getBoundingClientRect().bottom; }));
    if (Math.abs(above - below) > 1.5) { out.push('a status tile is not padded the same above and below (' + rd(above) + ' px above, ' + rd(below) + ' px below): "' + name(t.querySelector('.sh-title') || t) + '"'); }
  });

  /* a line runs through the WHOLE window (docs/design.md, 4c): a hairline that separates rows or parts of a card, a sub-window or a popup reaches both edges of it - never only as wide as the text */
  document.querySelectorAll('.card *, .sub-card *, dialog.vsw *, .tp-add *, .eq-edit *').forEach(function (e) {
    if (!vis(e)) { return; }
    var cs = getComputedStyle(e), t = parseFloat(cs.borderTopWidth) > 0, b = parseFloat(cs.borderBottomWidth) > 0;
    if ((!t && !b) || parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth) > 0 || e.matches('hr, summary, .seg-tabs, .seg-tabs *, table, td, th, tr, thead, tbody')) { return; }  /* a line has ONE horizontal side and no vertical one */
    var win = null, up = e.parentElement;  /* the window of a line: the nearest card, sub-window, popup or framed box (a label, a table box) around it */
    while (up && up !== document.body) {
      var uc = getComputedStyle(up);
      if (up.matches('.card, .sub-card, dialog.vsw, .eq-edit') || (['Top', 'Bottom', 'Left', 'Right'].every(function (s) { return parseFloat(uc['border' + s + 'Width']) > 0; }) && uc.borderTopStyle !== 'none')) { win = up; break; }
      up = up.parentElement;
    }
    if (win && win.matches('.eq-edit') && win.parentElement && win.parentElement.closest('.tp-add')) { win = win.parentElement.closest('.tp-add'); }  /* the form of the panel of a new entry sits INSIDE the panel: its lines run through the panel */
    if (!win || !vis(win)) { return; }
    var r = e.getBoundingClientRect(), w = win.getBoundingClientRect(), wcs = getComputedStyle(win), bl = parseFloat(wcs.borderLeftWidth) || 0, br = parseFloat(wcs.borderRightWidth) || 0;
    var strip = win.querySelector(':scope > .it-top > .grip');  /* a row with a strip along its whole left side to move it: the strip IS that edge, a line begins there */
    if (strip && strip.getBoundingClientRect().height > w.height - 4) { bl += strip.getBoundingClientRect().width; }
    if (r.width < w.width * 0.5) { return; }  /* a short thing with an edge is not a divider of the window */
    if (Math.abs(r.left - (w.left + bl)) > 1.5 || Math.abs((w.right - br) - r.right) > 1.5) {
      out.push('a line does not run through the whole window (' + Math.round(r.left - w.left - bl) + ' px from the left, ' + Math.round(w.right - br - r.right) + ' px from the right): ' + e.tagName.toLowerCase() + '.' + String(e.className).split(' ').filter(Boolean).slice(0, 2).join('.') + ' "' + name(e) + '"');
    }
  });

  /* the lines and the buttons of EVERY window (card, sub-window, popup): no line directly under its heading, none at its bottom edge, and the buttons that save stand at the very bottom (docs/design.md, 4c) */
  document.querySelectorAll('.card, .sub-card').forEach(function (win) {
    if (!vis(win) || win.closest('dialog, [hidden]')) { return; }
    var wr = win.getBoundingClientRect(), wcs = getComputedStyle(win), inner = wr.bottom - (parseFloat(wcs.borderBottomWidth) || 0) - (parseFloat(wcs.paddingBottom) || 0), title = ((win.querySelector('h2, .sub-h') || win).textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24);
    win.querySelectorAll('*').forEach(function (e) {
      if (!vis(e) || e.closest('dialog') || e.closest('.sub-card') !== (win.matches('.sub-card') ? win : e.closest('.sub-card')) && false) { return; }
      var cs = getComputedStyle(e), t = parseFloat(cs.borderTopWidth) > 0, b = parseFloat(cs.borderBottomWidth) > 0;
      if ((!t && !b) || parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth) > 0 || e.matches('hr, summary, .seg-tabs, .seg-tabs *, table, td, th, tr, thead, tbody')) { return; }
      var r = e.getBoundingClientRect(), what = e.tagName.toLowerCase() + '.' + String(e.className).split(' ').filter(Boolean).slice(0, 2).join('.') + ' "' + name(e) + '"';
      if (r.width < wr.width * 0.5) { return; }
      var p = e.previousElementSibling; while (p && !vis(p)) { p = p.previousElementSibling; }
      if (t && p && p.matches('h2, h3, .sub-h') && !e.closest('.sub-card') === !win.matches('.sub-card')) { out.push('a line directly under the heading of a window ("' + title + '"): ' + what); }
      if (b && inner - r.bottom <= 1.5) { out.push('a line at the bottom edge of a window ("' + title + '"): ' + what); }
    });
    win.querySelectorAll('.form-bar').forEach(function (bar) {
      if (!vis(bar) || bar.closest('dialog') || !bar.querySelector('button.primary')) { return; }
      var rec = bar.closest('.rec'); if (bar.closest('.sub-card, .card') !== win || (rec && win.contains(rec))) { return; }  /* (the form of a record ends its record, not the card around the list) */
      var gap = inner - bar.getBoundingClientRect().bottom;
      if (gap > 6) { out.push('the buttons that save are not at the very bottom of their window ("' + title + '", ' + Math.round(gap) + ' px of other things below): ' + name(bar)); }
    });
  });

  /* explanations stand at the TOP of their window, with the info symbol (docs/design.md, 4c): a hint paragraph is never below the content (rows, fields, buttons) of its window, and it begins with the info symbol */
  var INFO = '__INFO_PATH__';
  document.querySelectorAll('.card p.hint, .sub-card p.hint').forEach(function (h) {
    if (!vis(h) || h.closest('dialog, [hidden], .lm-detail, .lmz-detail') || !(h.textContent || '').trim()) { return; }
    var win = h.closest('.sub-card, .card'), title = ((win.querySelector('h2, .sub-h') || win).textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24), svg = h.querySelector('svg path');
    if (!svg || svg.getAttribute('d') !== INFO) { out.push('an explanation has no info symbol in front ("' + title + '"): "' + name(h) + '"'); }
    if (h.parentElement && h.parentElement.matches('.set-sec, .set-fold')) { return; }  /* a heading of a settings page (a section, a fold) is a part of its own: its explanation stands directly under ITS heading */
    var before = Array.prototype.slice.call(win.querySelectorAll('input:not([type=hidden]), select, textarea, .fld, button, .nm-row, .mk-field, .form-bar, .switch')).filter(function (x) { return vis(x) && !x.closest('dialog') && !x.closest('summary') && x.closest('.sub-card, .card') === win && (x.compareDocumentPosition(h) & Node.DOCUMENT_POSITION_FOLLOWING); });
    if (before.length) { out.push('an explanation stands below the content of its window, not at the top ("' + title + '"): "' + name(h) + '"'); }
  });

  /* ONE explanation with the info symbol per window (docs/design.md, 4c): at the top of a window (before anything to touch) there is one such sentence - two are put together, or only the one that applies is shown */
  document.querySelectorAll('.card, .sub-card').forEach(function (win) {
    if (!vis(win) || win.closest('dialog, [hidden], .lm-detail, .lmz-detail')) { return; }
    var first = Array.prototype.slice.call(win.querySelectorAll('input:not([type=hidden]), select, textarea, button, .nm-row, .mk-field, .fld, .switch, a.button')).filter(vis)[0];
    var hints = Array.prototype.slice.call(win.querySelectorAll('p.hint')).filter(function (p) {
      var s = p.querySelector('svg path');
      return vis(p) && (p.textContent || '').trim() && s && s.getAttribute('d') === INFO && p.closest('.card, .sub-card') === win && !p.closest('.addon-field, .nm-thr, details') && (!first || (p.compareDocumentPosition(first) & Node.DOCUMENT_POSITION_FOLLOWING));
    });
    if (hints.length > 1) { out.push('a window shows ' + hints.length + ' explanations with an info symbol at its top - put them together into one ("' + ((win.querySelector('h2, .sub-h') || win).textContent || '').trim().replace(/\s+/g, ' ').slice(0, 30) + '")'); }
  });

  /* a switch that ends its card: its text stands in the middle between the line above it and the edge of the card (not more air below than above) */
  document.querySelectorAll('.card').forEach(function (c) {
    if (!vis(c) || c.closest('dialog, [hidden]')) { return; }
    var row = c.querySelector(':scope > label.nm-row.sw-row:last-child, :scope > form:last-child > label.nm-row.sw-row:last-child');
    if (!row || !vis(row) || parseFloat(getComputedStyle(row).borderTopWidth) < 1) { return; }
    var tr = row.querySelector('.nm-t').getBoundingClientRect(), rr = row.getBoundingClientRect(), cr = c.getBoundingClientRect(), cs = getComputedStyle(c);
    var above = tr.top - rr.top - 1, below = cr.bottom - parseFloat(cs.borderBottomWidth) - tr.bottom;
    if (Math.abs(above - below) > 3) { out.push('the text of a switch at the end of a card is not centred between its line and the card edge (' + Math.round(above) + ' px above, ' + Math.round(below) + ' px below): "' + name(row) + '"'); }
  });

  /* rows that stand directly one under the other have a line between them (docs/design.md, 4c): a missing line is a rendering bug the eye sees at once */
  (function () {
    var ROWS = '.nm-row, .rg-row, .about-row, .icon-row, .odo-hrow, .ifc-row, .addon-value, .tpl-row, .acct-users > li, .lm-tiles > li, .wa-list > .mk-field, .sub-card .mk-field';
    var rows = Array.prototype.slice.call(document.querySelectorAll('.card ' + ROWS.split(',').join(', .card '))).filter(function (r) { return vis(r) && !r.closest('dialog, [hidden]'); });
    var seenPair = {};
    rows.forEach(function (a) {
      var ra = a.getBoundingClientRect();
      rows.forEach(function (b) {
        if (a === b || a.contains(b) || b.contains(a)) { return; }
        var rb = b.getBoundingClientRect();
        if (Math.abs(rb.top - ra.bottom) > 3 || rb.left > ra.right - 10 || ra.left > rb.right - 10) { return; }  /* b stands right under a */
        var bt = parseFloat(getComputedStyle(b).borderTopWidth) > 0, ab = parseFloat(getComputedStyle(a).borderBottomWidth) > 0;
        if (bt || ab) { return; }
        var key = name(a) + '|' + name(b);
        if (seenPair[key]) { return; } seenPair[key] = 1;
        var win = a.closest('.sub-card, .card'), title = ((win.querySelector('h2, .sub-h') || win).textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24);
        out.push('two rows one under the other have no line between them ("' + title + '"): "' + name(a) + '" / "' + name(b) + '"');
      });
    });
  })();

  /* ONE line between two things (docs/design.md, 4c - the owner's rule): the line under a row and the line above the next one are THE SAME line. Two lines with only air between them
     (a strip) or lines that touch (a line of two pixels) are a rendering bug the eye sees at once. */
  function oneLine(dlg) {
    function seeThrough(c) { var m = /^rgba\(.*,\s*([0-9.]+)\)$/.exec(c); return m ? parseFloat(m[1]) : 1; }  /* the alpha of a line colour: a see-through line drawn twice on one pixel shows darker */
    var lines = [];
    (dlg ? dlg.querySelectorAll('*') : document.querySelectorAll('.card *, .sub-card *, .mgroup *, .rec *, .tp-add *, .eq-edit *')).forEach(function (e) {
      if (!vis(e) || (!dlg && e.closest('dialog')) || e.closest('[hidden]') || e.matches('hr, table, td, th, tr, thead, tbody, summary, input, select, textarea, .seg-tabs, .seg-tabs *')) { return; }
      var cs = getComputedStyle(e);
      if (parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth) > 0) { return; }  /* a line has ONE horizontal side and no vertical one */
      var r = e.getBoundingClientRect(), t = parseFloat(cs.borderTopWidth) > 0 && cs.borderTopStyle !== 'none', b = parseFloat(cs.borderBottomWidth) > 0 && cs.borderBottomStyle !== 'none';
      if (r.width < 60) { return; }
      if (t) { lines.push({e: e, y: r.top, l: r.left, r: r.right, a: seeThrough(cs.borderTopColor), i: lines.length}); }
      if (b) { lines.push({e: e, y: r.bottom - parseFloat(cs.borderBottomWidth), l: r.left, r: r.right, a: seeThrough(cs.borderBottomColor), i: lines.length}); }
    });
    var seen = {}, scroll0 = window.scrollY;
    function titleOf(e) { var w = e.closest('.sub-card, .card, .mgroup, .rec, dialog') || document.body; return ((w.querySelector('h2, .sub-h') || w).textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24); }
    function probe(px, py) {
      if (dlg) { return Array.prototype.filter.call(dlg.querySelectorAll('*'), function (el) { var q = el.getBoundingClientRect(); return q.left <= px && q.right >= px && q.top <= py && q.bottom >= py; }); }  /* (a dialog scrolls in itself: its points are not asked of the screen) */  /* what is at a point of the page: a point below the first screen is brought into view first (elementsFromPoint only sees the screen) */
      window.scrollTo({top: Math.max(0, scroll0 + py - window.innerHeight / 2), behavior: 'instant'});
      var found = document.elementsFromPoint(px, py + scroll0 - window.scrollY);
      window.scrollTo({top: scroll0, behavior: 'instant'});
      return found;
    }
    function content(el) { return Array.prototype.some.call(el.childNodes, function (n) { return n.nodeType === 3 && n.textContent.trim(); }) || el.matches('input, select, textarea, button, svg, img, canvas, .switch, a, .empty-state, .flash'); }  /* (a status block or a note between two rows is something: the lines above and below it are not a strip of air) */
    lines.forEach(function (a) {
      lines.forEach(function (b) {
        var d = b.y - a.y;
        if (a.i < b.i && a.e !== b.e && Math.abs(d) < 0.5 && a.a < 0.98 && b.a < 0.98) {  /* two see-through lines on the very same pixel (the bottom of one row over the top of the next): they add up to a darker one - ONE line is drawn ONCE (docs/design.md, 4c) */
          var ov0 = Math.min(a.r, b.r) - Math.max(a.l, b.l), key0 = 'on|' + Math.round(a.y) + '|' + Math.round(a.l);
          if (ov0 >= 0.5 * Math.min(a.r - a.l, b.r - b.l) && !seen[key0]) {
            seen[key0] = 1;
            out.push('two lines on one pixel, they add up to a darker one ("' + titleOf(a.e) + '"): "' + name(a.e) + '" / "' + name(b.e) + '"');
          }
          return;
        }
        if (a === b || a.e === b.e || d < 0.9 || d > 36) { return; }
        var ov = Math.min(a.r, b.r) - Math.max(a.l, b.l);
        if (ov < 0.5 * Math.min(a.r - a.l, b.r - b.l)) { return; }
        var x = (Math.max(a.l, b.l) + Math.min(a.r, b.r)) / 2, filled = false;
        [0.25, 0.5, 0.75].forEach(function (f) {
          var px = Math.max(a.l, b.l) + ov * f, py = (a.y + b.y) / 2 + 0.5;
          if (d > 2.5) { probe(px, py).forEach(function (el) { if (content(el)) { filled = true; } }); }
        });
        if (filled) { return; }
        var key = Math.round(a.y) + '|' + Math.round(b.y) + '|' + Math.round(a.l), title = titleOf(a.e);
        if (seen[key]) { return; } seen[key] = 1;
        out.push('two lines with nothing between them (' + (d > 2.5 ? Math.round(d) + ' px apart' : 'they touch: a line of two pixels') + ') ("' + title + '"): "' + name(a.e) + '" / "' + name(b.e) + '"');
      });
    });
  }
  oneLine(null);

  /* every control is drawn by the design (docs/design.md, "Form controls"): no slider, round choice, tick box or colour in the look of the browser, no field with the browser's own frame */
  document.querySelectorAll('input, select, textarea').forEach(function (e) {
    var t = (e.getAttribute('type') || 'text').toLowerCase();
    if (!vis(e) || e.closest('dialog, [hidden]') || ['hidden', 'file', 'submit', 'button', 'reset', 'image'].indexOf(t) >= 0) { return; }
    var cs = getComputedStyle(e), look = cs.appearance || cs.webkitAppearance;
    if (parseFloat(cs.opacity) < 0.1 || (cs.position === 'absolute' && e.getBoundingClientRect().width < 6)) { return; }  /* (a real input that a custom control hides behind its own drawing) */
    var what = t + ' "' + (e.getAttribute('name') || e.id || name(e)) + '"';
    if (['range', 'radio', 'checkbox', 'color'].indexOf(t) >= 0 && look !== 'none') { out.push('a control is drawn by the browser, not by the design: ' + what); }
    else if (['range', 'radio', 'checkbox', 'color'].indexOf(t) < 0 && (cs.borderTopStyle === 'inset' || cs.borderTopStyle === 'outset' || cs.borderTopStyle === 'groove' || cs.borderTopStyle === 'ridge')) { out.push('a field has the frame of the browser, not of the design: ' + what); }
  });

  /* EVERY (?) stands at the right end of its row, in the middle of its height (docs/design.md, "Help link"): in the title of a window, in the band of a sub-window, in the info tile on top of a
     page, at the end of a hint and of a label - never behind a word, never alone on a line of its own. The right end is the edge of the content of its window (card, sub-window, tile, dialog),
     the middle that of the block it belongs to (the heading, the whole text of a hint). */
  document.querySelectorAll('.help-link').forEach(function (a) {
    if (!vis(a) || a.closest('[hidden]')) { return; }
    var host = a.parentElement, hr = host.getBoundingClientRect(), g = (a.querySelector('svg') || a).getBoundingClientRect();
    var win = a.closest('.notice, .sub-card, .card, .addon-dlg-body, dialog, main') || host, wr = win.getBoundingClientRect(), ws = getComputedStyle(win);  /* a hint that stands on the page itself: its right end is the edge of the page content */
    var edge = wr.right - (parseFloat(ws.paddingRight) || 0) - (parseFloat(ws.borderRightWidth) || 0), dx = edge - g.right, dy = (g.top + g.height / 2) - (hr.top + hr.height / 2);
    var what = (host.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 30);
    if (Math.abs(dx) > 3) { out.push('a (?) is not at the right end of its window (' + Math.round(dx) + ' px off): "' + what + '"'); }
    if (Math.abs(dy) > 1.5) { out.push('a (?) is not in the middle of the height of its row (' + dy.toFixed(1) + ' px off): "' + what + '"'); }
  });

  /* every window of the settings begins with a short explanation (docs/design.md, 4c): an info line right under its heading, before anything to touch - or, where the manual explains the window, the (?) in its title instead */
  if (location.pathname.indexOf('/settings/') === 0) {
    document.querySelectorAll('.card').forEach(function (c) {
      var h = c.querySelector(':scope > h2');
      if (!h || !vis(c) || c.closest('dialog, [hidden]')) { return; }
      var hint = Array.prototype.slice.call(c.querySelectorAll(':scope > p.hint')).filter(function (p) { return vis(p) && (p.textContent || '').trim(); })[0];
      var ctl = c.querySelector('input:not([type=hidden]), select, textarea, .fld, button, .nm-row, .mk-field, .form-bar, .switch, .sub-card, .season-pick');
      var helped = !!h.querySelector('.help-link');  /* the (?) of the manual stands for the explanation */
      if (!hint ? !helped : (ctl && !(hint.compareDocumentPosition(ctl) & Node.DOCUMENT_POSITION_FOLLOWING))) { out.push('a window has no short explanation at its top and no (?) in its title ("' + (h.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 30) + '")'); }
    });
  }

  var groups = new Map();
  ctl.forEach(function (e) { var p = e.parentElement; if (!groups.has(p)) { groups.set(p, []); } groups.get(p).push(e); });
  groups.forEach(function (list, p) {
    if (list.length < 2 || p.matches('.addon-bar:is(.fb3, .fb4, .fb5, .fb6, .fb7, .fb8, .fb9)')) { return; }  /* a tile bar with three or more extra buttons takes a second line on a phone on purpose: better than a button cut off */
    var tops = list.map(function (e) { return e.getBoundingClientRect().top; }), hs = list.map(function (e) { return Math.round(e.getBoundingClientRect().height); });
    var names = list.map(name).join(' | ');
    if (Math.max.apply(null, tops) - Math.min.apply(null, tops) > 6) { out.push('a row of buttons is on several lines: ' + names + ' (in ' + where(list[0]) + ')'); }
    else if (Math.max.apply(null, hs) - Math.min.apply(null, hs) > 2) { out.push('the buttons of a row are not the same height: ' + list.map(function (e) { return name(e) + ' ' + Math.round(e.getBoundingClientRect().height); }).join(' | ')); }
  });

  var cards = new Map();
  document.querySelectorAll('button.primary, a.primary, .button.primary').forEach(function (e) {
    if (!vis(e) || e.closest(SKIP)) { return; }
    var c = e.closest('.card, form, section') || document.body;
    cards.set(c, (cards.get(c) || []).concat([name(e)]));
  });
  cards.forEach(function (v, c) { if (v.length > 1) { out.push('more than one main action in one card: ' + v.join(' | ')); } });

  function barsRight(root) {
  root.querySelectorAll('.form-bar').forEach(function (bar) {
    var items = Array.prototype.filter.call(bar.querySelectorAll('button, a.button, a.ghost-btn'), vis);
    if (!items.length) { return; }
    var s = getComputedStyle(bar), last = items[items.length - 1].getBoundingClientRect(), br = bar.getBoundingClientRect();
    var right = br.right - (parseFloat(s.paddingRight) || 0);
    if (s.justifyContent !== 'space-between' && Math.abs(right - last.right) > 3) { out.push('the buttons of a form bar are not bottom right: "' + name(items[items.length - 1]) + '" is ' + Math.round(right - last.right) + ' px off'); }
  });
  }
  barsRight(document);

  document.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea').forEach(function (e) {
    if (!vis(e) || e.closest(SKIP)) { return; }
    if (!(e.labels && e.labels.length) && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') && !e.getAttribute('title') && !e.closest('label')) {
      out.push('a field without a label: ' + e.tagName.toLowerCase() + '[' + (e.name || e.type) + '] (in ' + where(e) + ')');
    }
  });
  /* a switch is always the LAST thing at the right end of its row, like the settings of an iPhone - never on the left, never with a label or button
     to its right (docs/design.md, "Switch"); the row is the switch row, the line of a list or the label around it */
  document.querySelectorAll('.switch').forEach(function (sw) {
    if (!vis(sw)) { return; }
    var row = sw.closest('.nm-row, .sw-row, .navrow, .fn-row, [data-sort-item], li') || sw.parentElement, rr = row.getBoundingClientRect(), sr = sw.getBoundingClientRect();
    var label = (row.textContent || sw.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 24);
    if (rr.right - sr.right > 28) { out.push('a switch is not at the right end of its row (' + Math.round(rr.right - sr.right) + ' px from it): "' + label + '"'); return; }
    var beside = Array.prototype.some.call(row.querySelectorAll('*'), function (e) {
      return !sw.contains(e) && !e.contains(sw) && vis(e) && e.getBoundingClientRect().left >= sr.right - 1 && (e.matches('button, a, input, select') || (e.children.length === 0 && (e.textContent || '').trim()));
    });
    if (beside) { out.push('something stands to the right of a switch: "' + label + '"'); }
  });
  /* the bar at the bottom of a plugin tile: every button lies inside it and inside the tile - nothing is cut off at either side, however many
     buttons and downloads the plugin has (a tile never grows wider than the page either) */
  document.querySelectorAll('.addon-bar').forEach(function (bar) {
    if (!vis(bar)) { return; }
    var tile = bar.closest('.card') || bar, tr = tile.getBoundingClientRect();
    Array.prototype.forEach.call(bar.querySelectorAll('a.button, button, summary'), function (b) {
      if (!vis(b)) { return; }
      var r = b.getBoundingClientRect();
      if (r.left < tr.left - 0.5 || r.right > tr.right + 0.5) { out.push('a button of a tile bar lies outside its tile: "' + (name(b) || b.getAttribute('aria-label') || b.className) + '" (' + Math.round(Math.min(r.left - tr.left, 0) + Math.max(r.right - tr.right, 0)) + ' px)'); }
    });
    if (bar.scrollWidth > bar.clientWidth + 1) { out.push('the bar of a tile is wider than the tile (' + (bar.scrollWidth - bar.clientWidth) + ' px)'); }
  });
  /* every button lies inside the box it belongs to (a card, the panel of a new entry, a record): nothing sticks out at the left or the right. A light button that
     is as wide as its bar and has a neighbour pushes the row out of the card - the Cancel button of the form of a new fill-up did, and no check opened that panel */
  var BOXES = '.card, .tp-add, .stn-card, .rec, .msg-card, .sub-card, .notice';
  document.querySelectorAll('button, a.button, a.ghost-btn').forEach(function (b) {
    if (!vis(b) || b.closest('.addon-bar, .tabbar, .page-head, .more-pane, nav, .wd-ctl')) { return; }
    var pos = getComputedStyle(b).position, box = b.closest(BOXES);
    if (pos === 'fixed' || pos === 'absolute' || !box || !vis(box)) { return; }
    for (var p = b.parentElement; p && p !== box; p = p.parentElement) { var ov = getComputedStyle(p).overflowX; if (ov === 'auto' || ov === 'scroll') { return; } }  /* a row that scrolls sideways on purpose */
    var r = b.getBoundingClientRect(), br = box.getBoundingClientRect();
    if (r.width > 1 && (r.left < br.left - 0.5 || r.right > br.right + 0.5)) {
      out.push('a button lies outside its box (' + Math.round(Math.min(r.left - br.left, 0) + Math.max(r.right - br.right, 0)) + ' px): "' + (name(b) || b.getAttribute('aria-label') || b.className) + '" in ' + ident(box));
    }
  });
  /* a thing with a background - or a thing you tap (the tap highlight of a phone is the rectangle of what you tap) - that fills a corner of a rounded
     box has the same corners, or square corners poke out of the round ones */
  function rad(s) { return Math.max(parseFloat(s.borderTopLeftRadius) || 0, parseFloat(s.borderTopRightRadius) || 0, parseFloat(s.borderBottomLeftRadius) || 0, parseFloat(s.borderBottomRightRadius) || 0); }
  function transparent(c) { return !c || c === 'transparent' || /rgba\(.*,\s*0\)$/.test(c); }
  document.querySelectorAll('body *').forEach(function (e) {
    if (!(e instanceof HTMLElement) || !vis(e) || e.closest('.switch, .tabbar') || parseFloat(getComputedStyle(e).opacity) === 0) { return; }  /* an invisible file field inside a button is nothing to see */
    var tappable = e.matches('a, summary, label, button, [role=button]');
    var s = getComputedStyle(e), r = e.getBoundingClientRect(), p = e.parentElement;
    while (p && p !== document.body && rad(getComputedStyle(p)) <= 0) { p = p.parentElement; }
    if (!p || p === document.body) { return; }
    var ps = getComputedStyle(p), pr = p.getBoundingClientRect();
    if (ps.overflow !== 'visible' || rad(s) >= rad(ps) - 2) { return; }
    var near = function (a, b) { return Math.abs(a - b) <= 3; };
    var corner = (near(r.left, pr.left) && near(r.top, pr.top)) || (near(r.right, pr.right) && near(r.top, pr.top)) || (near(r.left, pr.left) && near(r.bottom, pr.bottom)) || (near(r.right, pr.right) && near(r.bottom, pr.bottom));
    var visible = !transparent(s.backgroundColor) || (tappable && !transparent(s.webkitTapHighlightColor));
    if (corner && visible) { out.push('square corners inside a rounded box (a tap or hover shows a rectangle): ' + e.tagName.toLowerCase() + '.' + String(e.className).split(' ').slice(0, 2).join('.') + ' in ' + p.tagName.toLowerCase() + '.' + String(p.className).split(' ').slice(0, 2).join('.')); }
  });
  /* an empty state is a card of the whole width of the place it stands in: in a grid of cards it spans every column (it once sat in ONE cell of the grid of the
     Maintenance, a third of the width, while the empty state of every other page fills its page) */
  document.querySelectorAll('.card.empty-state').forEach(function (e) {
    var p = e.parentElement;
    if (!vis(e) || !p || getComputedStyle(p).display !== 'grid') { return; }
    var ps = getComputedStyle(p), inner = p.clientWidth - (parseFloat(ps.paddingLeft) || 0) - (parseFloat(ps.paddingRight) || 0), w = e.getBoundingClientRect().width;
    if (w < inner - 2) { out.push('an empty state fills only ' + Math.round(w) + ' of the ' + Math.round(inner) + ' px of the grid it stands in (it must span every column): ' + where(e)); }
  });
  /* the lines and the form bars of a dialog are measured in the OPEN dialog (the windows of the account, of a plugin, of a file ...): one after the other */
  document.querySelectorAll('dialog:not([open])').forEach(function (d) {
    try { d.showModal(); } catch (err) { return; }
    var folds = d.querySelectorAll('details:not([open])'); folds.forEach(function (f) { f.open = true; });
    lineAir(d, ', in the dialog ' + (d.id || d.className));
    labelOnLine(d);
    oneLine(d);
    barsRight(d);
    folds.forEach(function (f) { f.open = false; });
    d.close();
  });
  /*FIELD_SEGMENTS*/
  return JSON.stringify(out);
})()
"""

# THE FIELD AND ITS SEGMENTS (docs/design.md, 4b): whatever stands inside the frame of a field beside its value - a button, a link, a symbol, a unit, a brace - looks like the
# calendar of a date field. The reference IS a date field, drawn for the measuring and taken away again; every field of the page (the opened dialogs, too) is compared with
# it. The other way round, too: a button or a link LAID OVER a field (positioned on it) that is no segment is a slip. tests/test_field_segments_browser.py runs the same rule
# over the pages that have such fields; every message begins with "field segment".
FIELD_SEGMENTS = r"""
  (function () {
    var FRAMES = '.fld, .jin, .odo-box, .map-search, .eq-searchbox, .ifp';  /* (.ifp: the pick-from-a-long-list field - its box is the button that opens the list) */
    var SEGMENTS = '.fld-act, .jin-a, .jin-open, .odo-cam, .odo-go, .map-search > .icon-btn, .eq-searchbox > .sb-ic';
    var ref = document.createElement('span'); ref.className = 'jin pick'; ref.style.cssText = 'position:absolute;left:0;top:0;width:200px';
    ref.innerHTML = '<input type="date"><span class="jin-a"><svg class="ico" viewBox="0 0 24 24"></svg></span>';
    (document.querySelector('main') || document.body).appendChild(ref);
    var seg = ref.querySelector('.jin-a'), rs = getComputedStyle(seg), R = {w: seg.getBoundingClientRect().width, h: ref.getBoundingClientRect().height, rad: getComputedStyle(ref).borderTopLeftRadius,
      bg: rs.backgroundColor, line: rs.borderLeftColor, ico: ref.querySelector('.ico').getBoundingClientRect().width};
    ref.remove();
    var shown = function (e) { var r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('[hidden], template, [inert], dialog:not([open])'); };
    var frameOf = function (e) { var f = e.parentElement.closest(FRAMES); return f || e.closest('.inp-unit'); };
    var look = function () {
      document.querySelectorAll(FRAMES + ', .inp-unit').forEach(function (frame) {
        if (!shown(frame)) { return; }
        var segments = Array.prototype.filter.call(frame.querySelectorAll('button, a, .jin-a, .sb-ic, .unit'), function (e) {
          var d = e.closest('dialog'); return !e.matches('.ifp-btn') && frameOf(e) === frame && !(d && frame.contains(d)) && shown(e); });
        if (!segments.length) { return; }
        var box = frame.matches('.ifp') ? frame.querySelector(':scope > .ifp-btn') : frame;
        var fr = box.getBoundingClientRect(), fs = getComputedStyle(box), own = frame.matches('.odo-box, .map-search'), inner = fr.height - parseFloat(fs.borderTopWidth) - parseFloat(fs.borderBottomWidth);
        var field = frame.matches('.ifp') ? box : frame.querySelector('input:not([type=hidden]):not([type=file]), select');
        var called = '"' + ((field && (field.name || field.id || field.getAttribute('aria-label'))) || frame.className) + '" (' + frame.className + ')';
        var say = function (what) { out.push('field segment: ' + what + ': ' + called); };
        if (!own && !frame.matches('.raw-jin, .inp-unit') && Math.abs(fr.height - R.h) > 0.6) { say('the field is ' + Math.round(fr.height) + ' px high, the date field ' + Math.round(R.h)); }
        if (!own && !frame.matches('.inp-unit') && fs.borderTopLeftRadius !== R.rad) { say('the corners of the field are not those of the date field (' + fs.borderTopLeftRadius + ')'); }
        segments.forEach(function (e) {
          var r = e.getBoundingClientRect(), s = getComputedStyle(e), icon = e.querySelector(':scope > .ico'), only = icon && e.children.length === 1 && !e.textContent.trim();
          var what = e.tagName.toLowerCase() + '.' + String(e.className).trim().split(/\s+/).join('.');
          if (only ? Math.abs(r.width - R.w) > 0.6 : r.width < R.w - 0.6) { say(what + ' is ' + (Math.round(r.width * 10) / 10) + ' px wide, the button of a date field ' + R.w); }
          if (Math.abs(r.height - inner) > 0.6) { say(what + ' is ' + Math.round(r.height) + ' px high in a field of ' + Math.round(inner)); }
          if (s.backgroundColor !== R.bg && !e.matches(':hover, :focus-visible, :active')) { say(what + ' has another background (' + s.backgroundColor + ')'); }
          var sides = [s.borderLeftWidth, s.borderRightWidth], at = sides[0] === '1px' ? s.borderLeftColor : s.borderRightColor;
          if (parseFloat(sides[0]) + parseFloat(sides[1]) !== 1 || parseFloat(s.borderTopWidth) + parseFloat(s.borderBottomWidth) !== 0 || at !== R.line) { say(what + ' is not parted from the value by the one line'); }
          if (icon && Math.abs(icon.getBoundingClientRect().width - R.ico) > 0.6) { say(what + ' has a symbol of ' + Math.round(icon.getBoundingClientRect().width) + ' px, the date field ' + Math.round(R.ico)); }
          frame.querySelectorAll('input:not([type=hidden]):not([type=file]), select, .ifp-btn').forEach(function (i) {
            if (!shown(i)) { return; }
            var q = i.getBoundingClientRect(), c = getComputedStyle(i), from = q.left + parseFloat(c.borderLeftWidth) + parseFloat(c.paddingLeft), to = q.right - parseFloat(c.borderRightWidth) - parseFloat(c.paddingRight);
            if (Math.min(to, r.right) - Math.max(from, r.left) > 1) { say('the value runs under ' + what); }
          });
        });
        if (field && !frame.matches('.odo-box') && parseInt(getComputedStyle(field).fontWeight, 10) < 600) { say('the value is not bold like a date'); }
      });
    };
    var floats = function (e) { for (; e && e !== document.body; e = e.parentElement) { var p = getComputedStyle(e).position; if (p === 'fixed' || p === 'sticky') { return true; } } return false; };
    var seen = function (e) { return shown(e) && (!e.checkVisibility || e.checkVisibility()); };  /* (what a closed <details> hides still has a box) */
    var laid = function () {
      var fields = Array.prototype.filter.call(document.querySelectorAll('input:not([type=hidden]):not([type=file]):not([type=checkbox]):not([type=radio]):not([type=range]), select, textarea, .ifp-btn'),
        function (i) { return seen(i) && i.getBoundingClientRect().width > 20; });
      document.querySelectorAll('button, a[href]').forEach(function (e) {
        if (e.matches(SEGMENTS + ', .ifp-btn') || !seen(e) || floats(e)) { return; }
        var r = e.getBoundingClientRect();
        if (clipped(e, r)) { return; }  /* a tab of a bar that is scrolled away lies over nothing */
        fields.forEach(function (i) {
          var q = i.getBoundingClientRect();
          if (Math.min(r.right, q.right) - Math.max(r.left, q.left) > 4 && Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top) > 4 && e.closest('dialog') === i.closest('dialog')) {
            out.push('field segment: ' + e.tagName.toLowerCase() + '.' + String(e.className).trim().split(/\s+/).join('.') + ' lies over a field and is no segment: "' + (i.name || i.id || i.getAttribute('aria-label') || i.className) + '"');
          }
        });
      });
    };
    look(); laid();
    document.querySelectorAll(SEGMENTS + ', .fld > .unit').forEach(function (e) {  /* (a segment that is switched off takes no room) */
      if (e.hidden && e.getBoundingClientRect().width > 0) { out.push('field segment: ' + e.tagName.toLowerCase() + '.' + String(e.className).trim().split(/\s+/).join('.') + ' is hidden and still drawn'); }
    });
    document.querySelectorAll('dialog:not([open])').forEach(function (d) {
      if (!d.querySelector('input, select, textarea')) { return; }
      d.setAttribute('open', ''); look(); laid(); d.removeAttribute('open');
    });
  })();
"""
MEASURE = MEASURE.replace("  /*FIELD_SEGMENTS*/\n", FIELD_SEGMENTS)


def run(width: int = 360, lang: str = "de", win: int | None = None) -> list[str]:
    """The slips, each with the page it is on: ``["/v/demo-diesel/parts: a row of buttons is on several lines: ...", ...]``.
    ``win`` runs the crawl with ANOTHER value of the one distance (``--sp-win``, written into every page): every slip it finds is a number that is
    still written into the CSS instead of following the token - the proof that ONE value changes every page."""
    import pagecheck

    sys.path.insert(0, str(ROOT / "carassistant" / "app"))
    from carassistant.icons import ICONS

    INFO_PATH = ICONS["info"]  # the path of the info symbol: an explanation must begin with exactly it
    problems: list[str] = []
    seen: set[str] = set()
    original = pagecheck.FONTS_READY
    if win is not None:  # (the page waits for its fonts before it is measured: the new value is in place by then)
        inject = (
            "(function(){var s=document.createElement('style');s.textContent=':root{--sp-win:"
            + str(int(win))
            + "px}';document.head.appendChild(s);return 1})()"
        )
        pagecheck.FONTS_READY = "(" + inject + ", (" + original + "))"
    try:
        for page, found in pagecheck.sweep(
            MEASURE.replace("__INFO_PATH__", INFO_PATH), width=width, lang=lang, open_all=True, home=True, signed_in=True
        ):
            for text in found:
                if text not in seen:  # the same slip on many pages (a card repeated) is told once
                    seen.add(text)
                    problems.append(f"{page} [{lang} {width}px{'' if win is None else f', --sp-win {win}px'}]: {text}")
    finally:
        pagecheck.FONTS_READY = original
    return problems


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=360)
    ap.add_argument("--lang", default="de")
    ap.add_argument(
        "--win", type=int, default=None, help="run with another value of the one distance (--sp-win, px): finds what is still hard-wired"
    )
    args = ap.parse_args()
    found = run(args.width, args.lang, args.win)
    print("\n".join(found) if found else "every button and field follows the design rules")
    sys.exit(1 if found else 0)
