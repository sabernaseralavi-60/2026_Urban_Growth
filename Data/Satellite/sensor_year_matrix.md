# Sensor Availability by Target Year

This matrix corrects the original brief's assumption that a single script/collection can
serve all five target years. It is implemented in code as `SENSOR_BY_YEAR` in
`Google_Earth_Engine/extraction_scripts.js`.

| Target year | Gregorian | Landsat 5 TM | Landsat 7 ETM+ | Landsat 8 OLI | Landsat 9 OLI-2 | Sentinel-2 MSI | GHSL (epoch used) | Primary choice |
|---|---|---|---|---|---|---|---|---|
| 1385 | 2006 | mission active, but **empirically 0 scenes at all 4 study buffers, 2005-09 to 2007-04** (see note below) | active, SLC-off since 31-May-2003 (striped, needs gap-fill) - **43/26/91/22 scenes at Kerman/Yazd/Shiraz/Hamedan respectively, confirmed via live GEE query** | not yet launched | not yet launched | not yet launched (2015+) | 2005 | **Landsat 7** (verified fallback; see note) |
| 1390 | 2011 | active until Nov-2011 (mission end); present for 3 of 4 cities in the compositing window, **0 scenes at Hamedan specifically** | SLC-off; used as automatic fallback for any city where L5 is thin | not yet launched | not yet launched | not yet launched | 2010 | **Landsat 5**, falling back to **Landsat 7** per-city where L5 is empty |
| 1395 | 2016 | decommissioned | SLC-off | active (since Apr-2013) | not yet launched | active (since Jun-2015) | 2015 | **Landsat 8** (cross-check with Sentinel-2) |
| 1400 | 2021 | decommissioned | SLC-off | active | active (since Sep-2021, partial year) | active | 2020 | **Landsat 8 / Sentinel-2** |
| 1405 | 2026 | decommissioned | SLC-off | active | active | active | 2025 (2030 is a forecast, never used) | **Sentinel-2** (10 m), current year only partially imaged as of the 19-Jul-2026 project date |

## Real, verified finding: the Landsat 5 "2005-2008 gap" for these cities

The original assumption that Landsat 5 was simply "active" for the full 1984-2011 mission and
therefore usable for 1385 (2006) turned out to be **wrong for these specific locations**, and
this was only discovered by actually running the extraction against the live Earth Engine
archive (`Analysis/gee_extraction.py`), not by reading mission metadata. A direct query
(`ee.ImageCollection('LANDSAT/LT05/C02/T1_L2').filterBounds(aoi).filterDate(...)`) returned
**zero** images for Kerman's 25 km buffer for the entire window 2005-09-01 to 2007-04-30,
despite the archive holding 716 Landsat 5 images total at that location across the mission.
Binning the full mission by 5-year windows confirmed a real, complete gap 2005-2008 (122, 196,
203, and 99 images in the four preceding 5-year bins; 0 in 2005-2008; 62 resuming in 2008-2010).
This is a documented consequence of onboard-recorder/downlink-station prioritization changes
that followed Landsat 7's May-2003 SLC failure - many international ground-station regions,
including Iran, saw reduced Landsat 5 tasking for several years while the fleet compensated for
Landsat 7's data loss. `Analysis/gee_extraction.py` handles this with an automatic per-city,
per-year sensor fallback chain (try sensor A, and if the cloud-filtered scene count is below
`MIN_SCENES`, fall back to sensor B, then C) rather than assuming a fixed sensor assignment
holds uniformly across all cities and years.

## Practical rules encoded in the extraction script

1. Never request Sentinel-2 for 1385 or 1390 — the collection does not exist before mid-2015.
2. Every target year has a fallback sensor list, not a single fixed sensor - checked live
   against the actual scene count per city/year rather than assumed from launch/decommission
   dates alone (see the Landsat 5 gap finding above).
3. For Landsat 7 (any year 2003 onward), SLC-off striping is tolerated rather than gap-filled:
   with dozens of scenes per composite, the median compositor naturally fills most striped
   pixels from a different scene's scan-line position.
4. Composite each target year from a +-4 month window of least-cloud imagery centred on the
   Gregorian target date, not a single scene, to reduce phenological/cloud noise.
5. For 1405 (current year), the compositing window end date is the actual current date
   instead of a fixed year-end, and is explicitly a partial-year composite.
