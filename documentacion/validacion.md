# Validación técnica

## Incidente identificado en el taller de 2025

El TIFF real contiene estas bandas, numeradas desde 1:

| Posición | Descripción | Significado |
|---:|---|---|
| 1 | SR_B2 | Azul |
| 2 | SR_B3 | Verde |
| 3 | SR_B4 | Rojo |
| 4 | SR_B5 | Infrarrojo cercano |
| 5 | SR_B6 | SWIR1 |
| 6 | SR_B7 | SWIR2 |

El código del notebook asumía rojo=1, NIR=2, azul=3 y SWIR=4. Por tanto, las fórmulas estaban aplicadas a bandas equivocadas. En particular, el SAVI original coincide con el cálculo 1,5 × (verde − azul) / (verde + azul + 0,5): sobre 110.634 píxeles finitos comunes, el error absoluto medio frente al SAVI histórico fue 5,51 × 10⁻⁹ y el error máximo 9,00 × 10⁻⁸, aproximadamente. Esto confirma la correspondencia con la asignación incorrecta; las diferencias residuales son compatibles con la precisión Float32.

La revisión calcula SAVI con SR_B5 y SR_B4 y NBR con SR_B5 y SR_B7. El código detecta descripciones faltantes o duplicadas y se detiene en lugar de adivinar el orden de bandas.

## Verificación de la nueva ejecución

- Dimensiones: 334 × 333; resolución: 30 m; sistema: EPSG:32618.
- 111.222 píxeles totales, 110.551 válidos (99,3967 %) y 671 excluidos por índice.
- Se conservan los valores continuos de los índices; se utiliza -9999 como NoData de salida.
- Se mantiene el origen, la extensión, el tamaño de píxel y el sistema de coordenadas.
- EVI tuvo dos resultados superiores a 1; se registran en el CSV y no se truncan automáticamente. Son casos que ameritan revisión adicional.
- Las escalas de visualización son independientes y no constituyen umbrales agronómicos.
- La máscara conservadora de reflectancia [0, 1] es una decisión de esta revisión. No elimina necesariamente toda nube, sombra o artefacto ni acredita la calidad de cada píxel.
- No hay fecha de adquisición ni identificadores de escenas originales en el GeoTIFF. La descarga histórica no se puede reconstruir exactamente con los elementos disponibles.

## Pruebas

Las pruebas cubren fórmulas conocidas, orden variable de bandas, descripciones faltantes/duplicadas, NoData, reflectancias inválidas, división por cero, escalado de números digitales e integración con el raster real. La prueba de integración verifica cuatro GeoTIFF, número de píxeles excluidos, referencia espacial, mediana de NDVI y protección contra sobreescritura.

Ejecutar: `python -m unittest discover -s tests -v`.

Esta validación es informática y espectral, no una validación de campo. Las decisiones y la revisión del código fueron asistidas por IA; se recomienda que la autora ejecute y compruebe el flujo en su equipo antes de publicar.
