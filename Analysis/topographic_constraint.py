"""Quantitative topographic-expansion-constraint index for each city, replacing a purely
qualitative "flat desert vs. mountain-ringed" label with real SRTM-derived terrain statistics.

Method: sample a regular grid of points (~15x15) covering each city's study buffer (see
Data/aoi_config.json), query elevation for every point from the free Open Topo Data API
(SRTM 90m dataset - https://www.opentopodata.org, no key required), then compute:

  - elev_center            elevation at the city centre (m)
  - elev_range             max - min elevation across the buffer (m)
  - elev_std               standard deviation of elevation across the buffer (m), a
                            standard terrain-ruggedness proxy
  - pct_area_gt300m        fraction of sampled points more than 300 m above the city
                            centre - i.e. the share of the surrounding study area that is
                            a real, mapped topographic barrier to horizontal expansion in
                            that direction

Cities are classified "mountain-constrained" if pct_area_gt300m exceeds a threshold
(default 15%), else "flat/unconstrained" - this drives the 2x2 comparison design
(Kerman-Yazd vs. Shiraz-Hamedan) with a citable, reproducible criterion instead of an
assertion. Note Kerman itself has the Sahib-al-Zaman range on its southern edge, so this
index is expected to show it as intermediate rather than zero - reported transparently
either way, not forced to fit the hypothesis.
"""
import math
import time

import numpy as np
import pandas as pd
import requests

from common import AOI_CONFIG, RESULTS_DIR, ensure_results_dirs

API_URL = "https://api.opentopodata.org/v1/srtm90m"
GRID_HALF_SIZE = 7  # -> (2*7+1)^2 = 225 points per city
MOUNTAIN_THRESHOLD_PCT = 15.0
BARRIER_HEIGHT_M = 300.0


def km_to_deg_lat(km: float) -> float:
    return km / 111.32


def km_to_deg_lon(km: float, lat_deg: float) -> float:
    return km / (111.32 * math.cos(math.radians(lat_deg)))


def build_grid(lon: float, lat: float, radius_km: float):
    dlat = km_to_deg_lat(radius_km)
    dlon = km_to_deg_lon(radius_km, lat)
    lats = np.linspace(lat - dlat, lat + dlat, 2 * GRID_HALF_SIZE + 1)
    lons = np.linspace(lon - dlon, lon + dlon, 2 * GRID_HALF_SIZE + 1)
    points = [(la, lo) for la in lats for lo in lons]
    return points


def query_elevations(points, batch_size=100):
    elevations = []
    for i in range(0, len(points), batch_size):
        batch = points[i:i + batch_size]
        locs = "|".join(f"{la:.5f},{lo:.5f}" for la, lo in batch)
        r = requests.get(API_URL, params={"locations": locs}, timeout=30)
        r.raise_for_status()
        data = r.json()
        elevations.extend(res["elevation"] for res in data["results"])
        time.sleep(1.1)  # respect the free public instance's ~1 req/s rate limit
    return np.array(elevations, dtype=float)


def main():
    ensure_results_dirs()
    rows = []
    for city, cfg in AOI_CONFIG["cities"].items():
        lon, lat, r_km = cfg["center_lon"], cfg["center_lat"], cfg["buffer_km"]
        print(f"Sampling terrain grid for {city} ({(2 * GRID_HALF_SIZE + 1) ** 2} points)...")
        points = build_grid(lon, lat, r_km)
        elevs = query_elevations(points)

        center_elev = query_elevations([(lat, lon)])[0]
        elev_range = float(np.nanmax(elevs) - np.nanmin(elevs))
        elev_std = float(np.nanstd(elevs))
        pct_barrier = float(np.mean(elevs > (center_elev + BARRIER_HEIGHT_M)) * 100)
        classification = "mountain-constrained" if pct_barrier > MOUNTAIN_THRESHOLD_PCT else "flat/unconstrained"

        rows.append({
            "city": city, "elev_center_m": round(center_elev, 1),
            "elev_min_m": round(float(np.nanmin(elevs)), 1),
            "elev_max_m": round(float(np.nanmax(elevs)), 1),
            "elev_range_m": round(elev_range, 1),
            "elev_std_m": round(elev_std, 1),
            "pct_area_gt300m_above_center": round(pct_barrier, 1),
            "topographic_classification": classification,
        })
        print(f"  {city}: center={center_elev:.0f} m, range={elev_range:.0f} m, "
              f"{pct_barrier:.1f}% of sampled area >300m above centre -> {classification}")

    table = pd.DataFrame(rows)
    out_path = RESULTS_DIR / "topographic_constraint.csv"
    table.to_csv(out_path, index=False)
    print(f"\nWrote {out_path}\n")
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
