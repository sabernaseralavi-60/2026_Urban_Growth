"""Compute urban density = population / built-up area (persons/hectare).

Denominator choice (locked in with the user before this pipeline was built): the actual
classified/GHSL built-up polygon area, NOT the full fixed-radius buffer area. The buffer
(Data/aoi_config.json) only bounds the satellite search extent; using its full area would
dilute density with uninhabitable mountainous land around both cities (see methodology
critique in Final_Report, Methods section).

Built-up source priority:
  1. Google_Earth_Engine export, if the user has run it and placed the CSV at
     Data/Builtup/gee_extraction_results.csv (higher resolution: 10-30 m).
  2. GHS-UCDB R2024A (Data/Builtup/ghsl_ucdb_extract.csv) - always available, real
     downloaded data, used as the primary/default series (see Data/Builtup/README.md).
Both are reported side by side whenever the GEE file exists, so the reader can see the
cross-validation rather than a single unchecked number.
"""
import pandas as pd

from common import (
    CITIES, TARGET_YEARS_PERSIAN, PERSIAN_TO_EPOCH, RESULTS_DIR,
    load_ghsl_builtup, load_gee_builtup_if_available, ensure_results_dirs,
)
from population_projection import get_population_series

KM2_TO_HA = 100.0


def builtup_ha_from_ghsl(ghsl: pd.DataFrame, city: str, persian_year: int) -> float:
    epoch = PERSIAN_TO_EPOCH[persian_year]
    row = ghsl.loc[ghsl["GC_UCN_MAI_2025"] == city].iloc[0]
    uca_km2 = float(row[f"MT_UCA_KM2_{epoch}"])
    return uca_km2 * KM2_TO_HA


def build_density_table() -> pd.DataFrame:
    ensure_results_dirs()
    population = get_population_series()
    ghsl = load_ghsl_builtup()
    gee = load_gee_builtup_if_available()

    rows = []
    for city in CITIES:
        for py in TARGET_YEARS_PERSIAN:
            pop_row = population.loc[(population.city == city) & (population.persian_year == py)].iloc[0]
            builtup_ha_ghsl = builtup_ha_from_ghsl(ghsl, city, py)
            density_ghsl = pop_row["population"] / builtup_ha_ghsl

            rec = {
                "city": city,
                "persian_year": py,
                "gregorian_year": int(pop_row["gregorian_year"]),
                "population": pop_row["population"],
                "population_data_type": pop_row["data_type"],
                "ghsl_epoch_used": PERSIAN_TO_EPOCH[py],
                "builtup_area_ha_ghsl": round(builtup_ha_ghsl, 1),
                "builtup_area_km2_ghsl": round(builtup_ha_ghsl / KM2_TO_HA, 2),
                "density_persons_per_ha_ghsl": round(density_ghsl, 2),
            }

            if gee is not None:
                gee_row = gee.loc[(gee.city == city) & (gee.persian_year == py)]
                if not gee_row.empty:
                    builtup_ha_gee = float(gee_row.iloc[0]["builtup_area_m2"]) / 10_000.0
                    rec["builtup_area_ha_gee"] = round(builtup_ha_gee, 1)
                    rec["density_persons_per_ha_gee"] = round(pop_row["population"] / builtup_ha_gee, 2)

            rows.append(rec)

    table = pd.DataFrame(rows).sort_values(["city", "persian_year"]).reset_index(drop=True)
    return table


if __name__ == "__main__":
    table = build_density_table()
    out_path = RESULTS_DIR / "density_table.csv"
    table.to_csv(out_path, index=False)
    print(f"Wrote {out_path}\n")
    print(table.to_string(index=False))
