# QGIS Project Setup

QGIS is not installed in the agent's execution environment, so no `.qgz` binary project file
could be generated or tested here. This folder instead documents exactly how to (re)build one
in a few minutes, and `GIS/pyqgis_load_layers.py` automates most of it.

## Quick setup (manual)

1. Install QGIS 3.28 LTR or newer (https://qgis.org/download/).
2. Open QGIS, create a new project, set the project CRS to `EPSG:4326` (WGS 84).
3. **Add the study-area buffers**: Layer > Add Layer > Add Vector Layer, or run
   `GIS/pyqgis_load_layers.py` in the Python Console (Plugins > Python Console > paste
   script content > Enter) to generate them programmatically from `Data/aoi_config.json`
   so they always match the GEE/Python AOI definitions exactly.
4. **Add classified built-up rasters** (once you have run the GEE export, see
   `Google_Earth_Engine/README.md`): Layer > Add Layer > Add Raster Layer, point at each
   `Data/Builtup/*.tif`. Symbolize as a single-band paletted layer (built-up = solid fill,
   background = transparent) so you can visually stack the 5 target years and see the
   sprawl pattern.
5. **Add the results table** for map labeling: Layer > Add Layer > Add Vector Layer >
   choose `Results/tables.xlsx` (GDAL's XLSX driver reads it directly as a delimited
   sheet-layer without needing to export to CSV first).
6. Save as `GIS/QGIS_projects/urban_growth_kerman_shiraz.qgz`.

## Recommended layer styling for the final map figures

- Built-up rasters: categorized single symbol per year, using a sequential color ramp
  (e.g. `YlOrRd`) so earlier years read as pale and 1405 reads as the darkest/most
  saturated - visually communicates growth without needing 5 separate maps.
- Study-area buffers: no fill, dashed outline, labeled with city name + buffer radius.
- Suggested export: Project > Import/Export > Export Map to Image, 300 DPI, for direct
  inclusion in `Final_Report/research_report.docx` alongside the matplotlib figures in
  `Results/figures/`.

## Why no fixed administrative boundary layer is included

Per the (revised) methodology, municipal boundaries are intentionally excluded from the
analysis layers because they were redrawn multiple times between 1385 and 1405 for both
cities (see `Final_Report`, Methods > Study Area). If you want them for cartographic context
only (not for any calculation), Iran's administrative boundaries are available from the
[GADM](https://gadm.org/) or [HDX Iran Admin Boundaries](https://data.humdata.org/dataset/cod-ab-irn)
datasets - add as a background reference layer, styled as a thin grey outline, clearly
distinguished from the buffer-based study-area layer used for all quantitative results.
