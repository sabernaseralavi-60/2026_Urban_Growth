/**
 * Accuracy Assessment for the built-up classification produced by extraction_scripts.js
 * (addresses critique point #8 - a threshold classification without a reported accuracy
 * is not publishable). Run AFTER extraction_scripts.js, for one city/year at a time
 * (edit CITY / PERSIAN_YEAR below), because reference-point labeling is manual.
 *
 * Workflow:
 *  1. Script generates N stratified random points inside the AOI (half inside the
 *     classified built-up mask, half outside).
 *  2. You visually label each point true/false using Google Earth's historical
 *     high-resolution basemap (Map > Satellite, or the Timelapse tool) for the
 *     corresponding target year, by clicking through the point list in the Inspector.
 *  3. Paste your labels into the REFERENCE_LABELS object at the bottom and re-run to get
 *     the confusion matrix, Overall Accuracy and Kappa.
 */

var CITY = 'Kerman';        // change to 'Yazd' / 'Shiraz' / 'Hamedan' for the other cities
var PERSIAN_YEAR = 1395;    // change to re-run for each of the 5 target years
var N_POINTS_PER_CLASS = 40;

// --- re-declare the same AOI/classification pipeline used in extraction_scripts.js ---
// (kept minimal/duplicated here on purpose so this file can be run standalone in the
//  Code Editor without cross-file imports, which GEE's Code Editor does not support
//  for plain .js files outside of its own repo system)
var CITIES = {
  Kerman:  {center: ee.Geometry.Point([57.0788, 30.2832]), bufferKm: 25},
  Yazd:    {center: ee.Geometry.Point([54.3569, 31.8974]), bufferKm: 20},
  Shiraz:  {center: ee.Geometry.Point([52.5386, 29.6100]), bufferKm: 35},
  Hamedan: {center: ee.Geometry.Point([48.5146, 34.7992]), bufferKm: 20}
};
var aoi = CITIES[CITY].center.buffer(CITIES[CITY].bufferKm * 1000);

// Load the exported classified raster (upload it back as an Image asset first:
// Assets > Upload > Image, using the GeoTIFF exported by extraction_scripts.js)
var builtupAsset = 'users/YOUR_USERNAME/builtup_' + CITY + '_' + PERSIAN_YEAR; // <-- EDIT
var builtup = ee.Image(builtupAsset);

// 1. Stratified random sample: 50% from builtup==1, 50% from builtup==0
var stratified = builtup.unmask(0).stratifiedSample({
  numPoints: N_POINTS_PER_CLASS,
  classBand: 'builtup',
  region: aoi,
  scale: 30,
  geometries: true
});
print('Reference sample points (inspect each in the Inspector tab against a high-res basemap):', stratified);
Map.centerObject(aoi, 11);
Map.addLayer(builtup, {palette: ['grey']}, 'Classified built-up');
Map.addLayer(stratified, {color: 'yellow'}, 'Points to label');

// 2. AFTER manually labeling every point (0 = confirmed non-built, 1 = confirmed built)
//    from a high-resolution historical basemap, paste the ordered label array here and
//    uncomment the block below. The array order must match the order printed above
//    (Console > expand the FeatureCollection > read off `system:index` order).
//
// var REFERENCE_LABELS = [1, 1, 0, 1, 0, /* ... N_POINTS_PER_CLASS*2 labels ... */];
//
// var labeled = ee.FeatureCollection(
//   stratified.toList(stratified.size()).map(function (f, i) {
//     return ee.Feature(f).set('reference', REFERENCE_LABELS[i]);
//   })
// );
// var confusionInput = labeled.map(function (f) {
//   return f.set('predicted', ee.Number(f.get('builtup')));
// });
// var confusionMatrix = confusionInput.errorMatrix('reference', 'predicted');
// print('Confusion Matrix:', confusionMatrix);
// print('Overall Accuracy:', confusionMatrix.accuracy());
// print('Kappa:', confusionMatrix.kappa());
// print('Producers Accuracy (per class):', confusionMatrix.producersAccuracy());
// print('Consumers/Users Accuracy (per class):', confusionMatrix.consumersAccuracy());

// Report the resulting Overall Accuracy / Kappa for every city-year combination in
// Final_Report (Methods > Accuracy Assessment table). A common publication threshold is
// Overall Accuracy >= 85% and Kappa >= 0.75; below that, revisit the NDBI threshold or
// switch to the Random Forest classifier stub in extraction_scripts.js.
