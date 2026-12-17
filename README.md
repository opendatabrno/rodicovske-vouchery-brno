# Rodičovské vouchery Brno – vyhodnocení 2024–2026

Statická webová stránka s analýzou programu Rodičovské vouchery (Brno iD), rozdělená do sedmi témat:

1. Kolik dětí podporu skutečně využilo (věk, části obce)
2. Kolik přidělených kreditů zůstalo nevyužitých
3. Proč se podpora nevyužije
4. Nové aktivity a pokračování
5. Pokračování po šesti měsících
6. Doplatky rodin, náklady a doby vyřízení
7. Druhy aktivit, sporty a zapojené organizace

Stránku tvoří `index.html` a `charts.js`. Nepotřebuje server ani žádné externí knihovny, takže ji můžete otevřít i přímo z disku.

## Obsah repozitáře

| Cesta | Co obsahuje |
|---|---|
| `index.html`, `charts.js` | Webová stránka; data jsou vložená přímo v `index.html` |
| `data.json`, `data/*.csv` | Souhrnné tabulky, ze kterých stránka vychází (bez údajů o jednotlivých dětech) |
| `data/katastralni_uzemi.geojson` | Zjednodušené hranice katastrálních území pro kartogram (zdroj: data.brno.cz) |
| `analysis/` | Skripty v Pythonu, které tabulky a stránku vytvářejí |
| `mapy.js` | Mapy organizací v kapitole 7 (knihovna Leaflet, podkladová mapa OpenStreetMap) |
| `export.js` | Export analýzy do PDF (tisk prohlížeče) a dat grafů do XLSX bez externích knihoven |
| `data/organizace_2026.csv` | Organizace zapojené v roce 2026 a jejich čerpání (bez kontaktních e-mailů) |
| `data/organizace_sidla.geojson`, `data/organizace_pobocky.geojson` | Souřadnice sídel a pobočky dohledané na webech organizací (vytváří GitHub Actions) |

## Aktualizace dat

Surová data (`RV-data.csv`, `RV_organizace.xlsx`) **nejsou součástí repozitáře**, protože obsahují osobní údaje. Pro přepočet je uložte lokálně do složky `vstup/`, kterou Git ignoruje, a spusťte:

```bash
pip install pandas openpyxl shapely
python analysis/nacti_data.py    # načte a vyčistí export
python analysis/analyza.py       # spočítá tabulky -> data.json, data/*.csv
python analysis/sestav_web.py    # vytvoří index.html
```

Hranice katastrálních území se mění jen výjimečně. Při jejich aktualizaci uložte do `vstup/katastralni_uzemi.geojson` vrstvu katastrálních území z data.brno.cz (stejný soubor stahuje repozitář `opendatabrno/ubytovaci-kapacity` do `data/zdroje/`) a spusťte `python analysis/priprav_mapu.py`.

## Mapy organizací (GitHub Actions)

Workflow `.github/workflows/organizace.yml` se spustí po každé změně `data/organizace_2026.csv` nebo skriptů pro mapy (případně ručně na kartě Actions → *Mapy organizací* → *Run workflow*). Doplní souřadnice sídel (adresní místa RÚIAN z data.brno.cz, mimo Brno OpenStreetMap/Nominatim), projde weby organizací s vlastní doménou a hledá na nich brněnské adresy (respektuje robots.txt, nejvýše 11 stránek na web) a znovu sestaví `index.html`.

## Zveřejnění přes GitHub Pages

Postupujte takto: Settings → Pages → Build and deployment → Source: *Deploy from a branch* → Branch: `main`, složka `/ (root)` → Save. Stránka pak poběží na adrese `https://<uživatel>.github.io/rodicovske-vouchery-brno/`.
