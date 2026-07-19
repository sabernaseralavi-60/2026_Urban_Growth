"""Generate all comparison figures for the 4-city (2x2) design: population growth,
built-up growth, density change, LCR/PGR comparison, topographic constraint index, and
transit service-area coverage. Saved as PNG (300 dpi) to Results/figures/.

Color convention used throughout: warm colors (red/amber) = the flat/unconstrained pair
(Kerman, Yazd); cool colors (blue/purple) = the mountain-constrained pair (Shiraz, Hamedan)
- see Data/aoi_config.json "design" note and Results/topographic_constraint.csv for the
quantitative basis of this grouping.
"""
import matplotlib.pyplot as plt
import pandas as pd

from common import RESULTS_DIR, FIGURES_DIR, CITIES, GROUP_A_FLAT, GROUP_B_MOUNTAIN, ensure_results_dirs
from density_calculation import build_density_table
from sprawl_index import compute_lcr_pgr

COLORS = {"Kerman": "#c0522f", "Yazd": "#e8a33d", "Shiraz": "#2f6fa8", "Hamedan": "#7b52ab"}
MARKERS = {"Kerman": "o", "Yazd": "s", "Shiraz": "D", "Hamedan": "^"}
plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 300, "font.size": 11})


def _style_year_axis(ax, years):
    years = sorted(set(years))
    ax.set_xticks(years)
    ax.set_xlabel("Persian year (Gregorian in parentheses)")
    ax.set_xticklabels([f"{y}\n({y + 621})" for y in years])


def fig_population(table):
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for city in CITIES:
        sub = table[table.city == city]
        real = sub[sub.population_data_type == "official_census"]
        est = sub[sub.population_data_type == "modeled_extrapolation"]
        ax.plot(sub.persian_year, sub.population, color=COLORS[city], label=city, linewidth=2, zorder=2)
        ax.scatter(real.persian_year, real.population, color=COLORS[city], marker=MARKERS[city], s=55, zorder=3)
        ax.scatter(est.persian_year, est.population, color=COLORS[city], marker=MARKERS[city], s=55, facecolors="none", zorder=3)
    ax.set_ylabel("Population (persons)")
    ax.set_yscale("log")
    ax.set_title("Figure 1. Population growth, four Iranian provincial capitals (1385-1405)")
    _style_year_axis(ax, table.persian_year)
    ax.legend(fontsize=8, title="filled=census, open=modeled")
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig1_population_growth.png")
    plt.close(fig)


def fig_builtup(table):
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for city in CITIES:
        sub = table[table.city == city]
        ax.plot(sub.persian_year, sub.builtup_area_km2_ghsl, color=COLORS[city], marker=MARKERS[city], label=city, linewidth=2)
    ax.set_ylabel("Built-up area, GHS-UCDB Urban Centre Area (km$^2$)")
    ax.set_title("Figure 2. Built-up area growth, four Iranian provincial capitals (1385-1405)")
    _style_year_axis(ax, table.persian_year)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig2_builtup_growth.png")
    plt.close(fig)


def fig_density(table):
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for city in CITIES:
        sub = table[table.city == city]
        ax.plot(sub.persian_year, sub.density_persons_per_ha_ghsl, color=COLORS[city], marker=MARKERS[city], label=city, linewidth=2)
    ax.set_ylabel("Density (persons / hectare of built-up area)")
    ax.set_title("Figure 3. Urban density change, four Iranian provincial capitals (1385-1405)")
    _style_year_axis(ax, table.persian_year)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig3_density_change.png")
    plt.close(fig)


def fig_lcr_pgr(sprawl):
    periods = sprawl[sprawl.city == "Kerman"].period.tolist()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    width = 0.2
    x = range(len(periods))
    for i, city in enumerate(CITIES):
        sub = sprawl[sprawl.city == city].set_index("period").loc[periods]
        offset = (i - 1.5) * width
        ax.bar([xi + offset for xi in x], sub.LCR_over_PGR, width=width, label=city, color=COLORS[city])
    ax.axhline(1.0, color="black", linestyle="--", linewidth=1, label="LCR/PGR = 1 (balanced)")
    ax.axvspan(-0.5, 1.5, color="grey", alpha=0.08, zorder=0)  # shade the two all-real-census intervals
    ax.set_xticks(list(x))
    ax.set_xticklabels(periods, rotation=15)
    ax.set_ylabel("LCR / PGR ratio")
    ax.set_title("Figure 4. Land Consumption Rate / Population Growth Rate ratio by period\n(shaded = all-real-census intervals; unshaded = involves modeled outlook years)")
    ax.legend(fontsize=8, ncol=3)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig4_lcr_pgr_comparison.png")
    plt.close(fig)


def fig_topographic(topo: pd.DataFrame):
    topo = topo.sort_values("pct_area_gt300m_above_center")
    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar(topo.city, topo.pct_area_gt300m_above_center, color=[COLORS[c] for c in topo.city])
    ax.axhline(15, color="black", linestyle="--", linewidth=1, label="Classification threshold (15%)")
    for bar, city in zip(bars, topo.city):
        group = "flat/unconstrained" if city in GROUP_A_FLAT else "mountain-constrained"
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1, group, ha="center", fontsize=8, rotation=0)
    ax.set_ylabel("% of buffer area > 300m above city-centre elevation\n(SRTM 90m, real sample, n=225 points/city)")
    ax.set_title("Figure 5. Quantitative topographic-expansion-constraint index")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig5_topographic_constraint.png")
    plt.close(fig)


def fig_transit_service_area(service_area: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7.5, 5))
    x = range(len(service_area))
    width = 0.35
    ax.bar([xi - width / 2 for xi in x], service_area.pct_builtup_within_400m, width=width, label="within 400m", color="#4c8c4a")
    ax.bar([xi + width / 2 for xi in x], service_area.pct_builtup_within_800m, width=width, label="within 800m", color="#a3cf9b")
    ax.set_xticks(list(x))
    ax.set_xticklabels(service_area.city)
    ax.set_ylabel("% of built-up area within walking distance of a transit stop")
    ax.set_title("Figure 6. Public-transport walking-accessibility (Service Area Analysis)")
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig6_transit_service_area.png")
    plt.close(fig)


if __name__ == "__main__":
    ensure_results_dirs()
    density_table = build_density_table()
    sprawl = compute_lcr_pgr(density_table)
    fig_population(density_table)
    fig_builtup(density_table)
    fig_density(density_table)
    fig_lcr_pgr(sprawl)

    topo_path = RESULTS_DIR / "topographic_constraint.csv"
    if topo_path.exists():
        fig_topographic(pd.read_csv(topo_path))

    tsa_path = RESULTS_DIR / "transit_service_area.csv"
    if tsa_path.exists():
        fig_transit_service_area(pd.read_csv(tsa_path))

    print(f"Wrote figures to {FIGURES_DIR}")
