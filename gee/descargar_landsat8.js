// Ejemplo independiente de adquisición en Google Earth Engine.
// No reconstruye ni certifica la descarga histórica del GeoTIFF incluido.
// Ejecutar en https://code.earthengine.google.com/ con un proyecto habilitado.

var area = ee.Geometry.Rectangle(
    [675795, 607095, 685815, 617085], 'EPSG:32618', false);
var inicio = '2024-01-01';
var finExclusivo = '2025-01-01';
var bandas = ['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7'];

function preparar(image) {
  // QA_PIXEL bits 0–5: relleno, nube dilatada, cirros, nube, sombra, nieve.
  var despejado = image.select('QA_PIXEL').bitwiseAnd(63).eq(0);
  var sinSaturacion = image.select('QA_RADSAT').eq(0);
  return image.select(bandas)
    .multiply(0.0000275).add(-0.2)
    .updateMask(despejado.and(sinSaturacion))
    .copyProperties(image, ['system:time_start', 'LANDSAT_PRODUCT_ID']);
}

var escenas = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .filterBounds(area).filterDate(inicio, finExclusivo);
print('Escenas disponibles', escenas.size());
print('Identificadores Landsat', escenas.aggregate_array('LANDSAT_PRODUCT_ID'));

var compuesto = escenas.map(preparar).median().clip(area);
Map.centerObject(area, 11);
Map.addLayer(compuesto, {bands: ['SR_B4', 'SR_B3', 'SR_B2'], min: 0.02, max: 0.3},
  'RGB de reflectancia de superficie');
Export.image.toDrive({
  image: compuesto.toFloat().unmask(-9999, false),
  description: 'Landsat8_SR_Tunja_ejemplo_2024',
  region: area,
  crs: 'EPSG:32618',
  crsTransform: [30, 0, 675795, 0, -30, 617085],
  maxPixels: 1e8,
  fileFormat: 'GeoTIFF',
  formatOptions: {noData: -9999}
});
