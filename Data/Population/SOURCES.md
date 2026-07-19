# Population Data Provenance and Known Limitations

## 1. Official census years actually exist only for 1385, 1390, 1395

Iran's National Population and Housing Census (سرشماری عمومی نفوس و مسکن) was run on a
5-year cycle (…1375, 1385, 1390, 1395…). In 1399 (2020) the Council of Ministers approved
extending the interval to 10 years. **No census was conducted in 1400 (2021).** The next
census (1405/2026) is a *registry-based* census (سرشماری ثبتی‌مبنا); field operations begin
**1 Aban 1405 (~23 Oct 2026)** per presidential decree, which is *after* this project's
reference date (19 Jul 2026 / 28 Tir 1405). Consequently:

- 1385, 1390, 1395 population = real, cited, official Statistical Centre of Iran (SCI) figures.
- 1400 and 1405 population = **no primary data exists** for either city. Any number for
  these two years is necessarily a model output, not a measurement. See
  `Analysis/population_projection.py` for the transparent, reproducible estimation method
  used (log-linear / compound-growth extrapolation of the 1385-1395 official trend).

Sources confirming the postponement:
- [سرشماری عمومی نفوس و مسکن ۱۴۰۵ آغاز شد](https://www.eghtesadonline.com/fa/news/2111196/) (Eghtesad Online)
- [آغاز مراحل عملیاتی سرشماری عمومی نفوس و مسکن سال ۱۴۰۵](https://www.isna.ir/news/1404082113450/) (ISNA)

## 2. Raw census figures and cross-source discrepancy

Primary series (used throughout this project) taken from CityPopulation.de, a demographic
aggregator that republishes SCI census results with explicit census dates:
- [Kerman city page](https://www.citypopulation.de/en/iran/kerman/kerm%C4%81n/080805__kerm%C4%81n/)
- [Shiraz city page](https://citypopulation.de/en/iran/fars/sh%C4%ABr%C4%81z/070705__sh%C4%ABr%C4%81z/)

Cross-checked against the English Wikipedia infoboxes for [Kerman](https://en.wikipedia.org/wiki/Kerman)
and [Shiraz](https://en.wikipedia.org/wiki/Shiraz), which cite the same SCI census reports.
The 1390 and 1395 figures agree exactly across both sources. The 1385 figures disagree by
~3.7% (Kerman) and ~1.8% (Shiraz) — almost certainly because Iranian city administrative
boundaries (شهر) were revised between the preliminary and final 1385 gazetteers, and
different secondary compilers picked up different vintages. This discrepancy is **reported,
not hidden** (see `population_census_raw.csv` notes column) — this is exactly the kind of
boundary-instability problem the buffer-based study-area design (see `Data/aoi_config.json`)
is meant to sidestep for the *physical* extent, but it still affects population **counts**,
which are tied to administrative units and cannot be redefined by us.

## 3. Why WorldPop / GHS-POP are NOT used as the primary population series

The original brief ranks WorldPop and GHS-POP as fallback population sources. We downloaded
the JRC **GHS-UCDB R2024A** Multi-Temporal Urban Centre table (`Data/Builtup/ghsl_ucdb_extract.csv`,
see that folder's README for full provenance) which includes a modeled population time series
(`MT_POP_TOT_*`) for both cities. Comparing it against the real SCI census:

| Year | Kerman census | Kerman GHS-POP (nearest epoch) | Shiraz census | Shiraz GHS-POP (nearest epoch) |
|---|---|---|---|---|
| 2005/1385 | 515,114 | 361,198 (2005) | 1,227,331 | 1,013,346 (2005) |
| 2010/1390 | 534,441 | 395,620 (2010) | 1,460,665 | 983,692 (2010) |
| 2015/1395 | 537,718 | 441,365 (2015) | 1,565,572 | 949,126 (2015) |

GHS-POP under-counts Kerman by ~25-33% throughout, and for Shiraz it shows an **absolute
population decline** across 2005-2025 while the official census shows sustained growth of
+27% over 2006-2016 alone. This is a real, verifiable divergence, not a rounding issue, and
it is a textbook illustration of the circularity risk flagged in the methodology critique:
gridded population products are themselves modeled from proxies (nighttime lights, building
footprints, and older census priors) and can drift substantially from ground truth in
rapidly growing secondary cities that are under-represented in their calibration data.

**Decision:** official SCI census (interpolated/extrapolated where no census exists) is used
as the sole population series for the main results table and all density/sprawl
calculations. GHS-POP is retained in `Data/Builtup/ghsl_ucdb_extract.csv` purely as a
documented negative-validation exhibit (see Final_Report, Limitations section) — not as an
input to any headline number. WorldPop was not additionally queried once this divergence was
established, since it shares the same fundamental modeling-circularity risk as GHS-POP.
