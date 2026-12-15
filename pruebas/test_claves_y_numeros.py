"""
Unit tests (no database needed) for:
  - the operators' authorization PINs (backend/claves.py)
  - rejecting non-numeric text in numeric fields (backend/modelos.py)

Usage, from the project folder:
  backend/.venv/Scripts/python -m unittest pruebas/test_claves_y_numeros.py -v      (Windows)
  backend/.venv/bin/python -m unittest pruebas/test_claves_y_numeros.py -v          (Linux/macOS)
"""
import os
import sys
import types
import unittest

# backend/ on the path and a FAKE in-memory database (database.py connects to PostgreSQL on import)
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
    """HTTP status raised by fn (200 if it raises nothing)."""
    try:
        fn(*a, **k)
        return 200
    except HTTPException as e:
        return e.status_code


class PinHash(unittest.TestCase):
    def test_pin_is_not_in_the_hash(self):
        h = claves.generar_huella("2580")
        self.assertTrue(h.startswith("scrypt$"))
        partes = h.split("$")                               # scrypt$N$r$p$sal$hash
        self.assertEqual(len(partes), 6)
        self.assertEqual((len(partes[4]), len(partes[5])), (32, 64))   # only salt and hash, in hex

    def test_same_pin_gives_different_hashes_due_to_salt(self):
        self.assertNotEqual(claves.generar_huella("2580"), claves.generar_huella("2580"))

    def test_matches(self):
        h = claves.generar_huella("739154")
        self.assertTrue(claves.coincide("739154", h))
        self.assertFalse(claves.coincide("739155", h))
        self.assertFalse(claves.coincide("739154", "basura"))
        self.assertFalse(claves.coincide("739154", "md5$1$2$3$aa$bb"))


class PinFormat(unittest.TestCase):
    def test_accepts(self):
        for c in ("2580", "739154", "10293847", " 4826 "):
            self.assertEqual(estado(claves.validar_formato, c), 200, c)

    def test_rejects(self):
        for c in ("", None, "12a4", "12 34", "123", "123456789", "-1234", "1.234", "1111", "1234", "4321", "56789", "٣٤٥٦"):
            self.assertEqual(estado(claves.validar_formato, c), 400, repr(c))


class Verification(unittest.TestCase):
    def setUp(self):
        OPERARIOS.clear(); AREAS.clear(); claves._fallos.clear()
        OPERARIOS[1] = {"id": 1, "nombre": "Ana Rojas", "activo": True, "clave_hash": claves.generar_huella("2580")}
        OPERARIOS[2] = {"id": 2, "nombre": "Luis Pérez", "activo": True, "clave_hash": None}
        OPERARIOS[3] = {"id": 3, "nombre": "Inactive", "activo": False, "clave_hash": claves.generar_huella("2580")}
        AREAS.update({(1, "Laboratory"), (2, "Laboratory")})

    def test_correct_pin(self):
        self.assertEqual(claves.verificar_operario(1, "2580", "Laboratory"), {"id": 1, "nombre": "Ana Rojas"})

    def test_another_operators_pin_does_not_work(self):
        OPERARIOS[2]["clave_hash"] = claves.generar_huella("9173")
        self.assertEqual(estado(claves.verificar_operario, 1, "9173"), 401)

    def test_wrong_or_empty_pin(self):
        self.assertEqual(estado(claves.verificar_operario, 1, "2581"), 401)
        self.assertEqual(estado(claves.verificar_operario, 1, ""), 401)
        self.assertEqual(estado(claves.verificar_operario, 1, None), 401)

    def test_no_pin_assigned(self):
        self.assertEqual(estado(claves.verificar_operario, 2, "2580"), 403)

    def test_inactive_or_nonexistent(self):
        self.assertEqual(estado(claves.verificar_operario, 3, "2580"), 404)
        self.assertEqual(estado(claves.verificar_operario, 99, "2580"), 404)

    def test_outside_their_area(self):
        self.assertEqual(estado(claves.verificar_operario, 1, "2580", "Receiving"), 403)

    def test_lockout_after_several_failures(self):
        for _ in range(claves.MAX_FALLOS):
            self.assertEqual(estado(claves.verificar_operario, 1, "0000"), 401)
        # locked: not even the correct PIN gets in until the time has passed
        self.assertEqual(estado(claves.verificar_operario, 1, "2580"), 429)
        # the lockout is per operator: everyone else keeps working
        OPERARIOS[2]["clave_hash"] = claves.generar_huella("9173")
        self.assertEqual(estado(claves.verificar_operario, 2, "9173"), 200)
        claves._fallos[1]["hasta"] = 0            # time has passed
        self.assertEqual(estado(claves.verificar_operario, 1, "2580"), 200)

    def test_a_success_resets_the_count(self):
        for _ in range(claves.MAX_FALLOS - 1):
            estado(claves.verificar_operario, 1, "0000")
        claves.verificar_operario(1, "2580")
        self.assertEqual(estado(claves.verificar_operario, 1, "0000"), 401)   # counts from zero again
        self.assertEqual(estado(claves.verificar_operario, 1, "2580"), 200)

    def test_save_pin(self):
        claves.guardar_clave(2, "8462")
        self.assertTrue(claves.coincide("8462", OPERARIOS[2]["clave_hash"]))
        self.assertEqual(estado(claves.guardar_clave, 2, "1111"), 400)


class NumericFields(unittest.TestCase):
    class Peso(Modelo):
        cantidad: float
        unidades: int = 0

    def test_accepts_numbers(self):
        self.assertEqual(self.Peso.model_validate_json('{"cantidad": 12.5, "unidades": 3}').cantidad, 12.5)
        self.assertEqual(self.Peso.model_validate_json('{"cantidad": "7"}').cantidad, 7.0)

    def test_rejects_letters(self):
        # (Pydantic in lax mode does convert JSON true to 1; the screen cannot send it.)
        for v in ('"12abc"', '"abc"', '"nan"', '"NaN"', '"inf"', '"-Infinity"', '""', "null", '"1,5"', '"5-3"'):
            with self.assertRaises(ValidationError, msg=v):
                self.Peso.model_validate_json('{"cantidad": %s}' % v)
        with self.assertRaises(ValidationError):
            self.Peso.model_validate_json('{"cantidad": 1, "unidades": "3.5"}')


if __name__ == "__main__":
    unittest.main(verbosity=2)
