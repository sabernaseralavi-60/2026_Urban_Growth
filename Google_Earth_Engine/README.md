# Google Earth Engine Scripts

These scripts were **not executed by the research agent** — GEE requires interactive OAuth
sign-in to a Google account, which is not available in a non-interactive coding session. They
are complete, ready-to-run code for you to execute in the free
[GEE Code Editor](https://code.earthengine.google.com/). The project's headline numbers
(`Results/tables.xlsx`) currently run on the real GHS-UCDB dataset described in
`../Data/Builtup/README.md`, which needed no GEE account. Running these scripts gives you a
**higher-resolution, independently cross-validated** built-up-area series (30 m Landsat /
10 m Sentinel-2, vs. GHSL's 100 m grid).

## Files

| File | Purpose |
|---|---|
| `extraction_scripts.js` | Main pipeline: per city x per target year, picks the correct sensor (see `../Data/Satellite/sensor_year_matrix.md`), builds a cloud-free composite, computes NDBI/UI/MNDWI/NDVI, classifies built-up vs. non-built-up, exports the raster + a summary CSV. |
| `accuracy_assessment.js` | Stratified random-point accuracy assessment (Overall Accuracy, Kappa) against a manually labeled high-resolution reference — required before citing the extraction in a publication. |

## How to run

1. Sign in at https://code.earthengine.google.com/ with any Google account (free tier is enough for this AOI size).
2. Paste `extraction_scripts.js` into a new script, click **Run**.
3. Check the **Console** tab for per-city/year built-up area printouts (sanity check against `../Data/Builtup/ghsl_ucdb_extract.csv` — they should be in the same order of magnitude).
4. Open the **Tasks** tab, click **Run** on each `Export.image.toDrive` and the one `Export.table.toDrive` task. Files land in your Google Drive under a folder named `Urban_Growth_Kerman_Shiraz`.
5. Download `gee_extraction_results.csv` from Drive and place it at `../Data/Builtup/gee_extraction_results.csv`.
6. Re-run `Analysis/density_calculation.py` — it auto-detects that file and adds a "Landsat/Sentinel cross-check" column next to the GHSL-based figures.
7. For publication-grade accuracy reporting, upload each exported classified GeoTIFF as an Earth Engine Image asset, then run `accuracy_assessment.js` per city/year following the in-file instructions.

## Known limitations of this script (disclosed, not hidden)

- `classifyBuiltupThreshold()` is a fixed NDBI > 0 rule. It is fast and needs no training
  data, but per the methodology critique it should be validated with `accuracy_assessment.js`
  before being trusted, and recalibrated per city/year if Overall Accuracy falls below ~85%.
- `classifyBuiltupRandomForest()` is provided as a stub for a supervised alternative but
  needs manually digitized training polygons (an asset you create in the Code Editor), which
  is why it is not wired in by default.
- The 1405 (2026) composite is explicitly a partial-year composite (current date: 19 Jul
  2026) — re-run late in 1405 for a fuller composite once more imagery exists.
