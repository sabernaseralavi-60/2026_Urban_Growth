# Topography and Urban Sprawl in Four Iranian Provincial Capitals (1385-1405 / 2006-2026)

Reproducible research project comparing physical growth, population, density and urban
sprawl of **Kerman, Yazd, Shiraz, and Hamedan**, Iran, over a 20-year window, testing whether
topographic expansion constraint (flat desert plain vs. mountain-ringed) shapes the balance
between land consumption and population growth.

**Read the full paper:** [`Final_Report/research_report.pdf`](Final_Report/research_report.pdf)
(or the [HTML version](Final_Report/research_report.html)) - built with Quarto + Python,
LaTeX-typeset formulas, every number computed live from `Results/*.csv` at render time.

## Status of this repository

This project went through two rounds of methodological critique (design-stage, then a
post-draft peer-review-style critique) and both are documented and addressed in the paper
(Methods, Section 4.6). Concretely, as of the current build:

- **Population** (`Data/Population/`): **real** Statistical Centre of Iran census figures for
  1385/1390/1395, for all 4 cities. No census exists for 1400 or 1405 (interval extended
  5→10 years in 1399; next census fieldwork begins 1 Aban 1405) - see `Data/Population/SOURCES.md`.
  **All core/headline statistics use only the real 1385-1395 decade**; 1400/1405 are a
  clearly separated, transparently modeled "Outlook."
- **Built-up area** (`Data/Builtup/`): **real** GHS-UCDB R2024A data (JRC/European Commission)
  for all 4 cities across all 5 target years, including real polygon geometries (not just the
  area attribute) extracted from the source GeoPackage.
- **Topographic constraint** (`Results/topographic_constraint.csv`): **real** SRTM elevation
  sampling (225 points/city via the Open Topo Data API) - a quantitative index, not an
  assertion. Result: Yazd and Kerman are more open than Shiraz and Hamedan, but Kerman is a
  genuine borderline case (Sahib-al-Zaman range) - reported as such, not smoothed over.
- **Transit Service Area Analysis** (`Analysis/transit_service_area.py`): **real** geometry
  (buffers around live-queried OSM transit stops intersected with the actual built-up polygon
  in local UTM projection) - not a stops-per-km² proxy.
- **Density, LCR/PGR sprawl indices, all tables and figures** (`Analysis/`, `Results/`): fully
  computed from the above real data.
- **Google Earth Engine cross-check** (`Analysis/gee_extraction.py`, `Google_Earth_Engine/`):
  code is complete and authenticates non-interactively via a GCP Service Account, but at the
  time of this build GCP IAM permissions for that service account had not yet finished
  propagating - see that folder's README. Re-run `Analysis/gee_extraction.py` once available;
  the Quarto report auto-includes a Section 5.6 once `Data/Builtup/gee_extraction_results.csv`
  exists.
- **QGIS** (`GIS/`): QGIS was not installed in the build environment; a PyQGIS automation
  script and step-by-step setup guide are provided instead.

## Folder structure

```
Urban_Growth_Kerman_Shiraz/
├── Data/
│   ├── Population/          real census (1385-1395) + documented extrapolation (1400,1405), 4 cities
│   ├── Builtup/              real GHS-UCDB extract + real polygon geometries + GEE export slot
│   ├── Satellite/            sensor-year availability matrix
│   └── aoi_config.json       single source of truth: city centers, buffer radii, 2x2 design
├── Google_Earth_Engine/       extraction_scripts.js, accuracy_assessment.js (JS, run in Code Editor)
├── GIS/                       PyQGIS automation script + setup README
├── Analysis/                  population, density, sprawl index, topography, transit, tables, figures
├── Results/                   tables.xlsx, figures/*.png, and all intermediate CSVs
└── Final_Report/              research_report.qmd (Quarto/Python + LaTeX) -> .html / .pdf
```

## Reproducing everything from scratch

```bash
pip install -r requirements.txt

cd Analysis
python population_projection.py       # -> Data/Population/population_estimated.csv
python fetch_ghsl_polygons.py         # -> Data/Builtup/builtup_polygons.geojson (downloads ~35MB GHSL zip, cached in .cache/)
python topographic_constraint.py      # -> Results/topographic_constraint.csv (needs internet, ~1 req/s)
python transport_accessibility.py     # -> Results/transport_metrics.csv (needs internet, Overpass API)
python transit_service_area.py        # -> Results/transit_service_area.csv (run AFTER transport_accessibility.py finishes, same shared Overpass instance)
python density_calculation.py         # -> Results/density_table.csv
python sprawl_index.py                # -> Results/sprawl_index_table.csv
python generate_tables.py             # -> Results/tables.xlsx
python generate_figures.py            # -> Results/figures/*.png

cd ../Final_Report
quarto render research_report.qmd --to html
quarto render research_report.qmd --to pdf
```

Every `Analysis/*.py` script is independently runnable (each re-derives its inputs via
`Analysis/common.py`), so you can re-run just the one you changed. The Quarto document
re-reads all `Results/*.csv` at render time - no numbers are hardcoded in the report.

## Optional: add the higher-resolution Google Earth Engine built-up series

Two ways to run the satellite cross-check:

**A. Non-interactive (Service Account), from this pipeline:**
1. Create a GCP project, enable the Earth Engine API, create a Service Account with the
   `Earth Engine Resource Viewer` and `Service Usage Consumer` roles, download its JSON key.
2. Save the key to `.secrets/gee_service_account.json` (gitignored - never commit this).
3. `pip install earthengine-api` then `python Analysis/gee_extraction.py`.
4. Re-render the Quarto report - Section 5.6 (satellite cross-check) appears automatically.

**B. Interactive (Code Editor), manual:**
1. Paste `Google_Earth_Engine/extraction_scripts.js` into https://code.earthengine.google.com/,
   sign in with any Google account, run it, export the results (see that folder's README).
2. Save the exported CSV to `Data/Builtup/gee_extraction_results.csv`.
3. Re-run `density_calculation.py` onward - it auto-detects the file.

## Citation / data attribution

- Statistical Centre of Iran (SCI), National Population and Housing Census, 1385/1390/1395.
- Schiavina, M., Melchiorri, M., Pesaresi, M. et al. (2024). *GHS-UCDB R2024A - GHS Urban
  Centre Database*. European Commission, Joint Research Centre. CC BY 4.0.
- Open Topo Data (SRTM 90m), https://www.opentopodata.org.
- OpenStreetMap contributors, queried via the Overpass API. ODbL license.
- Landsat 5/7/8/9 (USGS/NASA) and Sentinel-2 (ESA/Copernicus), via Google Earth Engine.
- Angel, S., Parent, J., Civco, D.L., Blei, A.M. (2011). *Making Room for a Planet of Cities*.
  Lincoln Institute of Land Policy. (LCR/PGR methodology)
