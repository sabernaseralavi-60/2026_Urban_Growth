"""Fill the 1400 and 1405 population gaps left by Iran's postponed census cycle.

Method (disclosed in Final_Report, Methods > Population Estimation):
  1. Take the three REAL official SCI census points per city: 1385, 1390, 1395.
  2. Fit a log-linear (geometric / compound-growth) trend: ln(population) = a + b * year,
     via ordinary least squares across all three real points (not just the last interval),
     which is the standard demographic extrapolation method and is more robust to any
     single-census idiosyncrasy than a 2-point extrapolation.
  3. Evaluate that fitted trend at 2021 (1400) and 2026 (1405) to obtain model estimates.
  4. Every estimated value is tagged data_type="modeled_extrapolation" so it is never
     silently confused with a measured census figure downstream.

This is intentionally a simple, fully transparent method - not a claim of high precision.
Real 1405 figures should replace these once the registry-based census (fieldwork starts
1 Aban 1405) is published; see Data/Population/SOURCES.md.
"""
import numpy as np
import pandas as pd

from common import CITIES, PERSIAN_TO_GREGORIAN, DATA_DIR, load_population_census_raw


def fit_log_linear_trend(years: np.ndarray, pops: np.ndarray) -> tuple[float, float]:
    """Returns (a, b) for ln(pop) = a + b*year, fit by OLS."""
    b, a = np.polyfit(years, np.log(pops), 1)
    return a, b


def get_population_series() -> pd.DataFrame:
    """Returns one row per city x target year with columns:
    persian_year, gregorian_year, population, data_type ('official_census' or
    'modeled_extrapolation'), cagr_pct_used (growth rate applied, for modeled rows)."""
    raw = load_population_census_raw()
    rows = []
    for city in CITIES:
        city_raw = raw[(raw["city"] == city) & raw["population"].notna()].copy()
        years = city_raw["gregorian_year"].to_numpy(dtype=float)
        pops = city_raw["population"].to_numpy(dtype=float)
        a, b = fit_log_linear_trend(years, pops)
        cagr_pct = (np.exp(b) - 1) * 100

        for _, r in city_raw.iterrows():
            rows.append({
                "city": city, "persian_year": int(r["persian_year"]),
                "gregorian_year": int(r["gregorian_year"]),
                "population": float(r["population"]),
                "data_type": "official_census", "cagr_pct_used": np.nan,
            })

        for persian_year in (1400, 1405):
            gy = PERSIAN_TO_GREGORIAN[persian_year]
            est = float(np.exp(a + b * gy))
            rows.append({
                "city": city, "persian_year": persian_year, "gregorian_year": gy,
                "population": round(est), "data_type": "modeled_extrapolation",
                "cagr_pct_used": round(cagr_pct, 3),
            })
    out = pd.DataFrame(rows).sort_values(["city", "persian_year"]).reset_index(drop=True)
    return out


if __name__ == "__main__":
    series = get_population_series()
    out_path = DATA_DIR / "Population" / "population_estimated.csv"
    series.to_csv(out_path, index=False)
    print(f"Wrote {out_path}\n")
    print(series.to_string(index=False))
    print("\nCompound annual growth rate fitted from the 1385-1395 official census trend:")
    for city in CITIES:
        cagr = series.loc[(series.city == city) & (series.data_type == "modeled_extrapolation"), "cagr_pct_used"].iloc[0]
        print(f"  {city}: {cagr:.3f}%/year")
