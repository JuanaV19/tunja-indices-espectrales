"""Calcula cuatro índices espectrales de Landsat 8/9 desde reflectancia de superficie."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from osgeo import gdal, osr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

gdal.UseExceptions()
BANDAS = {"azul": "SR_B2", "rojo": "SR_B4", "nir": "SR_B5", "swir2": "SR_B7"}
NODATA = -9999.0
NOMBRES = ("NDVI", "EVI", "SAVI", "NBR")


def identificar_bandas(dataset):
    """Usa las descripciones del GeoTIFF, no posiciones supuestas."""
    posiciones = {}
    for i in range(1, dataset.RasterCount + 1):
        nombre = dataset.GetRasterBand(i).GetDescription().strip().upper()
        if nombre in BANDAS.values():
            if nombre in posiciones:
                raise ValueError(f"Banda duplicada: {nombre}")
            posiciones[nombre] = i
    faltantes = set(BANDAS.values()) - posiciones.keys()
    if faltantes:
        raise ValueError(f"Faltan descripciones de bandas requeridas: {sorted(faltantes)}")
    return {clave: posiciones[nombre] for clave, nombre in BANDAS.items()}


def leer_reflectancia(dataset, escala, offset):
    posiciones = identificar_bandas(dataset)
    bandas = {}
    for clave, i in posiciones.items():
        b = dataset.GetRasterBand(i)
        a = b.ReadAsArray().astype(np.float64)
        valido = np.isfinite(a) & (b.GetMaskBand().ReadAsArray() != 0)
        if b.GetNoDataValue() is not None:
            valido &= a != b.GetNoDataValue()
        a = a * escala + offset
        # Filtro conservador del caso de estudio: excluye reflectancias fuera de [0, 1].
        valido &= np.isfinite(a) & (a >= 0) & (a <= 1)
        bandas[clave] = np.where(valido, a, np.nan)
    return bandas, posiciones


def division_segura(numerador, denominador, valido):
    salida = np.full(numerador.shape, np.nan, dtype=np.float64)
    np.divide(numerador, denominador, out=salida,
              where=valido & np.isfinite(denominador) & (np.abs(denominador) > 1e-6))
    return salida


def calcular(bandas):
    azul, rojo, nir, swir2 = (bandas[k] for k in BANDAS)
    # Máscara común para comparar índices sobre la misma cobertura de entrada.
    valido = np.logical_and.reduce([np.isfinite(a) for a in bandas.values()])
    diferencia = nir - rojo
    return {
        "NDVI": division_segura(diferencia, nir + rojo, valido),
        "EVI": division_segura(2.5 * diferencia, nir + 6 * rojo - 7.5 * azul + 1, valido),
        "SAVI": division_segura(1.5 * diferencia, nir + rojo + 0.5, valido),
        "NBR": division_segura(nir - swir2, nir + swir2, valido),
    }


def exportar_geotiff(ruta, valores, origen, nombre):
    salida = gdal.GetDriverByName("GTiff").Create(
        str(ruta), origen.RasterXSize, origen.RasterYSize, 1, gdal.GDT_Float32,
        options=["COMPRESS=DEFLATE", "PREDICTOR=3"])
    salida.SetGeoTransform(origen.GetGeoTransform())
    salida.SetProjection(origen.GetProjection())
    banda = salida.GetRasterBand(1)
    banda.SetNoDataValue(NODATA)
    banda.SetDescription(nombre)
    banda.WriteArray(np.where(np.isfinite(valores), valores, NODATA).astype(np.float32))
    salida.FlushCache()
    salida = None


def estadisticas(nombre, a):
    v = a[np.isfinite(a)]
    if v.size == 0:
        raise ValueError(f"No hay píxeles válidos para {nombre}")
    p2, mediana, p98 = np.percentile(v, [2, 50, 98])
    return dict(indice=nombre, pixeles_validos=int(v.size), pixeles_excluidos=int(a.size-v.size),
                porcentaje_valido=round(100*v.size/a.size, 4),
                minimo=float(v.min()), p2=float(p2), media=float(v.mean()),
                mediana=float(mediana), p98=float(p98), maximo=float(v.max()),
                fuera_menos1_mas1=int(np.sum(np.abs(v)>1)))


def graficar(ruta, indices, resumen, origen):
    """El intervalo P2–P98 afecta solo los colores, no los GeoTIFF."""
    gt = origen.GetGeoTransform()
    if gt[2] != 0 or gt[4] != 0 or gt[1] <= 0 or gt[5] >= 0:
        raise ValueError("La figura requiere un raster norte-arriba sin rotación.")
    extent = [gt[0], gt[0]+gt[1]*origen.RasterXSize,
              gt[3]+gt[5]*origen.RasterYSize, gt[3]]
    extent = [x/1000 for x in extent]
    paletas = {"NDVI":"YlGn", "EVI":"YlGn", "SAVI":"YlGn", "NBR":"BrBG"}
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10,
                         "axes.spines.top":False, "axes.spines.right":False})
    fig, axs = plt.subplots(2, 2, figsize=(10.5, 10))
    fig.subplots_adjust(left=.09, right=.90, bottom=.09, top=.89, hspace=.25, wspace=.28)
    fig.text(.09,.96,"Índices espectrales | Tunja, Boyacá",fontsize=19,weight="bold",color="#203b35")
    fig.text(.09,.928,"Landsat 8 · reflectancia de superficie · 30 m",fontsize=11,color="#424b49")
    for ax, nombre, fila in zip(axs.flat, NOMBRES, resumen):
        cmap = plt.get_cmap(paletas[nombre]).copy()
        cmap.set_bad("#e5e5e5")
        im = ax.imshow(np.ma.masked_invalid(indices[nombre]), extent=extent,
                       origin="upper", cmap=cmap, vmin=fila["p2"], vmax=fila["p98"],
                       interpolation="nearest")
        ax.set_title(nombre, loc="left",weight="bold",fontsize=14,pad=8)
        ax.set_xlabel("Este (km)")
        ax.set_ylabel("Norte (km)")
        ax.tick_params(labelsize=9)
        cb=fig.colorbar(im,ax=ax,shrink=.84,pad=.025)
        cb.ax.tick_params(labelsize=9)
        cb.set_ticks(np.linspace(fila["p2"],fila["p98"],4))
        cb.ax.set_yticklabels([f"{v:.2f}" for v in np.linspace(fila["p2"],fila["p98"],4)])
        # Flecha orientada al norte del raster (norte de cuadrícula).
        ax.annotate("N", xy=(.94,.93), xytext=(.94,.80), xycoords="axes fraction",
                    ha="center",va="center",weight="bold",
                    arrowprops=dict(arrowstyle="-|>",color="#263b35"))
    fig.text(.09,.045,"Fuente: Landsat / USGS. WGS 84 / UTM 18N (EPSG:32618). Gris: sin datos válidos.",fontsize=9)
    fig.text(.09,.025,"Visualización P2–P98 por índice; escalas independientes. No equivale a clases de cultivo.",fontsize=9,color="#424b49")
    fig.savefig(ruta,dpi=200,facecolor="white")
    plt.close(fig)


def procesar(entrada, salida, modo):
    entrada, salida = Path(entrada), Path(salida)
    if not entrada.is_file():
        raise FileNotFoundError(entrada)
    salida.mkdir(parents=True, exist_ok=True)
    nombres = [*map(lambda n:n+".tif",NOMBRES),"estadisticas.csv","indices_tunja.png","ejecucion.json"]
    if any((salida/n).exists() for n in nombres):
        raise FileExistsError("La salida ya contiene resultados. Usa otra carpeta.")
    ds = gdal.Open(str(entrada), gdal.GA_ReadOnly)
    if not ds.GetProjection():
        raise ValueError("El TIFF debe tener una referencia espacial.")
    sr = osr.SpatialReference(wkt=ds.GetProjection())
    utm = osr.SpatialReference()
    utm.ImportFromEPSG(32618)
    if not sr.IsSame(utm):
        raise ValueError("Este caso de estudio requiere EPSG:32618 para su figura.")
    escala, offset = (1.0, 0.0) if modo == "reflectancia" else (0.0000275, -0.2)
    bandas, posiciones = leer_reflectancia(ds, escala, offset)
    indices = calcular(bandas)
    resumen = [estadisticas(k, v) for k,v in indices.items()]
    for k,a in indices.items():
        exportar_geotiff(salida/f"{k}.tif", a, ds, k)
    with (salida/"estadisticas.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(resumen[0]))
        w.writeheader()
        w.writerows(resumen)
    graficar(salida/"indices_tunja.png", indices, resumen, ds)
    info = dict(archivo=entrada.name, sha256=hashlib.sha256(entrada.read_bytes()).hexdigest(),
                dimensiones=[ds.RasterXSize,ds.RasterYSize],modo=modo,
                escala=escala,offset=offset,bandas=posiciones,
                descripciones=[ds.GetRasterBand(i).GetDescription() for i in range(1,ds.RasterCount+1)],
                geotransformacion=list(ds.GetGeoTransform()),proyeccion=ds.GetProjection(),
                gdal=gdal.VersionInfo("RELEASE_NAME"),numpy=np.__version__,
                matplotlib=matplotlib.__version__)
    (salida/"ejecucion.json").write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding="utf-8")
    print(f"4 GeoTIFF + figura + estadísticas + registro: {salida}")
    for r in resumen:
        print(f'{r["indice"]}: mediana={r["mediana"]:.4f}, válidos={r["pixeles_validos"]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada",type=Path,required=True)
    parser.add_argument("--salida",type=Path,required=True)
    parser.add_argument("--modo",choices=["reflectancia","dn-c2"],required=True,
                        help="Seleccionar explícitamente si el TIFF ya está escalado.")
    args=parser.parse_args()
    procesar(args.entrada,args.salida,args.modo)


if __name__ == "__main__":
    main()
