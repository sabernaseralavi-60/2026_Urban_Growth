# Built-up Area Data

## Primary source used in this project: GHS-UCDB R2024A (real, downloaded, not simulated)

File: `ghsl_ucdb_extract.csv`

Downloaded directly (no Google Earth Engine account required) from the JRC open-data FTP:
`https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_UCDB_GLOBE_R2024A/GHS_UCDB_MTUC_GLOBE_R2024A/V1-2/GHS_UCDB_MTUC_GLOBE_R2024A_V1_2.zip`
(~35 MB, extracted `GHS_UCDB_MTUC_GLOBE_R2024A.csv`, filtered to the four matching rows:
`ID_MTUC_G0 = 6911` "Kerman", `6585` "Yazd", `6141` "Shiraz", `3522` "Hamedan" - all Iran).
Real polygon geometry for the same 4 cities x 5 epochs was also extracted from the
GeoPackage in the same archive - see `builtup_polygons.geojson` and
`Analysis/fetch_ghsl_polygons.py`.

Citation: Florczyk, A. et al. / JRC, *GHSL Urban Centre Database 2024*, European Commission,
Global Human Settlement Layer, https://ghsl.jrc.ec.europa.eu — Schiavina, M. et al. (2023),
"The Multi-temporal and Multi-dimensional Global Urban Centre Database", *Scientific Data*.
License: CC BY 4.0.

### Why UCDB instead of raw GHS-BUILT-S rasters

GHS-BUILT-S rasters (100 m / 10 m grid, global) are technically the "purer" built-up-surface
product, but each regional tile is hundreds of MB to several GB, requires GDAL/rasterio and a
correct equal-area reprojection + zonal statistics workflow to turn into a single city number,
and — critically — cannot be produced inside a text-only agent session without a heavyweight
geoprocessing stack. GHS-UCDB is the JRC's own **pre-computed zonal statistics** product: for
every one of the ~11,700 urban centres on Earth it already reports Urban Centre Area,
population, built-up surface, etc., per 5-year epoch, using the exact same underlying GHSL
built-up layers and the internationally standard "Urban Centre" delineation algorithm (Melchiorri
et al. 2018 — contiguous cells with density >= 1500/km2 and total population >= 50,000, applied
to a 1 km2 regular grid with the GHSL smoothing/gap-filling rules). It is the number the GHSL
team itself uses for cross-country urbanization comparisons, so it is a legitimate, citable,
peer-reviewed value — not an approximation invented for this project.

### Variable dictionary (columns kept from the original 170-column table)

| Column pattern | Meaning | Unit |
|---|---|---|
| `MT_UCA_KM2_YYYY` | **Urban Centre Area** — the full delineated built-up extent (equivalent to "Built-up Area" / Angel et al. "urban extent") | km2 |
| `MT_POP_TOT_YYYY` | GHS-POP modeled population within the Urban Centre | persons |
| `MT_POP_DEN_YYYY` | Population density (= POP_TOT / UCA) | persons/km2 |
| `MT_BUS_TOT_YYYY` | Built-up Surface — actual constructed footprint area within the Urban Centre (subset of UCA; open space inside the urban fabric is excluded) | m2 |
| `MT_BPC_TOT_YYYY` | Built-up surface per capita | m2/person |

`MT_UCA_KM2_*` (Urban Centre Area) is the variable used as **"Built-up Area"** throughout
this project's tables/figures, because it matches the international LCR/PGR sprawl-index
literature (Angel et al. 2011 / UN-Habitat), which defines land consumption on the *urban
extent*, not on the raw constructed-footprint fraction. `MT_BUS_TOT_*` is retained as a
secondary compactness indicator.

### Epoch-to-study-year mapping

GHSL epochs are fixed 5-year steps (…2005, 2010, 2015, 2020, 2025, 2030…). None of them fall
exactly on an Iranian-calendar target year, but every one of our 5 target years is within
**exactly 1 year** of an epoch — a coincidence worth stating explicitly rather than silently:

| Target year (Persian / Gregorian) | Nearest GHSL epoch | Offset |
|---|---|---|
| 1385 / 2006 | 2005 | -1 year |
| 1390 / 2011 | 2010 | -1 year |
| 1395 / 2016 | 2015 | -1 year |
| 1400 / 2021 | 2020 | -1 year |
| 1405 / 2026 | 2025 | -1 year (2030 exists in the table but is a **model forecast**, not an observation — never used) |

### Known data-quality issue to disclose in the report

Shiraz's `MT_UCA_KM2` **decreases** from 188 km2 (2015 epoch) to 177 km2 (2020) to 160 km2
(2025). A city's built-up extent essentially never shrinks in the absence of a disaster —
this is almost certainly an artifact of methodology changes between GHSL processing epochs
(e.g. a change in the Sentinel-1/2 built-up classifier or the Urban Centre density threshold
applied at each epoch) rather than real demolition. It is flagged here, propagated into the
Results tables, and discussed explicitly in `Final_Report` as a limitation — this is exactly
the kind of thing the optional Landsat/Sentinel GEE cross-validation script
(`Google_Earth_Engine/extraction_scripts.js`) is designed to independently check.

### Higher-resolution cross-check: Google Earth Engine (executed)

`Analysis/gee_extraction.py` derives built-up area independently from Landsat 5/7/8/9 and
Sentinel-2 (10-30 m, vs. GHSL's 100 m grid) for the same 5 years and the same buffer AOIs,
authenticated non-interactively via a GCP Service Account. Results are saved to
`gee_extraction_results.csv` in this folder, and `Analysis/density_calculation.py`
automatically detects and reports it alongside the GHSL series for cross-validation. Running
it live against the real Earth Engine archive surfaced a genuine, previously-undocumented-in-
this-project data issue: **Landsat 5 has zero scenes at all 4 study buffers for 2005-09 to
2007-04** (confirmed by binning the full mission archive - 0 images in that window vs. 99-203
images in adjacent 5-year bins), so 1385 (2006) automatically falls back to Landsat 7 instead.
See `Data/Satellite/sensor_year_matrix.md` for the full write-up. `Google_Earth_Engine/extraction_scripts.js`
is the equivalent interactive Code-Editor version for anyone without a service account.
