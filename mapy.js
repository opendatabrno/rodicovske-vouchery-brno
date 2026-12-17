/* Mapy organizací v kapitole 7 (Leaflet). Data: window.ORG_SIDLA, window.ORG_POBOCKY, window.POB_STAV. */
(function () {
  'use strict';
  var RED = '#da2128', NB = '\u00a0';
  function q(id) { return document.getElementById(id); }
  function msg(id, t) { var e = q(id); if (e) { e.classList.add('lmap-empty'); e.textContent = t; } }
  if (!window.L) { msg('ms-map', 'Mapu se nepodařilo načíst (chybí knihovna Leaflet).'); msg('mp-map', 'Mapu se nepodařilo načíst (chybí knihovna Leaflet).'); return; }
  function grp(v) { return String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, NB); }
  function norm(s) { return String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
  function card(lines) {
    var d = document.createElement('div');
    lines.forEach(function (l, i) { var p = document.createElement('div'); if (!i) { p.style.fontWeight = 'bold'; p.style.whiteSpace = 'normal'; p.style.maxWidth = '280px'; } p.textContent = l; d.appendChild(p); });
    return d;
  }
  // hranice Brna z vrstvy katastrálních území (window.GEO)
  var bb = [[90, 180], [-90, -180]];
  (window.GEO ? window.GEO.features : []).forEach(function (f) { f.geometry.coordinates.forEach(function (r) { r.forEach(function (c) {
    bb[0][0] = Math.min(bb[0][0], c[1]); bb[0][1] = Math.min(bb[0][1], c[0]); bb[1][0] = Math.max(bb[1][0], c[1]); bb[1][1] = Math.max(bb[1][1], c[0]); }); }); });
  function base(id) {
    var m = L.map(id, {scrollWheelZoom: false, zoomSnap: 0.5});
    // Podkladová mapa: OpenStreetMap (otevřená data, ODbL); při výpadku se přepne na zrcadlo OSM France.
    var ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">přispěvatelé OpenStreetMap</a>';
    var tl = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, attribution: ATTR}).addTo(m), chyb = 0;
    tl.on('tileerror', function () {
      if (++chyb === 6) { m.removeLayer(tl); L.tileLayer('https://{s}.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png', {subdomains: 'abc', maxZoom: 19, attribution: ATTR + ', dlaždice OSM France'}).addTo(m); }
    });
    if (window.GEO) L.geoJSON(window.GEO, {style: {color: '#888', weight: 0.6, fill: false}, interactive: false}).addTo(m);
    m.fitBounds(bb);
    m.on('click', function () { m.scrollWheelZoom.enable(); });
    return m;
  }
  /* vyhledávání podle názvu nebo IČO: items = [{label, ico, data}] */
  function search(boxId, items, pick) {
    var box = q(boxId); if (!box) return;
    var inp = box.querySelector('input'), ul = box.querySelector('ul'), hits = [], act = 0;
    function show() {
      var t = norm(inp.value.trim()); ul.innerHTML = ''; hits = [];
      if (t.length < 2) { ul.hidden = true; return; }
      hits = items.filter(function (it) { return norm(it.label).indexOf(t) >= 0 || it.ico.indexOf(t.replace(/\s/g, '')) === 0; }).slice(0, 10);
      if (!hits.length) { var li = document.createElement('li'); li.className = 'none'; li.textContent = 'Nic nenalezeno'; ul.appendChild(li); }
      hits.forEach(function (it, i) {
        var li = document.createElement('li'); li.textContent = it.label; var s = document.createElement('span'); s.textContent = ' · IČO ' + it.ico; li.appendChild(s);
        if (i === act) li.className = 'act';
        li.addEventListener('mousedown', function (e) { e.preventDefault(); choose(it); });
        ul.appendChild(li);
      });
      ul.hidden = false;
    }
    function choose(it) { inp.value = it.label; ul.hidden = true; pick(it); }
    inp.addEventListener('input', function () { act = 0; show(); });
    inp.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { act = Math.max(0, Math.min(hits.length - 1, act + (e.key === 'ArrowDown' ? 1 : -1))); show(); e.preventDefault(); }
      else if (e.key === 'Enter' && hits[act]) { choose(hits[act]); e.preventDefault(); }
      else if (e.key === 'Escape') ul.hidden = true;
    });
    inp.addEventListener('blur', function () { setTimeout(function () { ul.hidden = true; }, 150); });
    return inp;
  }

  /* ---------- Mapa sídel: velikost bodu = využité kredity 2026 ---------- */
  (function () {
    var S = window.ORG_SIDLA;
    if (!S || !S.features.length) { msg('ms-map', 'Souřadnice sídel se právě dopočítávají na GitHubu; mapa se zobrazí po jejich dokončení.'); return; }
    var m = base('ms-map'), feats = S.features.slice().sort(function (a, b) { return b.properties.kredity_2026 - a.properties.kredity_2026; });
    var max = Math.max.apply(null, feats.map(function (f) { return f.properties.kredity_2026; })) || 1;
    function rad(k) { return k > 0 ? 3 + 21 * Math.sqrt(k / max) : 4; }
    var sCerp = L.layerGroup().addTo(m), sBez = L.layerGroup().addTo(m), mk = {};
    feats.forEach(function (f) {
      var p = f.properties, k = p.kredity_2026, ll = [f.geometry.coordinates[1], f.geometry.coordinates[0]];
      var c = L.circleMarker(ll, k > 0 ? {radius: rad(k), color: '#ffffff', weight: 1, fillColor: RED, fillOpacity: 0.72}
                                       : {radius: rad(0), color: '#404040', weight: 1.5, fillColor: '#ffffff', fillOpacity: 1});
      var lines = [p.nazev, 'Typ: ' + p.typ, 'IČO: ' + p.ico, 'Sídlo: ' + p.sidlo,
        k > 0 ? 'Děti: ' + grp(p.deti_2026) + ' · aktivit: ' + grp(p.aktivit_2026) : 'V roce 2026 bez čerpání kreditů',
        k > 0 ? 'Využité kredity 2026: ' + grp(k) + NB + 'Kč' : ''];
      if (p.presnost === 'střed obce' || p.presnost === 'část obce') lines.push('Poloha je jen přibližná (' + p.presnost + ').');
      c.bindTooltip(card(lines.filter(Boolean)), {direction: 'top', opacity: 1, className: 'ltip'});
      (k > 0 ? sCerp : sBez).addLayer(c); mk[p.ico] = {c: c, ll: ll, k: k};
    });
    // legenda
    var lg = q('ms-legend'), svgNS = 'http://www.w3.org/2000/svg';
    [10000, 100000, 1000000].filter(function (v) { return v <= max; }).concat(['0']).forEach(function (v) {
      var s = document.createElement('span'), sv = document.createElementNS(svgNS, 'svg'), r = v === '0' ? rad(0) : rad(v), d = 2 * r + 4;
      sv.setAttribute('width', d); sv.setAttribute('height', d);
      var ci = document.createElementNS(svgNS, 'circle'); ci.setAttribute('cx', d / 2); ci.setAttribute('cy', d / 2); ci.setAttribute('r', r);
      if (v === '0') { ci.setAttribute('fill', '#fff'); ci.setAttribute('stroke', '#404040'); ci.setAttribute('stroke-width', '1.5'); }
      else { ci.setAttribute('fill', RED); ci.setAttribute('fill-opacity', '0.72'); }
      sv.appendChild(ci); s.appendChild(sv);
      s.appendChild(document.createTextNode(v === '0' ? 'bez čerpání v roce 2026' : grp(v) + NB + 'Kč')); lg.appendChild(s);
    });
    // filtr
    var seg = document.querySelector('.seg[data-for="ms"]');
    function filtr(v) { [[sCerp, v !== 'bez'], [sBez, v !== 'cerp']].forEach(function (x) { if (x[1]) x[0].addTo(m); else m.removeLayer(x[0]); }); }
    if (seg) seg.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) filtr(b.getAttribute('data-v')); });
    search('ms-search', feats.map(function (f) { return {label: f.properties.nazev, ico: f.properties.ico}; }), function (it) {
      var x = mk[it.ico]; if (!x) return;
      if (seg) { var b = seg.querySelector('button[data-v="vse"]'); if (b) b.click(); }
      m.setView(x.ll, 16); x.c.openTooltip();
    });
    var n = feats.length, cerp = feats.filter(function (f) { return f.properties.kredity_2026 > 0; }).length;
    var mimo = feats.filter(function (f) { return !f.properties.v_brne; }).length;
    var pribl = feats.filter(function (f) { return f.properties.presnost === 'střed obce' || f.properties.presnost === 'část obce'; }).length, chybi = (window.ORG_POCET || n) - n;
    q('ms-info').textContent = 'Na mapě je ' + grp(n) + ' organizací: ' + grp(cerp) + ' s čerpáním v roce 2026 a ' + grp(n - cerp) + ' bez čerpání. ' +
      grp(mimo) + ' z nich sídlí mimo Brno – zobrazíte je oddálením mapy nebo vyhledáním.' + (pribl ? ' U ' + grp(pribl) + ' organizací se podařilo určit jen obec nebo její část, bod je proto jen přibližný.' : '') + (chybi > 0 ? ' Sídlo ' + grp(chybi) + ' organizací se nepodařilo dohledat.' : '');
  })();

  /* ---------- Mapa poboček: jednoduchá bodová mapa ---------- */
  (function () {
    var P = window.ORG_POBOCKY, st = window.POB_STAV;
    if (!P) { msg('mp-map', 'Pobočky se právě dohledávají na GitHubu; mapa se zobrazí po dokončení.'); return; }
    if (!P.features.length) { msg('mp-map', 'Na webech organizací se nepodařilo najít žádné brněnské adresy.'); return; }
    var m = base('mp-map'), all = [], byIco = {};
    P.features.forEach(function (f) {
      var p = f.properties, ll = [f.geometry.coordinates[1], f.geometry.coordinates[0]];
      var c = L.circleMarker(ll, {radius: 5, color: '#ffffff', weight: 1, fillColor: RED, fillOpacity: 0.85}).addTo(m);
      c.bindTooltip(card([p.nazev, p.adresa, p.je_sidlo ? 'Adresa je zároveň sídlem organizace.' : 'Nalezeno na webu organizace.']), {direction: 'top', opacity: 1, className: 'ltip'});
      var pop = document.createElement('div'), b = document.createElement('b'); b.textContent = p.nazev; pop.appendChild(b);
      pop.appendChild(document.createElement('br')); pop.appendChild(document.createTextNode(p.adresa));
      if (/^https?:\/\//.test(p.zdroj)) { pop.appendChild(document.createElement('br')); var a = document.createElement('a'); a.href = p.zdroj; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Zdrojová stránka'; pop.appendChild(a); }
      c.bindPopup(pop);
      all.push(c); (byIco[p.ico] = byIco[p.ico] || {label: p.nazev, ico: p.ico, c: []}).c.push(c);
    });
    var reset = q('mp-reset');
    function vse() { all.forEach(function (c) { c.setStyle({fillOpacity: 0.85, opacity: 1}); }); if (reset) reset.hidden = true; }
    if (reset) reset.addEventListener('click', function () { vse(); var i = q('mp-search').querySelector('input'); i.value = ''; m.fitBounds(bb); });
    search('mp-search', Object.keys(byIco).map(function (k) { return byIco[k]; }), function (it) {
      var sel = byIco[it.ico].c;
      all.forEach(function (c) { var on = sel.indexOf(c) >= 0; c.setStyle({fillOpacity: on ? 1 : 0.12, opacity: on ? 1 : 0.2}); if (on) c.bringToFront(); });
      if (sel.length === 1) { m.setView(sel[0].getLatLng(), 16); sel[0].openTooltip(); } else m.fitBounds(L.featureGroup(sel).getBounds().pad(0.3));
      if (reset) reset.hidden = false;
    });
    q('mp-info').textContent = st ? ('Weby se podařilo načíst u ' + grp(st.web_nacten) + ' z ' + grp(st.s_vlastni_domenou) + ' organizací s vlastní doménou; brněnskou adresu jsme našli u ' +
      grp(st.s_nalezenou_adresou) + ' z nich. Na mapě je ' + grp(st.adres) + ' míst, z toho ' + grp(st.adres_mimo_sidlo) + ' jinde než v sídle. Stav ke dni ' + st.datum.split('-').reverse().join('. ').replace(/^0/, '') + '.') : '';
  })();
})();
