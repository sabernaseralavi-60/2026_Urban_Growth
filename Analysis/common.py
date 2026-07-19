"""Shared paths, constants and small IO helpers used by every script in Analysis/.

Keeping this in one place means every script (population projection, density,
sprawl index, table/figure generation, transport) agrees on file locations,
city names and the target-year list, matching Data/aoi_config.json.
"""
from pathlib import Path
import json
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "Data"
RESULTS_DIR = PROJECT_ROOT / "Results"
FIGURES_DIR = RESULTS_DIR / "figures"

with open(DATA_DIR / "aoi_config.json", encoding="utf-8") as f:
    AOI_CONFIG = json.load(f)

CITIES = list(AOI_CONFIG["cities"].keys())  # Kerman, Yazd, Shiraz, Hamedan (2x2 design)
GROUP_A_FLAT = ["Kerman", "Yazd"]
GROUP_B_MOUNTAIN = ["Shiraz", "Hamedan"]
TARGET_YEARS_PERSIAN = [1385, 1390, 1395, 1400, 1405]
CORE_YEARS_REAL_CENSUS = AOI_CONFIG["core_years_real_census"]
OUTLOOK_YEARS_MODELED = AOI_CONFIG["outlook_years_modeled"]

PERSIAN_TO_GREGORIAN = {int(y): v["gregorian"] for y, v in AOI_CONFIG["target_years"].items()}
PERSIAN_TO_EPOCH = {int(y): v["nearest_ghsl_epoch"] for y, v in AOI_CONFIG["target_years"].items()}


def load_population_census_raw() -> pd.DataFrame:
    """Real SCI census rows only (1385/1390/1395); 1400/1405 are NaN here on purpose
    (see Data/Population/SOURCES.md) - use population_projection.get_population_series()
    for the full, gap-filled series."""
    return pd.read_csv(DATA_DIR / "Population" / "population_census_raw.csv")


def load_ghsl_builtup() -> pd.DataFrame:
    """Real GHS-UCDB R2024A extract (see Data/Builtup/README.md)."""
    return pd.read_csv(DATA_DIR / "Builtup" / "ghsl_ucdb_extract.csv")


def load_gee_builtup_if_available() -> pd.DataFrame | None:
    """Optional higher-resolution Landsat/Sentinel series, only exists once the
    user has run Google_Earth_Engine/extraction_scripts.js and downloaded the
    export (see that folder's README, step 5)."""
    path = DATA_DIR / "Builtup" / "gee_extraction_results.csv"
    if path.exists():
        return pd.read_csv(path)
    return None


def ensure_results_dirs() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
