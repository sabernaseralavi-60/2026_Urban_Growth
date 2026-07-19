"""Urban sprawl indices: Land Consumption Rate (LCR), Population Growth Rate (PGR), LCR/PGR.

Uses the internationally standard CONTINUOUS COMPOUND formulation (Angel, S., Parent, J.,
Civco, D.L., Blei, A.M. (2011) "Making Room for a Planet of Cities", Lincoln Institute of
Land Policy; adopted by UN-Habitat as the official Sustainable Development Goal 11.3.1
"Land Consumption Rate to Population Growth Rate" indicator methodology), NOT a simple
percentage-difference formula:

    LCR = ln(BuiltUp_t2 / BuiltUp_t1) / (t2 - t1)
    PGR = ln(Population_t2 / Population_t1) / (t2 - t1)
    ratio = LCR / PGR

Interpretation (per UN-Habitat SDG 11.3.1 guidance):
    ratio > 1   -> land consumption outpaces population growth (sprawl / falling density)
    ratio ~= 1  -> balanced growth (density roughly constant)
    ratio < 1   -> population growth outpaces land consumption (densification)
    PGR <= 0 with LCR > 0 -> ratio undefined/not meaningful (flagged, not silently computed)
"""
import numpy as np
import pandas as pd

from common import CITIES, RESULTS_DIR, ensure_results_dirs, CORE_YEARS_REAL_CENSUS
from density_calculation import build_density_table

CONSECUTIVE_PERIODS = [(1385, 1390), (1390, 1395), (1395, 1400), (1400, 1405)]
CORE_FULL_PERIOD = (CORE_YEARS_REAL_CENSUS[0], CORE_YEARS_REAL_CENSUS[-1])  # (1385, 1395) - all-real-census
FULL_PERIOD = (1385, 1405)  # includes modeled outlook years - reported separately, never blended with core claims


def compute_lcr_pgr(density_table: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for city in CITIES:
        city_tbl = density_table[density_table.city == city].set_index("persian_year")
        for y1, y2 in CONSECUTIVE_PERIODS + [CORE_FULL_PERIOD, FULL_PERIOD]:
            r1, r2 = city_tbl.loc[y1], city_tbl.loc[y2]
            dt = r2["gregorian_year"] - r1["gregorian_year"]

            lcr = np.log(r2["builtup_area_ha_ghsl"] / r1["builtup_area_ha_ghsl"]) / dt
            pgr = np.log(r2["population"] / r1["population"]) / dt
            ratio = lcr / pgr if pgr != 0 else np.nan

            uses_modeled_pop = (r2["population_data_type"] == "modeled_extrapolation"
                                 or r1["population_data_type"] == "modeled_extrapolation")
            period_type = "outlook_modeled" if uses_modeled_pop else "core_real_census"
            note = "involves a modeled (non-census) population endpoint" if uses_modeled_pop else ""

            rows.append({
                "city": city,
                "period": f"{y1}-{y2}",
                "period_type": period_type,
                "years_elapsed": dt,
                "LCR_pct_per_year": round(lcr * 100, 3),
                "PGR_pct_per_year": round(pgr * 100, 3),
                "LCR_over_PGR": round(ratio, 3) if not np.isnan(ratio) else None,
                "interpretation": interpret(ratio),
                "note": note,
            })
    return pd.DataFrame(rows)


def interpret(ratio: float) -> str:
    """Short labels by design - the full definition (ratio > 1.15 = sprawl, < 0.85 =
    densification, in between = balanced) belongs in the table caption once, not repeated
    in every row, so the interpretation column stays narrow enough to fit a printed page."""
    if ratio is None or np.isnan(ratio):
        return "undefined"
    if ratio > 1.15:
        return "sprawl"
    if ratio < 0.85:
        return "densification"
    return "balanced"


if __name__ == "__main__":
    ensure_results_dirs()
    density_table = build_density_table()
    sprawl = compute_lcr_pgr(density_table)
    out_path = RESULTS_DIR / "sprawl_index_table.csv"
    sprawl.to_csv(out_path, index=False)
    print(f"Wrote {out_path}\n")
    print(sprawl.to_string(index=False))
