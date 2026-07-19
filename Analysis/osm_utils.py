"""Shared OpenStreetMap / Overpass API helpers used by transport_accessibility.py and
transit_service_area.py, so the retry/backoff logic and request headers live in one place."""
import math
import time

import requests

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
HEADERS = {
    "User-Agent": "UrbanGrowthResearch-KermanShirazYazdHamedan/1.0 (academic research script; "
                  "contact: saber.naseralavi@gmail.com)"
}


def haversine_km(lon1, lat1, lon2, lat2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def query_overpass(query: str, retries: int = 5) -> dict:
    """Retries with exponential backoff; the public overpass-api.de instance is shared and
    returns 429 (rate limit) or 504 (transient overload) under load - both are recoverable
    with a longer wait, unlike a genuine 4xx client error."""
    last_err = None
    for attempt in range(retries):
        try:
            r = requests.post(OVERPASS_URL, data={"data": query}, headers=HEADERS, timeout=180)
            if r.status_code in (429, 504):
                wait = 30 * (attempt + 1)
                print(f"  ...got HTTP {r.status_code}, backing off {wait}s (attempt {attempt + 1}/{retries})")
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r.json()
        except requests.exceptions.RequestException as e:
            last_err = e
            time.sleep(15)
    raise RuntimeError(f"Overpass query failed after {retries} attempts: {last_err}")


def transit_stop_points(lon: float, lat: float, radius_km: float) -> list[tuple[float, float]]:
    """Returns [(lon, lat), ...] for every bus stop / transit stop position / bus station /
    railway station within radius_km of (lon, lat). Deduplicated by node id."""
    query = f"""
    [out:json][timeout:120];
    (
      node["highway"="bus_stop"](around:{radius_km * 1000},{lat},{lon});
      node["public_transport"="stop_position"](around:{radius_km * 1000},{lat},{lon});
      node["amenity"="bus_station"](around:{radius_km * 1000},{lat},{lon});
      node["railway"="station"](around:{radius_km * 1000},{lat},{lon});
    );
    out body;
    """
    data = query_overpass(query)
    seen = set()
    points = []
    for el in data.get("elements", []):
        if el.get("type") == "node" and el["id"] not in seen:
            seen.add(el["id"])
            points.append((el["lon"], el["lat"]))
    return points
