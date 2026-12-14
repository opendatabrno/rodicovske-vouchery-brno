/* Jednoduché grafy bez externích knihoven. Data: window.DATA (vložená v index.html). */
(function () {
  'use strict';
  var D = window.DATA;
  var RED = '#da2128', RED_SOFT = '#f3b5b8', GREY = '#bdbdbd', NS = 'http://www.w3.org/2000/svg', NB = ' ';
  var MES = ['led', 'úno', 'bře', 'dub', 'kvě', 'čvn', 'čvc', 'srp', 'zář', 'říj', 'lis', 'pro'];
  function grp(s) { return s.replace(/\B(?=(\d{3})+(?!\d))/g, NB); }
  var F = {
    int: function (v) { return grp(String(Math.round(v))); },
    pct: function (v) { return (v * 100).toFixed(1).replace('.', ',') + NB + '%'; },
    pct0: function (v) { return Math.round(v * 100) + NB + '%'; },
    mil: function (v) { return (v / 1e6).toFixed(1).replace('.', ','); },
    milkc: function (v) { return (v / 1e6).toFixed(1).replace('.', ',') + NB + 'mil.' + NB + 'Kč'; },
    tis: function (v) { return grp(String(Math.round(v / 1000))); },
    kc: function (v) { return grp(String(Math.round(v))) + NB + 'Kč'; }
  };
  var ctx = document.createElement('canvas').getContext('2d'); ctx.font = '12px Arial';
  function tw(s) { return ctx.measureText(s).width; }
  function el(tag, attrs, parent, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function svg(box, h, label) {
    box.innerHTML = '';
    var w = Math.max(280, box.clientWidth);
    var s = el('svg', {width: w, height: h, viewBox: '0 0 ' + w + ' ' + h, role: 'img', 'aria-label': label}, box);
    var tip = document.createElement('div'); tip.className = 'tip'; box.appendChild(tip);
    return {s: s, w: w, tip: tip};
  }
  function hover(node, c, box, lines) {
    node.addEventListener('pointermove', function (e) {
      c.tip.innerHTML = '';
      lines.forEach(function (t, i) { var d = document.createElement('div'); d.textContent = t; if (!i) d.style.fontWeight = 'bold'; c.tip.appendChild(d); });
      c.tip.style.display = 'block';
      var r = box.getBoundingClientRect(), x = e.clientX - r.left + 12;
      if (x + c.tip.offsetWidth > r.width) x = e.clientX - r.left - c.tip.offsetWidth - 12;
      c.tip.style.left = Math.max(0, x) + 'px'; c.tip.style.top = (e.clientY - r.top + 12) + 'px';
    });
    node.addEventListener('pointerleave', function () { c.tip.style.display = 'none'; });
  }
  // Vodorovné pruhy: rows = [{label, value, text, tip:[], color}]
  function hbars(id, rows, label) {
    var box = document.getElementById(id); if (!box) return;
    var bh = 20, gap = 8, h = rows.length * (bh + gap) + 4, c = svg(box, h, label);
    var lw = Math.min(c.w * 0.42, Math.max.apply(null, rows.map(function (r) { return tw(r.label); })) + 10);
    var vw = Math.max.apply(null, rows.map(function (r) { return tw(r.text); })) + 10;
    var max = Math.max.apply(null, rows.map(function (r) { return r.value; })) || 1;
    rows.forEach(function (r, i) {
      var y = i * (bh + gap) + 2, bw = Math.max(1, (c.w - lw - vw) * r.value / max);
      var lab = r.label; while (tw(lab) > lw - 10 && lab.length > 4) lab = lab.slice(0, -2) + '…';
      el('text', {x: lw - 8, y: y + bh / 2, 'dominant-baseline': 'middle', 'text-anchor': 'end'}, c.s, lab);
      var b = el('rect', {x: lw, y: y, width: bw, height: bh, fill: r.color || RED}, c.s);
      el('text', {x: lw + bw + 5, y: y + bh / 2, 'dominant-baseline': 'middle'}, c.s, r.text);
      hover(b, c, box, r.tip || [r.label, r.text]);
    });
  }
  // Seskupené sloupce: cats = [..], series = [{name, color, values:[..]}]
  function cols(id, cats, series, fmt, label, catFmt) {
    var box = document.getElementById(id); if (!box) return;
    var h = 240, c = svg(box, h, label), mb = 22, mt = 18;
    var all = []; series.forEach(function (s) { all = all.concat(s.values); });
    var max = Math.max.apply(null, all) || 1, band = c.w / cats.length, inner = band * 0.8, bw = inner / series.length;
    el('line', {x1: 0, x2: c.w, y1: h - mb, y2: h - mb, stroke: '#000'}, c.s);
    var step = band < 34 ? 2 : 1;
    cats.forEach(function (cat, i) {
      var x0 = i * band + band * 0.1;
      if (i % step === 0) el('text', {x: i * band + band / 2, y: h - 6, 'text-anchor': 'middle'}, c.s, catFmt ? catFmt(cat) : cat);
      series.forEach(function (s, j) {
        var v = s.values[i]; if (v == null) return;
        var bh = (h - mb - mt) * v / max, x = x0 + j * bw;
        var r = el('rect', {x: x + 1, y: h - mb - bh, width: Math.max(1, bw - 2), height: bh, fill: s.color}, c.s);
        if (bw > 30) el('text', {x: x + bw / 2, y: h - mb - bh - 4, 'text-anchor': 'middle'}, c.s, fmt(v));
        hover(r, c, box, [(catFmt ? catFmt(cat) : cat) + ' · ' + s.name, fmt(v)]);
      });
    });
  }
  // Skládané vodorovné pruhy: rows = [{label, parts:[{name, value, color}]}], šířka podle součtu
  function stack(id, rows, fmt, label, full) {
    var box = document.getElementById(id); if (!box) return;
    var bh = 30, gap = 12, h = rows.length * (bh + gap) + 4, c = svg(box, h, label);
    var lw = Math.max.apply(null, rows.map(function (r) { return tw(r.label); })) + 12;
    var tot = rows.map(function (r) { return r.parts.reduce(function (a, p) { return a + p.value; }, 0); });
    var max = Math.max.apply(null, tot) || 1, W = c.w - lw - 4;
    rows.forEach(function (r, i) {
      var y = i * (bh + gap) + 2, x = lw, sc = full ? W / tot[i] : W / max;
      el('text', {x: 0, y: y + bh / 2, 'dominant-baseline': 'middle'}, c.s, r.label);
      r.parts.forEach(function (p) {
        var w = p.value * sc, sh = p.value / tot[i];
        var b = el('rect', {x: x, y: y, width: Math.max(0, w - 1), height: bh, fill: p.color}, c.s);
        if (w > 48) el('text', {x: x + w / 2, y: y + bh / 2, 'dominant-baseline': 'middle', 'text-anchor': 'middle', 'class': p.color === GREY || p.color === RED_SOFT ? '' : 'in'}, c.s, full ? F.pct0(sh) : fmt(p.value));
        hover(b, c, box, [r.label + ' · ' + p.name, fmt(p.value) + ' (' + F.pct(sh) + ')']);
        x += w;
      });
    });
  }
  function by(key, f) { return D[key].filter(f); }
  function draw() {
    var Y = [2024, 2025, 2026];
    // 1
    cols('c1a', Y.map(String), [
      {name: 'Děti s voucherem', color: GREY, values: Y.map(function (y) { return by('t1_rocniky', function (r) { return r.rocnik === y; })[0].deti_s_voucherem; })},
      {name: 'Využily', color: RED, values: Y.map(function (y) { return by('t1_rocniky', function (r) { return r.rocnik === y; })[0].deti_vyuzily; })}
    ], F.int, 'Děti s voucherem a děti, které ho využily');
    var vs = by('t1_vek_skupiny', function (r) { return r.rocnik === 2026; });
    hbars('c1b', vs.map(function (r) { return {label: r.skupina + ' let', value: r.podil_vyuzilo, text: F.pct(r.podil_vyuzilo), tip: [r.skupina + ' let', F.int(r.vyuzily) + ' z ' + F.int(r.vouchery) + ' dětí']}; }), 'Podíl využití podle věku');
    var v26 = by('t1_vek', function (r) { return r.rocnik === 2026; });
    cols('c1c', v26.map(function (r) { return r.vek; }), [{name: 'Využily', color: RED, values: v26.map(function (r) { return r.vyuzily; })}], F.int, 'Počet dětí podle věku', function (v) { return String(v); });
    // 2
    stack('c2a', Y.map(function (y) { var r = by('t2_rocniky', function (x) { return x.rocnik === y; })[0];
      return {label: String(y), parts: [{name: 'Využito', value: r.vyuzito, color: RED}, {name: 'Nevyužito', value: r.nevyuzito, color: GREY}]}; }), F.milkc, 'Využité a nevyužité kredity');
    stack('c2b', Y.map(function (y) { var r = by('t2_rocniky', function (x) { return x.rocnik === y; })[0];
      return {label: String(y), parts: [{name: 'Děti bez čerpání', value: r.nevyuzito_deti_bez_cerpani, color: RED}, {name: 'Zbytky po částečném čerpání', value: r.nevyuzito_zbytky, color: RED_SOFT}]}; }), F.milkc, 'Složení nevyužitých kreditů', true);
    // 3
    stack('c3a', Y.map(function (y) { var b = by('t3_bez_cerpani', function (r) { return r.rocnik === y; })[0];
      return {label: String(y), parts: [{name: 'Bez jakékoli nabídky', value: b.z_toho_bez_jakekoli_nabidky, color: RED}, {name: 'Jen neúspěšné nabídky', value: b.z_toho_s_neuspesnou_nabidkou, color: GREY}]}; }), function (v) { return F.int(v) + ' dětí'; }, 'Děti bez čerpání', true);
    var mz = by('t3_mesic_zadosti', function (r) { return r.rocnik === 2025 && r.mesic <= 11; });
    cols('c3b', mz.map(function (r) { return r.mesic; }), [{name: 'Bez čerpání', color: RED, values: mz.map(function (r) { return r.podil_bez_cerpani; })}], F.pct0, 'Podíl dětí bez čerpání podle měsíce žádosti', function (m) { return MES[m - 1]; });
    // 4
    stack('c4', [2025, 2026].map(function (y) { var r = by('t4', function (x) { return x.rocnik === y; })[0];
      return {label: String(y), parts: [{name: 'Čerpaly poprvé', value: r.poprve_cerpali, color: RED}, {name: 'Už dříve, nová organizace', value: r.z_nich_nova_organizace, color: RED_SOFT}, {name: 'Už dříve, jen stejné organizace', value: r.z_nich_jen_stejne_organizace, color: GREY}]}; }),
      function (v) { return F.int(v) + ' dětí'; }, 'Děti podle předchozího čerpání', true);
    // 5
    var o5 = D.t5_obdobi;
    cols('c5a', o5.map(function (r) { return r.obdobi.split(' (')[0].replace(' pololetí', ' pol.'); }), [
      {name: 'U stejné organizace', color: RED, values: o5.map(function (r) { return r.podil_stejna_org; })},
      {name: 'V jakékoli aktivitě', color: GREY, values: o5.map(function (r) { return r.podil_jakakoli; })}], F.pct0, 'Pokračování podle období');
    hbars('c5b', D.t5_kategorie.filter(function (r) { return r.kategorie !== 'Ostatní / nezařazeno'; }).map(function (r) { return {label: r.kategorie, value: r.podil, text: F.pct(r.podil), tip: [r.kategorie, F.int(r.pokracuje) + ' z ' + F.int(r.aktivit) + ' aktivit']}; }), 'Pokračování podle druhu');
    // 6
    hbars('c6', D.t6_kategorie.filter(function (r) { return r.kategorie !== 'Ostatní / nezařazeno'; }).map(function (r) { return {label: r.kategorie, value: r.prum_doplatek, text: F.kc(r.prum_doplatek), tip: [r.kategorie, 'Průměrná cena ' + F.kc(r.prum_cena), 'Průměrně kredity ' + F.kc(r.prum_kredity), 'Průměrný doplatek ' + F.kc(r.prum_doplatek)]}; }), 'Průměrný doplatek podle druhu');
    // 7
    var k = by('t7_kategorie', function (r) { return r.rocnik === 2026; }).sort(function (a, b) { return b.kredity - a.kredity; });
    hbars('c7a', k.map(function (r) { return {label: r.kategorie, value: r.podil_kreditu, text: F.pct(r.podil_kreditu), color: r.kategorie.indexOf('Ostatní') === 0 ? GREY : RED, tip: [r.kategorie, F.milkc(r.kredity), F.int(r.aktivit) + ' aktivit · ' + F.int(r.deti) + ' dětí']}; }), 'Podíl kreditů podle druhu aktivity');
    var sp = by('t7_sporty', function (r) { return r.rocnik === 2026; }).sort(function (a, b) { return b.kredity - a.kredity; });
    hbars('c7b', sp.map(function (r) { return {label: r.sport, value: r.kredity, text: F.tis(r.kredity), color: r.sport === 'Ostatní sporty' ? GREY : RED, tip: [r.sport, F.kc(r.kredity), F.int(r.aktivit) + ' aktivit · ' + F.int(r.deti) + ' dětí']}; }), 'Sporty podle kreditů');
    var ty = by('t7_typy', function (r) { return r.rocnik === 2026; }).sort(function (a, b) { return b.kredity - a.kredity; });
    hbars('c7c', ty.map(function (r) { return {label: r.typ, value: r.podil_kreditu, text: F.pct(r.podil_kreditu), tip: [r.typ, F.int(r.organizaci) + ' organizací', F.milkc(r.kredity)]}; }), 'Typy organizací');
  }
  var t = null;
  draw();
  window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(draw, 150); });
})();
