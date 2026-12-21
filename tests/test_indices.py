import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from osgeo import gdal, osr

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from calcular_indices import (identificar_bandas, leer_reflectancia, calcular,
                              division_segura, procesar, NODATA)


def crear_raster(nombres, valores):
    ds = gdal.GetDriverByName("MEM").Create("", 2, 1, len(nombres), gdal.GDT_Float64)
    for i, (nombre, valor) in enumerate(zip(nombres, valores),1):
        b = ds.GetRasterBand(i)
        b.SetDescription(nombre)
        b.WriteArray(np.array([valor],dtype=float))
    return ds


class PruebasIndices(unittest.TestCase):
    def test_formulas_y_orden_invertido(self):
        ds = crear_raster(["SR_B7","SR_B5","SR_B2","SR_B4"],
                         [[.2,.2],[.6,.6],[.1,.1],[.2,.2]])
        a, posiciones=leer_reflectancia(ds,1,0)
        self.assertEqual(posiciones,{"azul":3,"rojo":4,"nir":2,"swir2":1})
        out=calcular(a)
        esperado={"NDVI":.5,"EVI":1/2.05,"SAVI":.6/1.3,"NBR":.5}
        for k,v in esperado.items():
            np.testing.assert_allclose(out[k],v)

    def test_faltantes_y_duplicados(self):
        with self.assertRaises(ValueError):
            identificar_bandas(crear_raster(["SR_B2"],[[.1,.1]]))
        with self.assertRaises(ValueError):
            identificar_bandas(crear_raster(["SR_B2","SR_B2"],[[.1,.1],[.1,.1]]))

    def test_nodata_y_reflectancia_invalida(self):
        ds=crear_raster(["SR_B2","SR_B4","SR_B5","SR_B7"],
                        [[.1,.1],[.2,.2],[.6,1.1],[.2,.2]])
        ds.GetRasterBand(1).SetNoDataValue(.1)
        a,_=leer_reflectancia(ds,1,0)
        self.assertTrue(np.isnan(calcular(a)["NDVI"]).all())
        ds.GetRasterBand(1).DeleteNoDataValue()
        a,_=leer_reflectancia(ds,1,0)
        self.assertTrue(np.isfinite(calcular(a)["NDVI"][0,0]))
        self.assertTrue(np.isnan(calcular(a)["SAVI"][0,1]))

    def test_division_cero(self):
        r=division_segura(np.array([0.,1.]),np.array([0.,2.]),np.ones(2,bool))
        self.assertTrue(np.isnan(r[0]))
        self.assertAlmostEqual(r[1],.5)

    def test_escalado_dn(self):
        ds=crear_raster(["SR_B2","SR_B4","SR_B5","SR_B7"],
                         [[10000,10000],[10000,10000],[20000,20000],[10000,10000]])
        a,_=leer_reflectancia(ds,.0000275,-.2)
        np.testing.assert_allclose(a["rojo"],.075)
        np.testing.assert_allclose(a["nir"],.35)

    def test_integracion_tunja(self):
        entrada=RAIZ/"datos"/"Landsat8_SR_Tunja.tif"
        src=gdal.Open(str(entrada))
        with tempfile.TemporaryDirectory() as tmp:
            procesar(entrada,tmp,"reflectancia")
            for k in ("NDVI","EVI","SAVI","NBR"):
                ds=gdal.Open(str(Path(tmp)/f"{k}.tif"))
                self.assertEqual((ds.RasterXSize,ds.RasterYSize),(334,333))
                self.assertEqual(ds.GetGeoTransform(),src.GetGeoTransform())
                a=ds.ReadAsArray()
                self.assertEqual(int((a==NODATA).sum()),671)
                self.assertEqual(ds.GetRasterBand(1).GetNoDataValue(),NODATA)
                self.assertTrue(osr.SpatialReference(wkt=ds.GetProjection()).IsSame(
                    osr.SpatialReference(wkt=src.GetProjection())))
            ndvi=gdal.Open(str(Path(tmp)/"NDVI.tif")).ReadAsArray()
            self.assertAlmostEqual(float(np.median(ndvi[ndvi!=NODATA])),.450005,places=5)
            with self.assertRaises(FileExistsError):
                procesar(entrada,tmp,"reflectancia")


if __name__=="__main__":
    unittest.main()
