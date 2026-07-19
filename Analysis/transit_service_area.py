"""Real geometry-based public-transport Service Area Analysis (addresses the peer-review
note that counting stops per km2 is too shallow): for each city, computes what SHARE OF THE
ACTUAL BUILT-UP POLYGON falls within standard pedestrian walking distances (400 m and 800 m,
the two thresholds most commonly used in transit-accessibility literature, e.g. Guerra,
Cervero & Tischler 2012) of a public-transport stop.

Inputs (both real, not simulated):
  - Data/Builtup/builtup_polygons.geojson (epoch=2025 - see fetch_ghsl_polygons.py): the
    actual GHS-UCDB Urban Centre polygon boundary, reprojected to each city's local UTM
    zone for metrically-correct buffering.
  - Live OpenStreetMap transit stop coordinates (bus stops, transit stop positions, bus
    stations, railway stations) queried via Overpass API - same present-day (~2026)
    cross-section used in transport_accessibility.py (run AFTER that script finishes to
    avoid hitting the shared public Overpass instance concurrently from two processes).

Output: Results/transit_service_area.csv with columns city, pct_builtup_within_400m,
pct_builtup_within_800m - the headline "transit accessibility" number for Final_Report /
the Quarto paper, replacing the shallower stops-per-km2 metric from the first draft (that
metric is still reported alongside it in transport_metrics.csv for continuity).
"""
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
from shapely.ops import unary_union

from common import AOI_CONFIG, DATA_DIR, RESULTS_DIR, ensure_results_dirs
from osm_utils import transit_stop_points

WALK_DISTANCES_M = [400, 800]
BUILTUP_EPOCH = 2025  # matches the present-day (~2026) OSM snapshot


def utm_epsg(lon: float, lat: float) -> int:
    zone = int((lon + 180) / 6) + 1
    return (32600 if lat >= 0 else 32700) + zone


def main() -> None:
    ensure_results_dirs()
    polygons = gpd.read_file(DATA_DIR / "Builtup" / "builtup_polygons.geojson")
    polygons = polygons[polygons.epoch == BUILTUP_EPOCH]

    rows = []
    for city, cfg in AOI_CONFIG["cities"].items():
        lon, lat, r_km = cfg["center_lon"], cfg["center_lat"], cfg["buffer_km"]
        print(f"Building service-area analysis for {city}...")

        builtup_wgs84 = polygons.loc[polygons.city == city, "geometry"].iloc[0]
        epsg = utm_epsg(lon, lat)
        builtup_utm = gpd.GeoSeries([builtup_wgs84], crs="EPSG:4326").to_crs(epsg).iloc[0]
        builtup_area_m2 = builtup_utm.area

        stop_coords = transit_stop_points(lon, lat, r_km)
        if not stop_coords:
            rows.append({"city": city, "n_transit_stops": 0,
                         "pct_builtup_within_400m": 0.0, "pct_builtup_within_800m": 0.0})
            continue

        stops_wgs84 = gpd.GeoSeries([Point(lo, la) for lo, la in stop_coords], crs="EPSG:4326")
        stops_utm = stops_wgs84.to_crs(epsg)

        row = {"city": city, "n_transit_stops": len(stop_coords), "utm_epsg": epsg,
               "builtup_area_km2": round(builtup_area_m2 / 1e6, 2)}
        for dist in WALK_DISTANCES_M:
            service_area = unary_union(stops_utm.buffer(dist).values)
            covered = builtup_utm.intersection(service_area).area
            pct = covered / builtup_area_m2 * 100 if builtup_area_m2 > 0 else 0.0
            row[f"pct_builtup_within_{dist}m"] = round(pct, 1)
        rows.append(row)
        print(f"  {city}: {len(stop_coords)} stops, "
              f"{row['pct_builtup_within_400m']}% of built-up area within 400m, "
              f"{row['pct_builtup_within_800m']}% within 800m")

    table = pd.DataFrame(rows)
    out_path = RESULTS_DIR / "transit_service_area.csv"
    table.to_csv(out_path, index=False)
    print(f"\nWrote {out_path}\n")
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
