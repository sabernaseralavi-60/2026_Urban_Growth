"""Assemble Results/tables.xlsx: the single main workbook requested in the project brief,
plus supporting sheets that make every number traceable back to its source script."""
import pandas as pd

from common import RESULTS_DIR, CITIES, TARGET_YEARS_PERSIAN, ensure_results_dirs
from population_projection import get_population_series
from density_calculation import build_density_table
from sprawl_index import compute_lcr_pgr


def build_main_table(density_table: pd.DataFrame) -> pd.DataFrame:
    """The exact 'main final table' requested in the brief: one row per year, columns
    for both cities' population / built-up / density side by side."""
    wide = density_table.pivot(index="persian_year", columns="city")
    main = pd.DataFrame(index=TARGET_YEARS_PERSIAN)
    main.index.name = "persian_year"
    for city in CITIES:
        main[f"population_{city}"] = wide[("population", city)]
        main[f"builtup_ha_{city}"] = wide[("builtup_area_ha_ghsl", city)]
        main[f"density_persons_per_ha_{city}"] = wide[("density_persons_per_ha_ghsl", city)]
    return main.reset_index()


def main() -> None:
    ensure_results_dirs()
    population = get_population_series()
    density_table = build_density_table()
    sprawl = compute_lcr_pgr(density_table)
    main_table = build_main_table(density_table)

    out_path = RESULTS_DIR / "tables.xlsx"
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        main_table.to_excel(writer, sheet_name="Main_Results", index=False)
        population.to_excel(writer, sheet_name="Population_Series", index=False)
        density_table.to_excel(writer, sheet_name="Density_Detail", index=False)
        sprawl.to_excel(writer, sheet_name="Sprawl_LCR_PGR", index=False)

        for sheet in writer.sheets.values():
            for col_cells in sheet.columns:
                width = max(len(str(c.value)) for c in col_cells if c.value is not None) + 2
                sheet.column_dimensions[col_cells[0].column_letter].width = min(max(width, 10), 40)

    print(f"Wrote {out_path} with sheets: Main_Results, Population_Series, Density_Detail, Sprawl_LCR_PGR")


if __name__ == "__main__":
    main()
