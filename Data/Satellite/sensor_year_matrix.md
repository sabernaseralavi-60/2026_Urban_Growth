# Sensor Availability by Target Year

This matrix corrects the original brief's assumption that a single script/collection can
serve all five target years. It is implemented in code as `SENSOR_BY_YEAR` in
`Google_Earth_Engine/extraction_scripts.js`.

| Target year | Gregorian | Landsat 5 TM | Landsat 7 ETM+ | Landsat 8 OLI | Landsat 9 OLI-2 | Sentinel-2 MSI | GHSL (epoch used) | Primary choice |
|---|---|---|---|---|---|---|---|---|
| 1385 | 2006 | active (full mission: 1984-2011) | active but SLC-off since 31-May-2003 (striped, needs gap-fill) | not yet launched | not yet launched | not yet launched (2015+) | 2005 | **Landsat 5** |
| 1390 | 2011 | active until Nov-2011 (mission end) | SLC-off | not yet launched | not yet launched | not yet launched | 2010 | **Landsat 5** (image dates before Nov 2011) or Landsat 7 gap-filled as fallback |
| 1395 | 2016 | decommissioned | SLC-off | active (since Apr-2013) | not yet launched | active (since Jun-2015) | 2015 | **Landsat 8** (cross-check with Sentinel-2) |
| 1400 | 2021 | decommissioned | SLC-off | active | active (since Sep-2021, partial year) | active | 2020 | **Landsat 8 / Sentinel-2** |
| 1405 | 2026 | decommissioned | SLC-off | active | active | active | 2025 (2030 is a forecast, never used) | **Sentinel-2** (10 m), current year only partially imaged as of the 19-Jul-2026 project date |

## Practical rules encoded in the extraction script

1. Never request Sentinel-2 for 1385 or 1390 — the collection does not exist before mid-2015.
2. For Landsat 7 (any year 2003 onward) apply the standard SLC-off gap-fill (focal-mean
   interpolation on the mask, or simply exclude L7 in favour of L5/L8 whenever an
   overlapping alternative exists, which is the default here).
3. Composite each target year from a +-6 month window of least-cloud imagery centred on the
   Iranian-calendar target date, not a single scene, to reduce phenological/cloud noise.
4. For 1405 (current year), the compositing window is deliberately widened and explicitly
   labelled "partial-year composite" in all exports, since the year is not yet complete.
