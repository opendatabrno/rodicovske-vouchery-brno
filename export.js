/* Export analýzy do PDF (tisk prohlížeče) a dat grafů do XLSX – bez externích knihoven. */
(function () {
  'use strict';
  var D = window.DATA || {};

  /* ---------- minimální zapisovač XLSX (ZIP bez komprese, inline řetězce) ---------- */
  var CRC = (function () { var t = [], c, n, k; for (n = 0; n < 256; n++) { c = n; for (k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  function crc32(b) { var c = 0xFFFFFFFF; for (var i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  var enc = new TextEncoder();
  function zip(files) {
    var parts = [], central = [], off = 0;
    function u16(v) { return [v & 255, (v >>> 8) & 255]; }
    function u32(v) { return [v & 255, (v >>> 8) & 255, (v >>> 16) & 255, (v >>> 24) & 255]; }
    files.forEach(function (f) {
      var name = enc.encode(f[0]), data = enc.encode(f[1]), crc = crc32(data);
      var head = [].concat(u32(0x04034b50), u16(20), u16(0x0800), u16(0), u16(0), u16(0x21), u32(crc), u32(data.length), u32(data.length), u16(name.length), u16(0));
      parts.push(new Uint8Array(head), name, data);
      central.push([].concat(u32(0x02014b50), u16(20), u16(20), u16(0x0800), u16(0), u16(0), u16(0x21), u32(crc), u32(data.length), u32(data.length),
        u16(name.length), u16(0), u16(0), u16(0), u16(0), u32(0), u32(off)), name);
      off += head.length + name.length + data.length;
    });
    var cdSize = 0, cd = [];
    for (var i = 0; i < central.length; i += 2) { cd.push(new Uint8Array(central[i]), central[i + 1]); cdSize += central[i].length + central[i + 1].length; }
    var end = new Uint8Array([].concat(u32(0x06054b50), u16(0), u16(0), u16(files.length), u16(files.length), u32(cdSize), u32(off), u16(0)));
    return new Blob(parts.concat(cd, [end]), {type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'});
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ''); }
  function colName(i) { var s = ''; i++; while (i) { var m = (i - 1) % 26; s = String.fromCharCode(65 + m) + s; i = Math.floor((i - 1) / 26); } return s; }
  function sheetXml(sh) {
    var rows = ['<row r="1">' + sh.cols.map(function (c, j) { return '<c r="' + colName(j) + '1" t="inlineStr" s="1"><is><t>' + esc(c[1]) + '</t></is></c>'; }).join('') + '</row>'];
    sh.rows.forEach(function (r, i) {
      var n = i + 2;
      rows.push('<row r="' + n + '">' + sh.cols.map(function (c, j) {
        var v = r[c[0]], ref = colName(j) + n;
        if (v == null || v === '') return '';
        if (typeof v === 'number' && isFinite(v)) return '<c r="' + ref + '" s="' + (c[2] === 'pct' ? 2 : c[2] === 'dec' ? 4 : 3) + '"><v>' + v + '</v></c>';
        if (typeof v === 'boolean') v = v ? 'ano' : 'ne';
        return '<c r="' + ref + '" t="inlineStr"><is><t xml:space="preserve">' + esc(v) + '</t></is></c>';
      }).join('') + '</row>');
    });
    var widths = sh.cols.map(function (c, j) { var w = Math.max(c[1].length, 8); sh.rows.slice(0, 200).forEach(function (r) { var v = r[c[0]]; if (v != null) w = Math.max(w, String(v).length); }); return '<col min="' + (j + 1) + '" max="' + (j + 1) + '" width="' + Math.min(70, w + 2) + '" customWidth="1"/>'; });
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' +
      '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>' +
      '<cols>' + widths.join('') + '</cols><sheetData>' + rows.join('') + '</sheetData></worksheet>';
  }
  function xlsx(sheets, filename) {
    var used = {};
    sheets.forEach(function (sh) { var n = sh.name.replace(/[\[\]\*\?\/\\:]/g, ' ').slice(0, 31), k = n, i = 2; while (used[k]) k = n.slice(0, 28) + ' ' + i++; used[k] = 1; sh.sheet = k; });
    var files = [
      ['[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>' +
        sheets.map(function (s, i) { return '<Override PartName="/xl/worksheets/sheet' + (i + 1) + '.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'; }).join('') + '</Types>'],
      ['_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'],
      ['xl/workbook.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>' +
        sheets.map(function (s, i) { return '<sheet name="' + esc(s.sheet) + '" sheetId="' + (i + 1) + '" r:id="rId' + (i + 1) + '"/>'; }).join('') + '</sheets></workbook>'],
      ['xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
        sheets.map(function (s, i) { return '<Relationship Id="rId' + (i + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet' + (i + 1) + '.xml"/>'; }).join('') +
        '<Relationship Id="rId' + (sheets.length + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'],
      ['xl/styles.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' +
        '<numFmts count="1"><numFmt numFmtId="164" formatCode="0.0%"/></numFmts>' +
        '<fonts count="2"><font><sz val="11"/><name val="Arial"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Arial"/></font></fonts>' +
        '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFDA2128"/><bgColor indexed="64"/></patternFill></fill></fills>' +
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>' +
        '<cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"><alignment wrapText="1" vertical="top"/></xf>' +
        '<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="3" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="4" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>' +
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>']
    ].concat(sheets.map(function (s, i) { return ['xl/worksheets/sheet' + (i + 1) + '.xml', sheetXml(s)]; }));
    var a = document.createElement('a'), url = URL.createObjectURL(zip(files));
    a.href = url; a.download = filename; document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1000);
  }

  /* ---------- popisy sloupců a obsah jednotlivých exportů ---------- */
  var L_ = {rocnik: 'Ročník', deti_s_voucherem: 'Děti s voucherem', deti_vyuzily: 'Děti, které voucher využily', podil_vyuzilo: 'Podíl dětí, které voucher využily',
    skupina: 'Věková skupina (roky)', vek: 'Věk (roky)', vouchery: 'Děti s voucherem', vyuzily: 'Děti, které voucher využily', katastralni_uzemi: 'Katastrální území',
    prideleno: 'Přidělené kredity (Kč)', vyuzito: 'Využité kredity (Kč)', nevyuzito: 'Nevyužité kredity (Kč)', podil_nevyuzito: 'Podíl nevyužitých kreditů',
    nevyuzito_deti_bez_cerpani: 'Nevyužito – děti bez čerpání (Kč)', nevyuzito_zbytky: 'Nevyužito – zbytky po částečném čerpání (Kč)', zbytky_pod_300: 'Zbytky pod 300 Kč (Kč)',
    deti_zbytek_pod_300: 'Děti se zbytkem pod 300 Kč', deti_bez_cerpani: 'Děti bez čerpání', z_toho_s_neuspesnou_nabidkou: 'Z toho jen s neúspěšnou nabídkou',
    z_toho_bez_jakekoli_nabidky: 'Z toho bez jakékoli nabídky', vysledek: 'Výsledek nabídky', nabidek: 'Počet nabídek', kredity: 'Kredity (Kč)', podil: 'Podíl', poradi: 'Pořadí',
    mesic: 'Měsíc žádosti', deti: 'Děti', bez_cerpani: 'Děti bez čerpání', podil_bez_cerpani: 'Podíl dětí bez čerpání', deti_cerpajici: 'Děti, které čerpaly',
    poprve_cerpali: 'Čerpaly poprvé', uz_drive_cerpali: 'Čerpaly už dříve', z_nich_nova_organizace: 'Z nich přidaly novou organizaci', z_nich_jen_stejne_organizace: 'Z nich jen stejné organizace',
    obdobi: 'Období začátku aktivity', aktivit: 'Počet aktivit', pokracuje_stejna_org: 'Pokračovalo u stejné organizace', pokracuje_jakakoli: 'Pokračovalo v jakékoli aktivitě',
    podil_stejna_org: 'Podíl – stejná organizace', podil_jakakoli: 'Podíl – jakákoli aktivita', kategorie: 'Druh aktivity', pokracuje: 'Pokračovalo u stejné organizace',
    cena_celkem: 'Celková cena aktivit (Kč)', doplatky: 'Doplatky rodin (Kč)', podil_doplatku: 'Podíl doplatků na ceně', prum_doplatek: 'Průměrný doplatek (Kč)',
    median_doplatek: 'Medián doplatku (Kč)', prum_cena: 'Průměrná cena (Kč)', median_cena: 'Medián ceny (Kč)', prum_kredity: 'Průměrně kredity (Kč)',
    krok: 'Krok', pripadu: 'Počet případů', median_dni: 'Medián (dny)', podil_kreditu: 'Podíl na využitých kreditech', sport: 'Sport', typ: 'Typ organizace',
    organizaci: 'Počet organizací', organizace: 'Organizace', nazev: 'Organizace', ico: 'IČO', sidlo: 'Sídlo', spoluucast: 'Obvyklá spoluúčast (%)', domena: 'Doména webu',
    deti_2026: 'Děti 2026', aktivit_2026: 'Aktivity 2026', kredity_2026: 'Využité kredity 2026 (Kč)', presnost: 'Přesnost polohy', v_brne: 'Sídlo v Brně',
    adresa: 'Adresa', zdroj: 'Zdrojová stránka', je_sidlo: 'Je zároveň sídlem', lat: 'Zeměpisná šířka', lon: 'Zeměpisná délka'};
  function fmtOf(k) { return /^(podil|mira)/.test(k) ? 'pct' : k === 'median_dni' || k === 'lat' || k === 'lon' ? 'dec' : ''; }
  function table(key, name) {
    var rows = (D[key] || []).slice();
    if (!rows.length) return null;
    var keys = Object.keys(rows[0]);
    return {name: name, rows: rows, cols: keys.map(function (k) { return [k, L_[k] || k, fmtOf(k)]; })};
  }
  function geoTable(fc, name, drop) {
    if (!fc || !fc.features.length) return null;
    var rows = fc.features.map(function (f) { var r = {}; for (var k in f.properties) if (drop.indexOf(k) < 0) r[k] = f.properties[k]; r.lat = f.geometry.coordinates[1]; r.lon = f.geometry.coordinates[0]; return r; });
    return {name: name, rows: rows, cols: Object.keys(rows[0]).map(function (k) { return [k, L_[k] || k, fmtOf(k)]; })};
  }
  // graf/karta -> list dat (vždy všechny ročníky; v XLSX lze filtrovat)
  var EXP = [
    ['c1a', 'Využití voucheru – ročníky', function () { return [table('t1_rocniky', 'Ročníky')]; }],
    ['c1b', 'Podíl využití podle věku', function () { return [table('t1_vek_skupiny', 'Věkové skupiny')]; }],
    ['c1c', 'Počet dětí podle věku', function () { return [table('t1_vek', 'Věk')]; }],
    ['uz-table', 'Katastrální území', function () { return [table('t1_uzemi', 'Katastrální území')]; }],
    ['c2a', 'Nevyužité kredity', function () { return [table('t2_rocniky', 'Nevyužité kredity')]; }],
    ['c2b', 'Složení nevyužitých kreditů', function () { return [table('t2_rocniky', 'Nevyužité kredity')]; }],
    ['c3a', 'Děti bez čerpání', function () { return [table('t3_bez_cerpani', 'Děti bez čerpání')]; }],
    ['c3b', 'Bez čerpání podle měsíce žádosti', function () { return [table('t3_mesic_zadosti', 'Měsíc žádosti')]; }],
    ['karta-nabidky', 'Výsledek nabídek', function () { return [table('t3_nabidky', 'Výsledek nabídek')]; }],
    ['c4', 'Nové a pokračující děti', function () { return [table('t4', 'Předchozí čerpání')]; }],
    ['c5a', 'Pokračování podle období', function () { return [table('t5_obdobi', 'Podle období')]; }],
    ['c5b', 'Pokračování podle druhu', function () { return [table('t5_kategorie', 'Podle druhu')]; }],
    ['karta-t5', 'Pokračování – tabulka', function () { return [table('t5_obdobi', 'Podle období')]; }],
    ['karta-doplatky', 'Doplatky rodin', function () { return [table('t6_doplatky', 'Doplatky')]; }],
    ['c6', 'Průměrný doplatek podle druhu', function () { return [table('t6_kategorie', 'Doplatek podle druhu')]; }],
    ['c6t', 'Doba vyřízení nabídek', function () { return [table('t6_doby', 'Doba vyřízení')]; }],
    ['c7a', 'Kredity podle druhu aktivity', function () { return [table('t7_kategorie', 'Druhy aktivit')]; }],
    ['c7b', 'Sporty', function () { return [table('t7_sporty', 'Sporty')]; }],
    ['c7c', 'Typy organizací', function () { return [table('t7_typy', 'Typy organizací')]; }],
    ['top', 'Top 20 organizací', function () { return [table('t7_top_org', 'Top 20 organizací')]; }],
    ['ms-map', 'Sídla organizací 2026', function () { return [geoTable(window.ORG_SIDLA, 'Sídla organizací 2026', [])]; }],
    ['mp-map', 'Pobočky organizací', function () { return [geoTable(window.ORG_POBOCKY, 'Pobočky organizací', [])]; }]
  ];
  function slug(s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_|_$/g, '').toLowerCase(); }
  var hotova = {};
  EXP.forEach(function (e) {
    var el = document.getElementById(e[0]), card = el && el.closest('.card');
    if (!card || hotova[card.id || e[0]]) return;
    hotova[card.id || e[0]] = 1;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'dl'; b.textContent = 'XLSX';
    b.title = 'Stáhnout data grafu do Excelu (' + e[1] + ')'; b.setAttribute('aria-label', b.title);
    b.addEventListener('click', function () { var sh = e[2]().filter(Boolean); if (sh.length) xlsx(sh, 'rodicovske_vouchery_' + slug(e[1]) + '.xlsx'); });
    card.appendChild(b);
  });
  var bx = document.getElementById('export-xlsx');
  if (bx) bx.addEventListener('click', function () {
    var seen = {}, sh = [];
    EXP.forEach(function (e) { e[2]().forEach(function (s) { if (s && !seen[s.name]) { seen[s.name] = 1; sh.push(s); } }); });
    xlsx(sh, 'rodicovske_vouchery_brno_data.xlsx');
  });
  var bp = document.getElementById('export-pdf');
  if (bp) bp.addEventListener('click', function () { window.print(); });
  window.RV_XLSX = xlsx; // pro testování
})();
