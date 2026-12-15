"""
Pruebas unitarias (sin base de datos) de:
  - las claves de autorización de los operarios (backend/claves.py)
  - el rechazo de textos que no son números en los campos numéricos (backend/modelos.py)

Uso, desde la carpeta del proyecto:
  backend/.venv/Scripts/python -m unittest pruebas/test_claves_y_numeros.py -v      (Windows)
  backend/.venv/bin/python -m unittest pruebas/test_claves_y_numeros.py -v          (Linux/macOS)
"""
import os
import sys
import types
import unittest

# backend/ en la ruta y una base de datos FALSA en memoria (database.py se conecta a PostgreSQL al importarse)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))
OPERARIOS: dict[int, dict] = {}
AREAS: set[tuple[int, str]] = set()


def _query(sql, params=None, fetch="all"):
    if sql.startswith("SELECT id, nombre, activo, clave_hash FROM operarios"):
        o = OPERARIOS.get(params[0])
        return dict(o) if o else None
    if sql.startswith("SELECT 1 AS ok FROM operario_areas"):
        return {"ok": 1} if (params[0], params[1]) in AREAS else None
    if sql.startswith("UPDATE operarios SET clave_hash"):
        OPERARIOS[params[1]]["clave_hash"] = params[0]
        return None
    raise AssertionError(f"consulta inesperada: {sql}")


sys.modules["database"] = types.SimpleNamespace(query=_query, get_conn=None)

from fastapi import HTTPException  # noqa: E402
from pydantic import ValidationError  # noqa: E402

import claves  # noqa: E402
from modelos import Modelo  # noqa: E402


def estado(fn, *a, **k):
    """Código HTTP que lanza fn (200 si no lanza nada)."""
    try:
        fn(*a, **k)
        return 200
    except HTTPException as e:
        return e.status_code


class Huella(unittest.TestCase):
    def test_la_clave_no_queda_en_la_huella(self):
        h = claves.generar_huella("2580")
        self.assertTrue(h.startswith("scrypt$"))
        partes = h.split("$")                               # scrypt$N$r$p$sal$hash
        self.assertEqual(len(partes), 6)
        self.assertEqual((len(partes[4]), len(partes[5])), (32, 64))   # solo sal y huella en hexadecimal

    def test_misma_clave_da_huellas_distintas_por_la_sal(self):
        self.assertNotEqual(claves.generar_huella("2580"), claves.generar_huella("2580"))

    def test_coincide(self):
        h = claves.generar_huella("739154")
        self.assertTrue(claves.coincide("739154", h))
        self.assertFalse(claves.coincide("739155", h))
        self.assertFalse(claves.coincide("739154", "basura"))
        self.assertFalse(claves.coincide("739154", "md5$1$2$3$aa$bb"))


class Formato(unittest.TestCase):
    def test_acepta(self):
        for c in ("2580", "739154", "10293847", " 4826 "):
            self.assertEqual(estado(claves.validar_formato, c), 200, c)

    def test_rechaza(self):
        for c in ("", None, "12a4", "12 34", "123", "123456789", "-1234", "1.234", "1111", "1234", "4321", "56789", "٣٤٥٦"):
            self.assertEqual(estado(claves.validar_formato, c), 400, repr(c))


class Verificacion(unittest.TestCase):
    def setUp(self):
        OPERARIOS.clear(); AREAS.clear(); claves._fallos.clear()
        OPERARIOS[1] = {"id": 1, "nombre": "Ana Rojas", "activo": True, "clave_hash": claves.generar_huella("2580")}
        OPERARIOS[2] = {"id": 2, "nombre": "Luis Pérez", "activo": True, "clave_hash": None}
        OPERARIOS[3] = {"id": 3, "nombre": "Inactivo", "activo": False, "clave_hash": claves.generar_huella("2580")}
        AREAS.update({(1, "Laboratorio"), (2, "Laboratorio")})

    def test_clave_correcta(self):
        self.assertEqual(claves.verificar_operario(1, "2580", "Laboratorio"), {"id": 1, "nombre": "Ana Rojas"})

    def test_clave_de_otro_operario_no_sirve(self):
        OPERARIOS[2]["clave_hash"] = claves.generar_huella("9173")
        self.assertEqual(estado(claves.verificar_operario, 1, "9173"), 401)

    def test_clave_incorrecta_o_vacia(self):
        self.assertEqual(estado(claves.verificar_operario, 1, "2581"), 401)
        self.assertEqual(estado(claves.verificar_operario, 1, ""), 401)
        self.assertEqual(estado(claves.verificar_operario, 1, None), 401)

    def test_sin_clave_asignada(self):
        self.assertEqual(estado(claves.verificar_operario, 2, "2580"), 403)

    def test_inactivo_o_inexistente(self):
        self.assertEqual(estado(claves.verificar_operario, 3, "2580"), 404)
        self.assertEqual(estado(claves.verificar_operario, 99, "2580"), 404)

    def test_fuera_de_su_area(self):
        self.assertEqual(estado(claves.verificar_operario, 1, "2580", "Recepción"), 403)

    def test_bloqueo_tras_varios_fallos(self):
        for _ in range(claves.MAX_FALLOS):
            self.assertEqual(estado(claves.verificar_operario, 1, "0000"), 401)
        # bloqueado: ni siquiera la clave correcta entra hasta que pase el tiempo
        self.assertEqual(estado(claves.verificar_operario, 1, "2580"), 429)
        # el bloqueo es por operario: los demás siguen trabajando
        OPERARIOS[2]["clave_hash"] = claves.generar_huella("9173")
        self.assertEqual(estado(claves.verificar_operario, 2, "9173"), 200)
        claves._fallos[1]["hasta"] = 0            # pasó el tiempo
        self.assertEqual(estado(claves.verificar_operario, 1, "2580"), 200)

    def test_un_acierto_reinicia_el_conteo(self):
        for _ in range(claves.MAX_FALLOS - 1):
            estado(claves.verificar_operario, 1, "0000")
        claves.verificar_operario(1, "2580")
        self.assertEqual(estado(claves.verificar_operario, 1, "0000"), 401)   # vuelve a contar desde cero
        self.assertEqual(estado(claves.verificar_operario, 1, "2580"), 200)

    def test_guardar_clave(self):
        claves.guardar_clave(2, "8462")
        self.assertTrue(claves.coincide("8462", OPERARIOS[2]["clave_hash"]))
        self.assertEqual(estado(claves.guardar_clave, 2, "1111"), 400)


class CamposNumericos(unittest.TestCase):
    class Peso(Modelo):
        cantidad: float
        unidades: int = 0

    def test_acepta_numeros(self):
        self.assertEqual(self.Peso.model_validate_json('{"cantidad": 12.5, "unidades": 3}').cantidad, 12.5)
        self.assertEqual(self.Peso.model_validate_json('{"cantidad": "7"}').cantidad, 7.0)

    def test_rechaza_letras(self):
        # (Pydantic en modo flexible sí convierte el JSON true en 1; desde la pantalla no se puede enviar.)
        for v in ('"12abc"', '"abc"', '"nan"', '"NaN"', '"inf"', '"-Infinity"', '""', "null", '"1,5"', '"5-3"'):
            with self.assertRaises(ValidationError, msg=v):
                self.Peso.model_validate_json('{"cantidad": %s}' % v)
        with self.assertRaises(ValidationError):
            self.Peso.model_validate_json('{"cantidad": 1, "unidades": "3.5"}')


if __name__ == "__main__":
    unittest.main(verbosity=2)
