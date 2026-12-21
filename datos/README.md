# Datos de entrada

`Landsat8_SR_Tunja.tif` es el recorte multibanda utilizado en el taller académico, aportado por Juana Valentina Rincón Prieto. La usuaria identifica Google Earth Engine como plataforma de obtención y Landsat 8 como sensor.

Metadatos comprobados en el archivo: 334 × 333 píxeles, seis bandas Float64 denominadas SR_B2 a SR_B7, resolución de 30 m, EPSG:32618, extensión UTM [675795, 607095, 685815, 617085] m. Los valores ya están en reflectancia (son coherentes con el factor y desplazamiento Landsat C2); no se vuelven a escalar. No hay bandas QA en este recorte.

**Trazabilidad pendiente:** el archivo no contiene fecha de adquisición, identificadores de escenas ni registro de la máscara aplicada en la descarga histórica. No se atribuye el recorte a un compuesto específico de 2024 sin ese respaldo. El ejemplo GEE incluido es una forma independiente de adquirir datos equivalentes, no una reconstrucción demostrada de estos píxeles.

Fuente de referencia: US Geological Survey (USGS), Landsat. Los datos Landsat de USGS son de dominio público; el archivo de origen se conserva sin cambios. Véase el [catálogo de Landsat 8 SR](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC08_C02_T1_L2). La atribución no concede derechos sobre imágenes comerciales ni sobre otros recursos del taller.
