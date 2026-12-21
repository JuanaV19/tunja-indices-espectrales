# Procesamiento de índices espectrales en Tunja, Colombia

Cálculo reproducible de NDVI, EVI, SAVI y NBR a partir de un GeoTIFF de reflectancia de superficie Landsat 8, con Python, GDAL, NumPy y Matplotlib.

**Juana Valentina Rincón Prieto** · Ingeniera Agrónoma | Especialista en Sistemas de Información Geográfica

Taller académico de teledetección (UPTC, 2025), revisado y refactorizado en diciembre de 2026 con asistencia de IA. El repositorio documenta el caso de estudio, los cálculos corregidos y las pruebas realizadas; no presenta el código asistido como desarrollo enteramente independiente.

## Objetivo

Automatizar el análisis de un recorte satelital en Tunja, transformar las bandas espectrales en variables interpretables para estudios de vegetación y exportar resultados georreferenciados. La revisión corrige un problema detectado en la identificación de bandas del taller original y añade comprobaciones para evitar repetirlo.

## Resultados

![Comparación de NDVI, EVI, SAVI y NBR calculados sobre el GeoTIFF de Tunja](resultados/indices_tunja.png)

El recorte abarca aproximadamente 100,1 km², con 111.222 píxeles de 30 m y sistema WGS 84 / UTM 18N (EPSG:32618). La máscara conservadora dejó 110.551 píxeles válidos en cada índice (99,40 % del raster); se excluyeron 671.

| Índice | P2 | Mediana | P98 | Aplicación |
|---|---:|---:|---:|---|
| NDVI | 0,124 | 0,450 | 0,805 | Contraste asociado a cobertura vegetal |
| EVI | 0,079 | 0,260 | 0,598 | Respuesta de vegetación con corrección del fondo y efectos atmosféricos |
| SAVI | 0,081 | 0,266 | 0,553 | Reducción de la influencia del suelo |
| NBR | −0,125 | 0,145 | 0,606 | Contraste NIR/SWIR2; útil en estudios de áreas quemadas |

Las medianas se calcularon sobre valores válidos. P2 y P98 mejoran la visualización, **sin cambiar los valores** guardados en los GeoTIFF. En la figura se aprecian zonas centrales de menor respuesta NDVI y sectores periféricos de mayor respuesta; esto es una observación espectral, no una clasificación de cultivos ni una validación agronómica. NBR por sí solo no demuestra incendios ni su severidad; para ello se necesitan otros datos, como observaciones antes y después del evento.

[Estadísticas completas (CSV)](resultados/estadisticas.csv) · [Registro de ejecución (JSON)](resultados/ejecucion.json) · [Validación técnica](documentacion/validacion.md)

## Metodología y control de calidad

1. Abrir el GeoTIFF y comprobar el sistema de referencia.
2. Identificar cada banda por su descripción (p. ej., SR_B5), no por una posición asumida.
3. Seleccionar explícitamente si los valores ya son reflectancia o si son números digitales Landsat C2 sin escalar.
4. Excluir datos faltantes y reflectancias fuera de [0, 1] mediante una máscara común de las cuatro bandas utilizadas.
5. Calcular los índices por operaciones vectorizadas con NumPy; proteger las divisiones por cero.
6. Exportar cuatro GeoTIFF Float32 con la georreferenciación original y NoData explícito, una figura y estadísticas reproducibles.

| Índice | Ecuación (reflectancia) |
|---|---|
| NDVI | (NIR − R) / (NIR + R) |
| EVI | 2,5 × (NIR − R) / (NIR + 6R − 7,5B + 1) |
| SAVI | 1,5 × (NIR − R) / (NIR + R + 0,5) |
| NBR | (NIR − SWIR2) / (NIR + SWIR2) |

**Hallazgo de la revisión:** el TIFF contiene azul, verde, rojo, infrarrojo cercano, SWIR1 y SWIR2, en ese orden. El código de 2025 asumía un arreglo distinto. El SAVI histórico se reprodujo casi exactamente usando verde y azul, lo que confirmó el problema. Después de corregir las bandas, la mediana del SAVI válido es 0,2663. Esta corrección es de método, no un cambio de color.

## Reproducir el análisis

Se incluye el recorte utilizado. No se requiere ArcGIS Pro ni acceso a Earth Engine para el procesamiento local. Con Miniforge o Conda instalado, desde la raíz del repositorio:

```bash
conda env create -f environment.yml
conda activate tunja-sig
python src/calcular_indices.py --entrada datos/Landsat8_SR_Tunja.tif --salida resultados_prueba --modo reflectancia
python -m unittest discover -s tests -v
```

Usar una carpeta de salida nueva para cada ejecución: el programa protege los resultados anteriores. El modo `dn-c2` se reserva para productos Landsat Collection 2 SR sin escalar, con bandas identificadas y el mismo sistema de referencia. No utilizarlo con el archivo incluido. El código se probó con GDAL y NumPy; la instalación Conda es una propuesta reproducible, no se ejecutó ese instalador durante la revisión.

## Estructura

```text
datos/           Recorte Landsat y notas de trazabilidad
src/             Cálculo local en Python
tests/           Pruebas unitarias e integración con el recorte real
gee/             Ejemplo independiente de adquisición y preprocesamiento
resultados/      GeoTIFF, figura, CSV y registro de ejecución
documentacion/   Hallazgo, validación y limitaciones
environment.yml  Entorno de dependencias
```

## Google Earth Engine

El taller original exploró Sentinel-2 y Landsat mediante JavaScript. Se incluye un [ejemplo nuevo de descarga Landsat 8](gee/descargar_landsat8.js) con una ventana de fechas configurable, selección de bandas, máscara QA, escalado y exportación. Está separado del procesamiento local; no se ejecutó en Earth Engine durante esta revisión ni se garantiza que reproduzca la escena histórica.

## Alcance y fuentes

- La escena local no conserva identificadores originales, fecha de adquisición ni bandas QA. No se certifica ausencia de nubes; el filtro de reflectancia no reemplaza una máscara de nubes.
- No se dispone de información de campo para validar estado de cultivos, especies o rendimiento.
- El código de 2025 fue realizado en el contexto de un ejercicio académico asistido por IA. El JavaScript de referencia del taller tenía la atribución «Gavi (adaptado por ChatGPT)»; no se redistribuye ese código ni imágenes RapidEye.
- Datos Landsat: USGS, [catálogo de reflectancia de superficie Landsat 8](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC08_C02_T1_L2).
- Fórmulas: USGS — [NDVI](https://www.usgs.gov/landsat-missions/landsat-normalized-difference-vegetation-index), [EVI](https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index), [SAVI](https://www.usgs.gov/landsat-missions/landsat-soil-adjusted-vegetation-index), [NBR](https://www.usgs.gov/landsat-missions/landsat-normalized-burn-ratio).

La muestra está orientada a evidenciar procesamiento geoespacial, revisión de código, manejo de datos, validación numérica y documentación técnica.
