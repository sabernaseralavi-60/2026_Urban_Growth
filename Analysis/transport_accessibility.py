"""Supplementary transport analysis (bounded scope per the project brief): relates urban
density to major road-network extent and public-transport stop accessibility, using
present-day OpenStreetMap data queried live from the Overpass API - no API key needed.

DISCLOSED LIMITATION: OSM only reflects the CURRENT (~2026) road/transit network. There is
no reliable historical OSM extract for these Iranian cities reaching back to 1385/1390 etc.,
so this script produces a single cross-sectional (present-day) transport profile per city
rather than a time series matching the other indicators. It is used in Final_Report to
discuss *current* transport implications of the *already-diverged* 1385-1405 density paths,
not to explain how transport access itself evolved. This restriction is stated explicitly
rather than silently extrapolated. See transit_service_area.py for the complementary,
geometry-based walking-accessibility analysis (% of built-up area within 400/800 m of a
transit stop).
"""
import math
import time

import pandas as pd

from common import AOI_CONFIG, RESULTS_DIR, ensure_results_dirs
from osm_utils import query_overpass, haversine_km, transit_stop_points

MAJOR_HIGHWAY_CLASSES = ["motorway", "trunk", "primary", "secondary", "tertiary"]


def way_length_km(geometry) -> float:
    return sum(
        haversine_km(geometry[i]["lon"], geometry[i]["lat"], geometry[i + 1]["lon"], geometry[i + 1]["lat"])
        for i in range(len(geometry) - 1)
    )


def road_network_stats(lon: float, lat: float, radius_km: float) -> dict:
    classes = "|".join(MAJOR_HIGHWAY_CLASSES)
    query = f"""
    [out:json][timeout:180];
    (
      way["highway"~"^({classes})$"](around:{radius_km * 1000},{lat},{lon});
    );
    out geom;
    """
    data = query_overpass(query)
    lengths = {c: 0.0 for c in MAJOR_HIGHWAY_CLASSES}
    for el in data.get("elements", []):
        if el.get("type") != "way" or "geometry" not in el:
            continue
        cls = el.get("tags", {}).get("highway")
        if cls in lengths:
            lengths[cls] += way_length_km(el["geometry"])
    return lengths


def main() -> None:
    ensure_results_dirs()
    rows = []
    for city, cfg in AOI_CONFIG["cities"].items():
        lon, lat, r_km = cfg["center_lon"], cfg["center_lat"], cfg["buffer_km"]
        print(f"Querying OSM Overpass API for {city} (buffer {r_km} km)...")
        lengths = road_network_stats(lon, lat, r_km)
        time.sleep(10)
        stops = transit_stop_points(lon, lat, r_km)
        area_km2 = math.pi * r_km ** 2
        total_km = sum(lengths.values())
        row = {
            "city": city, "buffer_km": r_km, "buffer_area_km2": round(area_km2, 1),
            "major_road_length_km_total": round(total_km, 1),
            "major_road_density_km_per_km2": round(total_km / area_km2, 4),
            "transit_stop_count": len(stops),
            "transit_stops_per_km2": round(len(stops) / area_km2, 4),
        }
        for c in MAJOR_HIGHWAY_CLASSES:
            row[f"length_km_{c}"] = round(lengths[c], 1)
        rows.append(row)
        time.sleep(15)  # be polite to the shared public Overpass instance

    table = pd.DataFrame(rows)
    out_path = RESULTS_DIR / "transport_metrics.csv"
    table.to_csv(out_path, index=False)
    print(f"\nWrote {out_path}\n")
    print(table.to_string(index=False))
    print(
        "\nNote: metrics are current-day (queried "
        f"{pd.Timestamp.utcnow().date()}) OpenStreetMap snapshots, not a historical "
        "time series - see module docstring."
    )


if __name__ == "__main__":
    main()
