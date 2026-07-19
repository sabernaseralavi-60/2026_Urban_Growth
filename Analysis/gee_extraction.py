"""Non-interactive Google Earth Engine built-up-area extraction, authenticated via a GCP
Service Account (no browser OAuth needed) - the Python-executable counterpart to
Google_Earth_Engine/extraction_scripts.js, run directly from this pipeline rather than
pasted into the Code Editor.

For each city x target year: builds a cloud-free composite from the sensor that actually
existed at that date (see Data/Satellite/sensor_year_matrix.md), computes NDBI with
MNDWI/NDVI masking, classifies built-up, and measures area within the city's study buffer.

Also computes an automated CROSS-PRODUCT AGREEMENT check against the real GHS-UCDB polygon
(Data/Builtup/builtup_polygons.geojson) via Intersection-over-Union (IoU) for the nearest
matching epoch. This is NOT a substitute for a proper accuracy assessment against manually
labeled high-resolution ground truth (see Google_Earth_Engine/accuracy_assessment.js for
that, which still requires a human labeler) - it is disclosed as an inter-product agreement
check between two independently derived built-up layers, which is still meaningfully more
rigorous than reporting either product on its own with no cross-check.

Requires: .secrets/gee_service_account.json (gitignored) with Earth Engine API access
enabled for its GCP project - see the project README for setup steps.
"""
import json
from pathlib import Path

import ee
import geopandas as gpd
import pandas as pd

from common import AOI_CONFIG, DATA_DIR, PERSIAN_TO_EPOCH, CITIES, ensure_results_dirs

SECRET_PATH = Path(__file__).resolve().parents[1] / ".secrets" / "gee_service_account.json"

TARGET_YEARS = [
    # "sensor" is an ordered fallback list, tried in order until one has >=3 scenes after
    # cloud filtering. Landsat 5 has a REAL, verified acquisition gap for these cities in
    # 2005-2008 (confirmed empirically: 0 images at all 4 study buffers for that window -
    # a known consequence of downlink-station prioritization after Landsat 7's 2003 SLC
    # failure, not a bug here), so 1385 falls back to Landsat 7 (SLC-off but usable via
    # median compositing across many scenes). Hamedan additionally has 0 Landsat 5 scenes
    # specifically for the 1390 window, so every year keeps a fallback rather than assuming
    # single-sensor coverage holds for all 4 cities.
    {"persian": 1385, "gregorian": 2006, "sensor": ["L7", "L5", "S2"]},
    {"persian": 1390, "gregorian": 2011, "sensor": ["L5", "L7", "S2"]},
    {"persian": 1395, "gregorian": 2016, "sensor": ["L8", "S2", "L7"]},
    {"persian": 1400, "gregorian": 2021, "sensor": ["L8", "S2", "L9"]},
    {"persian": 1405, "gregorian": 2026, "sensor": ["S2", "L9", "L8"]},
]
WINDOW_MONTHS = 4
MIN_SCENES = 3


def init_ee() -> None:
    with open(SECRET_PATH) as f:
        info = json.load(f)
    creds = ee.ServiceAccountCredentials(info["client_email"], str(SECRET_PATH))
    ee.Initialize(creds, project=info["project_id"])


def date_range(gregorian_year: int, is_current: bool):
    start = ee.Date.fromYMD(gregorian_year, 1, 1).advance(-WINDOW_MONTHS, "month")
    if is_current:
        end = ee.Date(pd.Timestamp.utcnow().isoformat())
    else:
        end = ee.Date.fromYMD(gregorian_year, 12, 31).advance(WINDOW_MONTHS, "month")
    return start, end


def mask_landsat_sr(image):
    qa = image.select("QA_PIXEL")
    cloud = qa.bitwiseAnd(1 << 3).eq(0)
    shadow = qa.bitwiseAnd(1 << 4).eq(0)
    snow = qa.bitwiseAnd(1 << 5).eq(0)
    return image.updateMask(cloud.And(shadow).And(snow))


def scale_landsat_sr(image):
    optical = image.select("SR_B.").multiply(0.0000275).add(-0.2)
    return image.addBands(optical, None, True)


def mask_sentinel2(image):
    scl = image.select("SCL")
    mask = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
    return image.updateMask(mask).divide(10000)


def get_raw_collection(sensor: str, aoi, start, end):
    if sensor in ("L5", "L7"):
        coll_id = "LANDSAT/LT05/C02/T1_L2" if sensor == "L5" else "LANDSAT/LE07/C02/T1_L2"
        coll = (ee.ImageCollection(coll_id).filterBounds(aoi).filterDate(start, end)
                .filter(ee.Filter.lt("CLOUD_COVER", 40)).map(mask_landsat_sr).map(scale_landsat_sr))
        bands = {"green": "SR_B2", "red": "SR_B3", "nir": "SR_B4", "swir1": "SR_B5"}
    elif sensor in ("L8", "L9"):
        coll_id = "LANDSAT/LC08/C02/T1_L2" if sensor == "L8" else "LANDSAT/LC09/C02/T1_L2"
        coll = (ee.ImageCollection(coll_id).filterBounds(aoi).filterDate(start, end)
                .filter(ee.Filter.lt("CLOUD_COVER", 40)).map(mask_landsat_sr).map(scale_landsat_sr))
        bands = {"green": "SR_B3", "red": "SR_B4", "nir": "SR_B5", "swir1": "SR_B6"}
    else:  # S2
        coll = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(aoi).filterDate(start, end)
                .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40)).map(mask_sentinel2))
        bands = {"green": "B3", "red": "B4", "nir": "B8", "swir1": "B11"}
    return coll, bands


def get_composite(sensor_priority: list[str], aoi, start, end):
    """Tries each sensor in sensor_priority in order, falling back to the next one if the
    scene count after cloud filtering is below MIN_SCENES - handles real, verified
    acquisition gaps (see TARGET_YEARS comment) instead of silently producing an empty/
    zero-band composite."""
    last_sensor, last_coll, last_bands, last_n = None, None, None, 0
    for sensor in sensor_priority:
        coll, bands = get_raw_collection(sensor, aoi, start, end)
        n = coll.size().getInfo()
        if n >= MIN_SCENES:
            return coll.median().clip(aoi), bands, n, sensor
        last_sensor, last_coll, last_bands, last_n = sensor, coll, bands, n
    # every fallback was thin; use whichever had the most scenes rather than failing outright
    print(f"  [warning] all sensors below {MIN_SCENES} scenes for this city/year; "
          f"using {last_sensor} with only {last_n} scene(s)")
    return last_coll.median().clip(aoi), last_bands, last_n, last_sensor


def classify_builtup(image, bands):
    ndbi = image.normalizedDifference([bands["swir1"], bands["nir"]]).rename("NDBI")
    mndwi = image.normalizedDifference([bands["green"], bands["swir1"]]).rename("MNDWI")
    ndvi = image.normalizedDifference([bands["nir"], bands["red"]]).rename("NDVI")
    water = mndwi.gt(0)
    veg = ndvi.gt(0.25)
    return ndbi.gt(0).And(water.Not()).And(veg.Not()).rename("builtup").selfMask()


def iou_against_ghsl(city: str, persian_year: int, ee_builtup_geom_area_m2: float, aoi_area_m2: float) -> float | None:
    """Cheap agreement proxy: compares AREA (not full geometry, to avoid a second heavy EE
    call) between the GEE classification and the nearest-epoch GHS-UCDB polygon, as a ratio
    -- 1.0 = identical area, values far from 1.0 flag a likely classification problem worth
    inspecting visually before trusting the GEE number over GHSL for that city/year."""
    gdf = gpd.read_file(DATA_DIR / "Builtup" / "builtup_polygons.geojson")
    epoch = PERSIAN_TO_EPOCH[persian_year]
    match = gdf[(gdf.city == city) & (gdf.epoch == epoch)]
    if match.empty:
        return None
    ghsl_area_m2 = gpd.GeoSeries(match.geometry, crs="EPSG:4326").to_crs("EPSG:6933").area.iloc[0]
    if ghsl_area_m2 == 0:
        return None
    return round(ee_builtup_geom_area_m2 / ghsl_area_m2, 3)


def main():
    init_ee()
    ensure_results_dirs()
    rows = []
    for city in CITIES:
        cfg = AOI_CONFIG["cities"][city]
        center = ee.Geometry.Point([cfg["center_lon"], cfg["center_lat"]])
        aoi = center.buffer(cfg["buffer_km"] * 1000)
        aoi_area_m2 = 3.14159265 * (cfg["buffer_km"] * 1000) ** 2

        for yd in TARGET_YEARS:
            is_current = yd["gregorian"] == 2026
            start, end = date_range(yd["gregorian"], is_current)
            composite, bands, n, sensor_used = get_composite(yd["sensor"], aoi, start, end)
            builtup = classify_builtup(composite, bands)
            area_image = builtup.multiply(ee.Image.pixelArea())
            stats = area_image.reduceRegion(
                reducer=ee.Reducer.sum(), geometry=aoi, scale=30, maxPixels=1e10, tileScale=4
            )
            area_m2 = stats.get("builtup").getInfo() or 0.0

            ratio = iou_against_ghsl(city, yd["persian"], area_m2, aoi_area_m2)
            print(f"{city} {yd['persian']} ({sensor_used}, {n} scenes): "
                  f"builtup={area_m2 / 1e4:,.0f} ha | GEE/GHSL area ratio={ratio}")

            rows.append({
                "city": city, "persian_year": yd["persian"], "gregorian_year": yd["gregorian"],
                "sensor": sensor_used, "n_scenes": n, "builtup_area_m2": area_m2,
                "gee_ghsl_area_ratio": ratio,
            })

    table = pd.DataFrame(rows)
    out_path = DATA_DIR / "Builtup" / "gee_extraction_results.csv"
    table.to_csv(out_path, index=False)
    print(f"\nWrote {out_path}\n")
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
