"""One-off (but fully reproducible) fetch of the real GHS-UCDB Urban Centre polygon
geometries for our 4 study cities, at every 5-year epoch. This complements
Data/Builtup/ghsl_ucdb_extract.csv (which only has the pre-aggregated AREA attribute, no
geometry) with actual polygon boundaries, needed for the transit service-area analysis
(transit_service_area.py) and for QGIS visualization.

The source GeoPackage is a ~75 MB global file (all ~11,700 urban centres x 13 epochs) -
too large to vendor in this repository, so this script downloads it to a local cache
(gitignored) and extracts only our 4 cities' polygons into a small (~tens of KB) GeoJSON
that IS committed: Data/Builtup/builtup_polygons.geojson.

Re-run this script any time to regenerate that file from scratch; it is idempotent.
"""
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

from common import DATA_DIR

CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache"
ZIP_URL = (
    "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_UCDB_GLOBE_R2024A/"
    "GHS_UCDB_MTUC_GLOBE_R2024A/V1-2/GHS_UCDB_MTUC_GLOBE_R2024A_V1_2.zip"
)
GPKG_NAME = "GHS_UCDB_MTUC_GLOBE_R2024A.gpkg"
EPOCHS = [2005, 2010, 2015, 2020, 2025]

# ID_UC_G0 in the GHS-UCDB MTUC table for each study city (looked up once by name against
# the global table; hardcoded here since the ID is a permanent GHSL identifier, not
# something that needs re-deriving on every run)
CITY_IDS = {"Kerman": 6911, "Shiraz": 6141, "Yazd": 6585, "Hamedan": 3522}


def ensure_gpkg() -> Path:
    CACHE_DIR.mkdir(exist_ok=True)
    gpkg_path = CACHE_DIR / GPKG_NAME
    if gpkg_path.exists():
        return gpkg_path
    zip_path = CACHE_DIR / "ghs_ucdb_mtuc.zip"
    print(f"Downloading {ZIP_URL} (~35 MB)...")
    with requests.get(ZIP_URL, stream=True, timeout=180) as r:
        r.raise_for_status()
        with open(zip_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
    print("Extracting...")
    with zipfile.ZipFile(zip_path) as z:
        z.extract(GPKG_NAME, CACHE_DIR)
    zip_path.unlink()
    return gpkg_path


def extract_polygons(gpkg_path: Path) -> gpd.GeoDataFrame:
    frames = []
    for epoch in EPOCHS:
        layer = f"GHSL_UCDB_MTUC_{epoch}_GLOBE_R2024"
        ids_sql = ",".join(str(i) for i in CITY_IDS.values())
        gdf = gpd.read_file(gpkg_path, layer=layer, where=f"ID_UC_G0 IN ({ids_sql})")
        id_to_city = {v: k for k, v in CITY_IDS.items()}
        gdf["city"] = gdf["ID_UC_G0"].map(id_to_city)
        gdf["epoch"] = epoch
        frames.append(gdf[["city", "epoch", "geometry"]])
    combined = pd.concat(frames, ignore_index=True)
    combined = gpd.GeoDataFrame(combined, geometry="geometry", crs=frames[0].crs)
    return combined.to_crs("EPSG:4326")


def main():
    gpkg_path = ensure_gpkg()
    polygons = extract_polygons(gpkg_path)
    out_path = DATA_DIR / "Builtup" / "builtup_polygons.geojson"
    polygons.to_file(out_path, driver="GeoJSON")
    print(f"Wrote {out_path} ({len(polygons)} polygons: {len(CITY_IDS)} cities x {len(EPOCHS)} epochs)")
    print(polygons[["city", "epoch"]].to_string(index=False))


if __name__ == "__main__":
    main()
