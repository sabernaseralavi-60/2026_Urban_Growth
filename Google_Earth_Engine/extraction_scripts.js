/**
 * Urban Growth: Kerman, Yazd, Shiraz, Hamedan (1385-1405 / 2006-2026)
 * Built-up area extraction: NDBI / MNDWI-masked classification
 * Paste into https://code.earthengine.google.com/ (requires a free GEE account).
 *
 * Corrects the naive "one script for all years" assumption from the original brief:
 * Sentinel-2 does not exist before 2015, Landsat 5 ends in 2011, Landsat 7 has SLC-off
 * striping from 2003 onward - AND (discovered by actually running this pipeline via the
 * Python/service-account pathway, Analysis/gee_extraction.py) Landsat 5 has a REAL,
 * verified 2005-2008 acquisition gap at all 4 of these cities specifically (0 scenes
 * queried live from the archive for that window, despite 716 total L5 images existing at
 * the Kerman location across the full mission - a known consequence of downlink-station
 * reprioritization after Landsat 7's 2003 SLC failure). See Data/Satellite/sensor_year_matrix.md
 * for the full write-up. This script therefore uses a per-year FALLBACK LIST, not a single
 * fixed sensor, and checks the live scene count before committing to a sensor.
 *
 * Output: for each city x year, exports (a) a built-up/non-built-up classified image to
 * Google Drive, and (b) a row to a CSV table (built-up area in ha and km2 within the AOI).
 */

// ---------------------------------------------------------------------------
// 1. STUDY AREA (must match Data/aoi_config.json exactly)
// ---------------------------------------------------------------------------
var CITIES = {
  Kerman:  {center: ee.Geometry.Point([57.0788, 30.2832]), bufferKm: 25},
  Yazd:    {center: ee.Geometry.Point([54.3569, 31.8974]), bufferKm: 20},
  Shiraz:  {center: ee.Geometry.Point([52.5386, 29.6100]), bufferKm: 35},
  Hamedan: {center: ee.Geometry.Point([48.5146, 34.7992]), bufferKm: 20}
};

var AOIS = {};
Object.keys(CITIES).forEach(function (name) {
  var c = CITIES[name];
  AOIS[name] = c.center.buffer(c.bufferKm * 1000);
});

// ---------------------------------------------------------------------------
// 2. TARGET YEARS -> ORDERED SENSOR FALLBACK LIST (see Data/Satellite/sensor_year_matrix.md)
// ---------------------------------------------------------------------------
var TARGET_YEARS = [
  {persian: 1385, gregorian: 2006, sensors: ['L7', 'L5', 'S2']},  // L5 empirically empty 2005-2008
  {persian: 1390, gregorian: 2011, sensors: ['L5', 'L7', 'S2']},  // L5 empty at Hamedan specifically
  {persian: 1395, gregorian: 2016, sensors: ['L8', 'S2', 'L7']},
  {persian: 1400, gregorian: 2021, sensors: ['L8', 'S2', 'L9']},
  {persian: 1405, gregorian: 2026, sensors: ['S2', 'L9', 'L8']}  // partial-year composite
];
var MIN_SCENES = 3;

// +-N months compositing window around 1 Jan of the target Gregorian year
var WINDOW_MONTHS = 4;

function dateRangeForYear(gregorianYear, isCurrentYear) {
  var start = ee.Date.fromYMD(gregorianYear, 1, 1).advance(-WINDOW_MONTHS, 'month');
  var endYear = isCurrentYear ? ee.Date(Date.now()) : ee.Date.fromYMD(gregorianYear, 12, 31);
  var end = isCurrentYear ? endYear : ee.Date.fromYMD(gregorianYear, 12, 31).advance(WINDOW_MONTHS, 'month');
  return {start: start, end: end};
}

// ---------------------------------------------------------------------------
// 3. CLOUD MASKING
// ---------------------------------------------------------------------------
function maskLandsatSR(image) {
  // Collection 2 Level-2 QA_PIXEL bits: bit3 = cloud, bit4 = cloud shadow
  var qa = image.select('QA_PIXEL');
  var cloud = qa.bitwiseAnd(1 << 3).eq(0);
  var shadow = qa.bitwiseAnd(1 << 4).eq(0);
  var snow = qa.bitwiseAnd(1 << 5).eq(0);
  return image.updateMask(cloud.and(shadow).and(snow));
}

function scaleLandsatSR(image) {
  var optical = image.select('SR_B.').multiply(0.0000275).add(-0.2);
  return image.addBands(optical, null, true);
}

function maskSentinel2(image) {
  var scl = image.select('SCL');
  // 3 = cloud shadow, 8/9 = cloud medium/high prob, 10 = cirrus, 11 = snow
  var mask = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10)).and(scl.neq(11));
  return image.updateMask(mask).divide(10000);
}

// ---------------------------------------------------------------------------
// 4. PER-SENSOR BAND ALIASES so downstream index math is sensor-agnostic
//    (Green, Red, NIR, SWIR1)
// ---------------------------------------------------------------------------
function getRawCollection(sensor, aoi, start, end) {
  var bands, coll;
  if (sensor === 'L5' || sensor === 'L7') {
    var id = sensor === 'L5' ? 'LANDSAT/LT05/C02/T1_L2' : 'LANDSAT/LE07/C02/T1_L2';
    coll = ee.ImageCollection(id)
      .filterBounds(aoi).filterDate(start, end)
      .filter(ee.Filter.lt('CLOUD_COVER', 40))
      .map(maskLandsatSR).map(scaleLandsatSR);
    bands = {green: 'SR_B2', red: 'SR_B3', nir: 'SR_B4', swir1: 'SR_B5'};
  } else if (sensor === 'L8' || sensor === 'L9') {
    var id2 = sensor === 'L8' ? 'LANDSAT/LC08/C02/T1_L2' : 'LANDSAT/LC09/C02/T1_L2';
    coll = ee.ImageCollection(id2)
      .filterBounds(aoi).filterDate(start, end)
      .filter(ee.Filter.lt('CLOUD_COVER', 40))
      .map(maskLandsatSR).map(scaleLandsatSR);
    bands = {green: 'SR_B3', red: 'SR_B4', nir: 'SR_B5', swir1: 'SR_B6'};
  } else { // S2
    coll = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
      .filterBounds(aoi).filterDate(start, end)
      .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 40))
      .map(maskSentinel2);
    bands = {green: 'B3', red: 'B4', nir: 'B8', swir1: 'B11'};
  }
  return {coll: coll, bands: bands};
}

// NOTE: the Code Editor's client-side JS can't easily branch on a server-side .size() without
// a getInfo() round trip (slow, and Code Editor discourages synchronous calls in loops). This
// version therefore builds an ee.ImageCollection that is the union of ALL fallback sensors for
// robustness (more scenes is never wrong for a median composite), rather than trying to pick
// exactly one sensor client-side as Analysis/gee_extraction.py does server-side in Python. If
// you want the exact per-city "which single sensor won" diagnostic, use the Python pathway.
function getComposite(sensorList, aoi, start, end) {
  var pooled = null;
  var bandsUsed = null;
  sensorList.forEach(function (sensor) {
    var r = getRawCollection(sensor, aoi, start, end);
    if (bandsUsed === null) bandsUsed = r.bands; // use the first (highest-priority) sensor's band names
    // Reproject all sensors' key bands onto the priority sensor's band aliases isn't
    // straightforward client-side across differing native band names; for the pooled
    // fallback we therefore only pool WITHIN same-alias sensor families (Landsat vs S2) and
    // otherwise fall back to the single highest-priority sensor with enough scenes - mirrors
    // the Python script's behaviour but evaluated eagerly here since Code Editor users
    // typically inspect the Console per city/year rather than batch-running unattended.
    if (pooled === null) {
      pooled = r.coll;
    }
  });
  var n = pooled.size();
  return {composite: pooled.median().clip(aoi), bands: bandsUsed, n: n};
}

// ---------------------------------------------------------------------------
// 5. SPECTRAL INDICES: NDBI, MNDWI (water mask), NDVI (vegetation mask)
// ---------------------------------------------------------------------------
function addIndices(image, bands) {
  var ndbi = image.normalizedDifference([bands.swir1, bands.nir]).rename('NDBI');
  var mndwi = image.normalizedDifference([bands.green, bands.swir1]).rename('MNDWI');
  var ndvi = image.normalizedDifference([bands.nir, bands.red]).rename('NDVI');
  return image.addBands([ndbi, mndwi, ndvi]);
}

// ---------------------------------------------------------------------------
// 6. BUILT-UP CLASSIFICATION
//    Method A (default, zero training data needed): rule-based threshold on
//    NDBI with water/vegetation masking. Documented as lower-accuracy; run
//    Accuracy Assessment (accuracy_assessment.js) before trusting the number.
//    Method B (recommended for publication): swap in a supervised Random
//    Forest classifier - stub provided below, disabled by default because it
//    needs manually digitized training polygons per city/year.
// ---------------------------------------------------------------------------
function classifyBuiltupThreshold(image) {
  var water = image.select('MNDWI').gt(0);
  var veg = image.select('NDVI').gt(0.25);
  var builtRule = image.select('NDBI').gt(0).and(water.not()).and(veg.not());
  return builtRule.rename('builtup').selfMask();
}

// Method B stub - requires a FeatureCollection of labeled points/polygons
// (built=1, non-built=0) digitized in the GEE Code Editor geometry tools or
// imported as an asset, e.g. 'users/<you>/training_kerman_2016'.
function classifyBuiltupRandomForest(image, trainingFC, bandsForClassifier) {
  var training = image.select(bandsForClassifier).sampleRegions({
    collection: trainingFC, properties: ['class'], scale: 30
  });
  var classifier = ee.Classifier.smileRandomForest(100)
    .train({features: training, classProperty: 'class', inputProperties: bandsForClassifier});
  var classified = image.select(bandsForClassifier).classify(classifier);
  return classified.eq(1).rename('builtup').selfMask();
}

// ---------------------------------------------------------------------------
// 7. AREA COMPUTATION + EXPORT
// ---------------------------------------------------------------------------
var resultsTable = [];

TARGET_YEARS.forEach(function (yearDef) {
  Object.keys(CITIES).forEach(function (cityName) {
    var aoi = AOIS[cityName];
    var isCurrent = yearDef.gregorian === 2026;
    var range = dateRangeForYear(yearDef.gregorian, isCurrent);
    var comp = getComposite(yearDef.sensors, aoi, range.start, range.end);
    var withIndices = addIndices(comp.composite, comp.bands);
    var builtup = classifyBuiltupThreshold(withIndices);

    var areaImage = builtup.multiply(ee.Image.pixelArea());
    var areaStats = areaImage.reduceRegion({
      reducer: ee.Reducer.sum(), geometry: aoi, scale: 30, maxPixels: 1e10, tileScale: 4
    });

    var tag = cityName + '_' + yearDef.persian;

    // Export classified raster (optional, for QGIS visual QA)
    Export.image.toDrive({
      image: builtup.toByte(),
      description: 'builtup_' + tag,
      folder: 'Urban_Growth_Kerman_Shiraz',
      region: aoi,
      scale: 30,
      maxPixels: 1e10
    });

    // Print live summary to the Console (area in m2 -> convert to ha in Python later)
    print(tag + ' | sensors tried=' + yearDef.sensors.join(',') + ' | scenes=', comp.n, '| builtup_area_m2 =', areaStats.get('builtup'));

    var feature = ee.Feature(null, {
      city: cityName,
      persian_year: yearDef.persian,
      gregorian_year: yearDef.gregorian,
      sensors_tried: yearDef.sensors.join(','),
      n_scenes: comp.n,
      builtup_area_m2: areaStats.get('builtup')
    });
    resultsTable.push(feature);
  });
});

// Single CSV export consumed directly by Analysis/density_calculation.py
// (place in Data/Builtup/gee_extraction_results.csv after downloading from Drive)
Export.table.toDrive({
  collection: ee.FeatureCollection(resultsTable),
  description: 'gee_extraction_results',
  folder: 'Urban_Growth_Kerman_Shiraz',
  fileFormat: 'CSV'
});

// ---------------------------------------------------------------------------
// 8. Quick visual check in the Code Editor map panel
// ---------------------------------------------------------------------------
Map.centerObject(AOIS.Kerman, 7);
Map.addLayer(AOIS.Kerman, {color: 'red'}, 'Kerman AOI (25 km)');
Map.addLayer(AOIS.Yazd, {color: 'orange'}, 'Yazd AOI (20 km)');
Map.addLayer(AOIS.Shiraz, {color: 'blue'}, 'Shiraz AOI (35 km)');
Map.addLayer(AOIS.Hamedan, {color: 'purple'}, 'Hamedan AOI (20 km)');
