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
  function niceStep(max, n) { var r = max / n, e = Math.pow(10, Math.floor(Math.log10(r))), f = r / e; return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * e; }
  // Seskupené sloupce: cats = [..], series = [{name, color, values:[..]}]; opts.axis = osa Y s mřížkou, opts.labels = hodnoty u všech sloupců
  function cols(id, cats, series, fmt, label, catFmt, opts) {
    opts = opts || {};
    var box = document.getElementById(id); if (!box) return;
    var all = []; series.forEach(function (s) { all = all.concat(s.values); });
    var max = Math.max.apply(null, all) || 1, step = 0, top = max;
    if (opts.axis) { step = niceStep(max, 5); top = Math.ceil(max / step) * step; }
    var ml = opts.axis ? tw(fmt(top)) + 10 : 0;
    var h = 250, c = svg(box, h, label), mb = 22;
    var band = (c.w - ml) / cats.length, bw = band * 0.8 / series.length, rot = opts.labels && bw < 26;
    var mt = rot ? Math.max.apply(null, all.map(function (v) { return tw(fmt(v)); })) * 0.85 + 8 : 18;
    var sy = function (v) { return (h - mb - mt) * v / top; };
    if (opts.axis) for (var t = 0; t <= top + 1e-9; t += step) {
      var yy = h - mb - sy(t);
      el('line', {x1: ml, x2: c.w, y1: yy, y2: yy, stroke: t ? '#e3e3e3' : '#000'}, c.s);
      el('text', {x: ml - 6, y: yy, 'dominant-baseline': 'middle', 'text-anchor': 'end', 'class': 'm'}, c.s, fmt(t));
    } else el('line', {x1: 0, x2: c.w, y1: h - mb, y2: h - mb, stroke: '#000'}, c.s);
    var every = band < 34 ? 2 : 1;
    cats.forEach(function (cat, i) {
      var x0 = ml + i * band + band * 0.1;
      if (i % every === 0) el('text', {x: ml + i * band + band / 2, y: h - 6, 'text-anchor': 'middle'}, c.s, catFmt ? catFmt(cat) : cat);
      series.forEach(function (s, j) {
        var v = s.values[i]; if (v == null) return;
        var bh = sy(v), x = x0 + j * bw;
        var r = el('rect', {x: x + 1, y: h - mb - bh, width: Math.max(1, bw - 2), height: bh, fill: s.color}, c.s);
        if (rot) el('text', {x: x + bw / 2, y: h - mb - bh - 4, 'class': 'lab', transform: 'rotate(-90 ' + (x + bw / 2 + 3) + ' ' + (h - mb - bh - 4) + ')'}, c.s, fmt(v));
        else if (opts.labels || bw > 30) el('text', {x: x + bw / 2, y: h - mb - bh - 4, 'text-anchor': 'middle', 'class': opts.labels ? 'lab' : ''}, c.s, fmt(v));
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
  function yr(r, y) { return String(r.rocnik) === String(y); }
  var Y = [2024, 2025, 2026];

  /* Přepínače (tlačítka .seg): stav podle cíle a klíče, výchozí hodnota z data-default */
  var state = {}, render = {};
  Array.prototype.forEach.call(document.querySelectorAll('.seg'), function (g) {
    var t = g.getAttribute('data-for'), k = g.getAttribute('data-key') || 'rok';
    state[t] = state[t] || {}; state[t][k] = g.getAttribute('data-default');
    function mark() { Array.prototype.forEach.call(g.querySelectorAll('button'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === state[t][k])); }); }
    mark();
    g.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      state[t][k] = b.getAttribute('data-v'); mark(); if (render[t]) render[t]();
    });
  });
  function rok(t) { return state[t] && state[t].rok; }
  function rokText(y) { return y === 'celkem' ? '2024–2026 celkem' : 'ročník ' + y; }

  /* 1 */
  render.c1b = function () {
    var y = rok('c1b');
    hbars('c1b', by('t1_vek_skupiny', function (r) { return yr(r, y); }).map(function (r) { return {label: r.skupina + ' let', value: r.podil_vyuzilo, text: F.pct(r.podil_vyuzilo), tip: [r.skupina + ' let · ' + rokText(y), F.int(r.vyuzily) + ' z ' + F.int(r.vouchery) + ' dětí']}; }), 'Podíl využití podle věku, ' + rokText(y));
  };
  render.c1c = function () {
    var y = rok('c1c'), v = by('t1_vek', function (r) { return yr(r, y); });
    cols('c1c', v.map(function (r) { return r.vek; }), [{name: rokText(y), color: RED, values: v.map(function (r) { return r.vyuzily; })}], F.int, 'Počet dětí podle věku, ' + rokText(y), function (a) { return String(a); }, {axis: true, labels: true});
  };
  function table(id, cols_, rows) {
    var box = document.getElementById(id); if (!box) return;
    var w = document.createElement('div'); w.className = 'tw tall';
    var t = document.createElement('table'), th = t.createTHead().insertRow(), tb = t.createTBody();
    cols_.forEach(function (c) { var h = document.createElement('th'); h.textContent = c[0]; if (c[2]) h.className = 'l'; th.appendChild(h); });
    rows.forEach(function (r) { var tr = tb.insertRow(); cols_.forEach(function (c) { var td = tr.insertCell(); td.textContent = c[1](r); if (c[2]) td.className = 'l'; }); });
    w.appendChild(t); box.innerHTML = ''; box.appendChild(w);
  }
  function pctOrDash(v) { return v == null ? '—' : F.pct(v); }
  var RAMP = ['#f9d3d4', '#f0a3a6', '#e87177', '#e04249', '#da2128'];
  function project(geo, w) {
    var lon = [], lat = [];
    geo.features.forEach(function (f) { f.geometry.coordinates.forEach(function (ring) { ring.forEach(function (c) { lon.push(c[0]); lat.push(c[1]); }); }); });
    var x0 = Math.min.apply(null, lon), x1 = Math.max.apply(null, lon), y0 = Math.min.apply(null, lat), y1 = Math.max.apply(null, lat);
    var k = Math.cos((y0 + y1) / 2 * Math.PI / 180), sx = (w - 8) / ((x1 - x0) * k), h = (y1 - y0) * sx + 8;
    return {h: h, p: function (c) { return [4 + (c[0] - x0) * k * sx, 4 + (y1 - c[1]) * sx]; }};
  }
  render.uzemi = function () {
    var st = state.uzemi, y = st.rok, rows = by('t1_uzemi', function (r) { return yr(r, y); });
    var map = st.view === 'kartogram';
    document.getElementById('uz-table').hidden = map; document.getElementById('uz-map').hidden = !map;
    document.getElementById('uz-metric').hidden = !map;
    if (!map) {
      var inner = rows.filter(function (r) { return r.katastralni_uzemi.charAt(0) !== '('; }).sort(function (a, b) { return b.vyuzily - a.vyuzily; });
      var outer = rows.filter(function (r) { return r.katastralni_uzemi.charAt(0) === '('; });
      table('uz-table', [['Katastrální území', function (r) { return r.katastralni_uzemi; }, 1], ['Děti s voucherem', function (r) { return F.int(r.vouchery); }],
        ['Využily', function (r) { return F.int(r.vyuzily); }], ['Podíl využití', function (r) { return pctOrDash(r.podil_vyuzilo); }]], inner.concat(outer));
      return;
    }
    var box = document.getElementById('uz-svg'), G = window.GEO, m = st.metric, byName = {};
    rows.forEach(function (r) { byName[r.katastralni_uzemi] = r; });
    var vals = G.features.map(function (f) { var r = byName[f.properties.nazev]; return r ? r[m] : null; }).filter(function (v) { return v != null; }).sort(function (a, b) { return a - b; });
    var br = [1, 2, 3, 4].map(function (i) { return vals[Math.floor(vals.length * i / 5)]; });
    function cls(v) { var i = 0; while (i < 4 && v >= br[i]) i++; return i; }
    var w = Math.max(280, box.clientWidth), pr = project(G, w), c = svg(box, pr.h, 'Kartogram katastrálních území, ' + rokText(y));
    c.s.setAttribute('height', pr.h);
    var paths = [];
    G.features.forEach(function (f) {
      var r = byName[f.properties.nazev], v = r ? r[m] : null;
      var d = f.geometry.coordinates.map(function (ring) { return 'M' + ring.map(function (q) { var a = pr.p(q); return a[0].toFixed(1) + ',' + a[1].toFixed(1); }).join('L') + 'Z'; }).join('');
      var path = el('path', {d: d, fill: v == null ? '#eeeeee' : RAMP[cls(v)]}, c.s);
      paths.push([f, path]);
      hover(path, c, box, r ? [f.properties.nazev + ' · ' + rokText(y), 'Děti s voucherem: ' + F.int(r.vouchery), 'Využily: ' + F.int(r.vyuzily), 'Podíl využití: ' + pctOrDash(r.podil_vyuzilo)] : [f.properties.nazev, 'Bez dětí s voucherem']);
    });
    var fs = w < 500 ? 7 : 9;
    paths.forEach(function (fp) {
      var nm = fp[0].properties.nazev, pt = pr.p(fp[0].properties.popisek), words = nm.split(' '), lines = [nm];
      if (nm.length > 9 && words.length > 1) { var k = Math.ceil(words.length / 2); if (words[words.length - 1].length <= 4) k = words.length - 1; lines = [words.slice(0, k).join(' '), words.slice(k).join(' ')]; }
      var lw = Math.max.apply(null, lines.map(function (l) { return tw(l); })) * fs / 12;
      if (fp[1].getBBox().width < lw * 0.8) return; /* území je na popisek příliš malé – název je v bublině po najetí myší */
      var t = el('text', {x: pt[0], y: pt[1] - (lines.length - 1) * fs * 0.55, 'text-anchor': 'middle', 'dominant-baseline': 'middle', style: 'font-size:' + fs + 'px'}, c.s);
      lines.forEach(function (ln, i) { el('tspan', {x: pt[0], dy: i ? fs * 1.1 : 0}, t, ln); });
    });
    var fmt = m === 'vyuzily' ? function (v) { return F.int(v); } : F.pct, unit = m === 'vyuzily' ? ' dětí' : '', sc = document.getElementById('uz-scale'); sc.innerHTML = '';
    document.getElementById('uz-ltitle').textContent = (m === 'vyuzily' ? 'Počet dětí, které voucher využily alespoň na jednu aktivitu' : 'Podíl dětí s voucherem, které ho využily alespoň na jednu aktivitu') + ' (' + rokText(y) + ')';
    var lims = [vals[0]].concat(br, [vals[vals.length - 1]]);
    RAMP.forEach(function (col, i) {
      var s = document.createElement('span'), sw = document.createElement('i'); sw.style.background = col; s.appendChild(sw);
      s.appendChild(document.createTextNode((i === 4 ? fmt(lims[i]) + ' a více' : fmt(lims[i]) + ' – ' + fmt(lims[i + 1])) + unit)); sc.appendChild(s);
    });
    var na = document.createElement('span'), nsw = document.createElement('i'); nsw.style.background = '#eeeeee'; na.appendChild(nsw); na.appendChild(document.createTextNode('bez dětí s voucherem')); sc.appendChild(na);
    var mimo = rows.filter(function (r) { return r.katastralni_uzemi.charAt(0) === '('; }).reduce(function (a, r) { return a + r.vouchery; }, 0);
    document.getElementById('uz-mimo').textContent = 'Území jsou rozdělená do pěti skupin s přibližně stejným počtem území; čím tmavší barva, tím vyšší hodnota. Podrobnosti se zobrazí po najetí myší na území. Mimo mapu: ' + F.int(mimo) + ' dětí s adresou mimo Brno nebo bez adresy.';
  };
  /* 3 */
  render.c3b = function () {
    var y = rok('c3b'), mz = by('t3_mesic_zadosti', function (r) { return yr(r, y) && r.deti >= 20; });
    cols('c3b', mz.map(function (r) { return r.mesic; }), [{name: 'Bez čerpání', color: RED, values: mz.map(function (r) { return r.podil_bez_cerpani; })}], F.pct0, 'Podíl dětí bez čerpání podle měsíce žádosti, ' + rokText(y), function (a) { return MES[a - 1]; });
    var first = mz[0], last = mz[mz.length - 1], note = document.getElementById('c3b-note');
    if (note && first && last) note.textContent = 'Ročník ' + y + ': z žádostí podaných v měsíci ' + MES[first.mesic - 1] + ' nevyužilo voucher ' + F.pct(first.podil_bez_cerpani) + ' dětí, z žádostí v měsíci ' + MES[last.mesic - 1] + ' ' + F.pct(last.podil_bez_cerpani) + '.' + (y === '2026' ? ' Ročník 2026 ještě není uzavřený.' : '') + ' Měsíce s méně než 20 žádostmi nejsou zobrazené.';
  };
  /* 7 */
  render.c7a = function () {
    var y = rok('c7a'), k = by('t7_kategorie', function (r) { return yr(r, y); }).sort(function (a, b) { return b.kredity - a.kredity; });
    var sum = k.reduce(function (a, r) { return a + r.kredity; }, 0), tot = document.getElementById('c7a-total');
    if (tot) { tot.textContent = ''; tot.appendChild(document.createTextNode('Využité kredity (' + rokText(y) + '): ')); var b = document.createElement('b'); b.textContent = F.kc(sum); tot.appendChild(b); tot.appendChild(document.createTextNode(' (' + F.milkc(sum) + ')')); }
    hbars('c7a', k.map(function (r) { return {label: r.kategorie, value: r.podil_kreditu, text: F.pct(r.podil_kreditu), color: r.kategorie.indexOf('Ostatní') === 0 ? GREY : RED, tip: [r.kategorie + ' · ' + rokText(y), F.milkc(r.kredity), F.int(r.aktivit) + ' aktivit · ' + F.int(r.deti) + ' dětí']}; }), 'Podíl kreditů podle druhu aktivity, ' + rokText(y));
  };
  render.c7b = function () {
    var y = rok('c7b'), sp = by('t7_sporty', function (r) { return yr(r, y); }).sort(function (a, b) { return b.kredity - a.kredity; });
    hbars('c7b', sp.map(function (r) { return {label: r.sport, value: r.kredity, text: F.tis(r.kredity), color: r.sport === 'Ostatní sporty' ? GREY : RED, tip: [r.sport + ' · ' + rokText(y), F.kc(r.kredity), F.int(r.aktivit) + ' aktivit · ' + F.int(r.deti) + ' dětí']}; }), 'Sporty podle kreditů, ' + rokText(y));
  };
  render.c7c = function () {
    var y = rok('c7c'), ty = by('t7_typy', function (r) { return yr(r, y); }).sort(function (a, b) { return b.kredity - a.kredity; });
    hbars('c7c', ty.map(function (r) { return {label: r.typ, value: r.podil_kreditu, text: F.pct(r.podil_kreditu), tip: [r.typ + ' · ' + rokText(y), F.int(r.organizaci) + ' organizací', F.milkc(r.kredity)]}; }), 'Typy organizací, ' + rokText(y));
  };
  render.c6 = function () {
    var y = rok('c6'), k = by('t6_kategorie', function (r) { return yr(r, y) && r.kategorie !== 'Ostatní / nezařazeno'; }).sort(function (a, b) { return b.prum_doplatek - a.prum_doplatek; });
    hbars('c6', k.map(function (r) { return {label: r.kategorie, value: r.prum_doplatek, text: F.kc(r.prum_doplatek), tip: [r.kategorie + ' · ' + rokText(y), F.int(r.aktivit) + ' aktivit', 'Průměrná cena ' + F.kc(r.prum_cena), 'Průměrně kredity ' + F.kc(r.prum_kredity), 'Průměrný doplatek ' + F.kc(r.prum_doplatek)]}; }), 'Průměrný doplatek podle druhu, ' + rokText(y));
  };
  /* Harmonogram vyřízení nabídky: mediány z tabulky t6_doby */
  function timeline() {
    var box = document.getElementById('c6t'); if (!box) return;
    var d = {}; D.t6_doby.forEach(function (r) { d[r.krok.split(' (')[0]] = r.median_dni; });
    var acc = d['Od zadání nabídky po přijetí organizací'], rej = d['Od zadání nabídky po odmítnutí organizací'], start = d['Od zadání nabídky po začátek aktivity'], pay = d['Od zadání nabídky po proplacení organizaci'];
    var rows = [
      {t: '1. Organizace nabídku přijme', a: 0, b: acc, col: RED, v: 'medián ' + dnu(acc)},
      {t: '   (nebo odmítne – méně častý případ)', a: 0, b: rej, col: RED_SOFT, v: 'medián ' + dnu(rej)},
      {t: '2. Čekání na začátek aktivity', a: acc, b: start, col: GREY, v: 'aktivita začne kolem ' + Math.round(start) + '. dne'},
      {t: '3. Aktivita běží, kredity čekají na měsíční proplacení', a: start, b: pay, col: '#7a7a7a', v: 'proplaceno kolem ' + Math.round(pay) + '. dne'}];
    var narrow = (box.clientWidth || 600) < 600, top = narrow ? 60 : 46, rh = 44, h = top + rows.length * rh + 30, c = svg(box, h, 'Harmonogram vyřízení nabídky');
    var ml = 8, mr = 8, max = Math.ceil(pay / 10) * 10 + 5, sx = function (v) { return ml + (c.w - ml - mr) * v / max; };
    for (var t = 0; t <= max; t += 10) { el('line', {x1: sx(t), x2: sx(t), y1: top - 6, y2: h - 24, stroke: '#e3e3e3'}, c.s); el('text', {x: sx(t), y: h - 8, 'text-anchor': 'middle', 'class': 'm'}, c.s, t + '. den'); }
    var dy = top - 24;
    [[0, 'Zadání nabídky', 'start', 12], [start, 'Začátek aktivity', narrow ? 'start' : 'middle', narrow ? 28 : 12], [pay, 'Proplacení organizaci', 'end', 12]].forEach(function (ms) {
      el('line', {x1: sx(ms[0]), x2: sx(ms[0]), y1: dy, y2: h - 24, stroke: '#000', 'stroke-dasharray': '3 3'}, c.s);
      el('path', {d: 'M' + sx(ms[0]) + ' ' + dy + ' l6 6 l-6 6 l-6 -6 z', fill: '#000'}, c.s);
      el('text', {x: sx(ms[0]) + (ms[2] === 'start' ? -4 : ms[2] === 'end' ? 4 : 0), y: ms[3], 'text-anchor': ms[2], style: 'font-weight:bold'}, c.s, ms[1]);
    });
    rows.forEach(function (r, i) {
      var y = top + i * rh, x = sx(r.a), w = Math.max(3, sx(r.b) - sx(r.a));
      el('text', {x: Math.max(2, Math.min(sx(r.a) + 2, c.w - tw(r.t.trim()) - 2)), y: y + 10}, c.s, r.t.trim());
      var b = el('rect', {x: x, y: y + 16, width: w, height: 16, fill: r.col}, c.s);
      var vx = x + w + 6, anchor = 'start', cls = 'm';
      if (vx + tw(r.v) > c.w) { if (w > tw(r.v) + 12) { vx = x + w - 6; anchor = 'end'; cls = 'in'; } else { vx = x - 6; anchor = 'end'; } }
      el('text', {x: vx, y: y + 25, 'dominant-baseline': 'middle', 'text-anchor': anchor, 'class': cls}, c.s, r.v);
      hover(b, c, box, [r.t.trim(), 'od ' + dnu(r.a) + ' do ' + dnu(r.b) + ' po zadání nabídky (medián)']);
    });
  }
  function dnu(v) { return v < 5 ? v.toFixed(1).replace('.', ',') + NB + 'dne' : Math.round(v) + NB + 'dní'; }
  render.top = function () {
    var y = rok('top'), rows = by('t7_top_org', function (r) { return yr(r, y); }).sort(function (a, b) { return a.poradi - b.poradi; });
    table('top', [['#', function (r) { return String(r.poradi); }], ['Organizace', function (r) { return r.organizace; }, 1], ['Typ', function (r) { return r.typ; }, 1],
      ['Děti', function (r) { return F.int(r.deti); }], ['Aktivit', function (r) { return F.int(r.aktivit); }], ['Kredity', function (r) { return F.kc(r.kredity); }], ['Podíl', function (r) { return F.pct(r.podil); }]], rows);
  };

  function draw() {
    cols('c1a', Y.map(String), [
      {name: 'Děti s voucherem', color: GREY, values: Y.map(function (y) { return by('t1_rocniky', function (r) { return yr(r, y); })[0].deti_s_voucherem; })},
      {name: 'Využily', color: RED, values: Y.map(function (y) { return by('t1_rocniky', function (r) { return yr(r, y); })[0].deti_vyuzily; })}
    ], F.int, 'Děti s voucherem a děti, které ho využily');
    stack('c2a', Y.map(function (y) { var r = by('t2_rocniky', function (x) { return yr(x, y); })[0];
      return {label: String(y), parts: [{name: 'Využito', value: r.vyuzito, color: RED}, {name: 'Nevyužito', value: r.nevyuzito, color: GREY}]}; }), F.milkc, 'Využité a nevyužité kredity');
    stack('c2b', Y.map(function (y) { var r = by('t2_rocniky', function (x) { return yr(x, y); })[0];
      return {label: String(y), parts: [{name: 'Děti bez čerpání', value: r.nevyuzito_deti_bez_cerpani, color: RED}, {name: 'Zbytky po částečném čerpání', value: r.nevyuzito_zbytky, color: RED_SOFT}]}; }), F.milkc, 'Složení nevyužitých kreditů', true);
    stack('c3a', Y.map(function (y) { var b = by('t3_bez_cerpani', function (r) { return yr(r, y); })[0];
      return {label: String(y), parts: [{name: 'Bez jakékoli nabídky', value: b.z_toho_bez_jakekoli_nabidky, color: RED}, {name: 'Jen neúspěšné nabídky', value: b.z_toho_s_neuspesnou_nabidkou, color: GREY}]}; }), function (v) { return F.int(v) + ' dětí'; }, 'Děti bez čerpání', true);
    stack('c4', [2025, 2026].map(function (y) { var r = by('t4', function (x) { return yr(x, y); })[0];
      return {label: String(y), parts: [{name: 'Čerpaly poprvé', value: r.poprve_cerpali, color: RED}, {name: 'Už dříve, nová organizace', value: r.z_nich_nova_organizace, color: RED_SOFT}, {name: 'Už dříve, jen stejné organizace', value: r.z_nich_jen_stejne_organizace, color: GREY}]}; }),
      function (v) { return F.int(v) + ' dětí'; }, 'Děti podle předchozího čerpání', true);
    var o5 = D.t5_obdobi;
    cols('c5a', o5.map(function (r) { return r.obdobi.split(' (')[0].replace(' pololetí', ' pol.'); }), [
      {name: 'U stejné organizace', color: RED, values: o5.map(function (r) { return r.podil_stejna_org; })},
      {name: 'V jakékoli aktivitě', color: GREY, values: o5.map(function (r) { return r.podil_jakakoli; })}], F.pct0, 'Pokračování podle období');
    hbars('c5b', D.t5_kategorie.filter(function (r) { return r.kategorie !== 'Ostatní / nezařazeno'; }).map(function (r) { return {label: r.kategorie, value: r.podil, text: F.pct(r.podil), tip: [r.kategorie, F.int(r.pokracuje) + ' z ' + F.int(r.aktivit) + ' aktivit']}; }), 'Pokračování podle druhu');
    timeline();
    for (var k in render) render[k]();
  }
  var t = null;
  draw();
  window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(draw, 150); });
})();
