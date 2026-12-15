"""
Claves (PIN) de PRUEBA para los scripts de pruebas/ y la carga de datos de demostración.

Desde que cada registro se firma con la clave del operario, los scripts que registran cosas necesitan conocerla.
  asignar_claves(url)   le pone a cada operario una clave de prueba (vía el panel de administración)
  firmar(cuerpo)        agrega "clave" a los cuerpos que traen operario_id y no traen clave
Las claves de prueba son predecibles a propósito: SOLO para bases de prueba, nunca en planta.
"""
import json
import os
import urllib.request

ADMIN = os.getenv("TRAZA_ADMIN_CLAVE", "admin-demo")


def pin(operario_id) -> str:
    """Clave de prueba de un operario: 6 dígitos, no trivial (ni repetida ni seguida)."""
    return str(482000 + int(operario_id))


def firmar(cuerpo):
    if isinstance(cuerpo, dict) and isinstance(cuerpo.get("operario_id"), int) and "clave" not in cuerpo:
        return {**cuerpo, "clave": pin(cuerpo["operario_id"])}
    return cuerpo


def asignar_claves(url: str) -> int:
    """Asigna la clave de prueba a todos los operarios. Devuelve cuántos."""
    def admin(metodo, ruta, cuerpo=None):
        rq = urllib.request.Request(url.rstrip("/") + "/admin" + ruta, method=metodo,
                                    data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                    headers={"Content-Type": "application/json", "X-Admin-Clave": ADMIN})
        with urllib.request.urlopen(rq, timeout=30) as r:
            return json.loads(r.read() or b"null")
    ops = admin("GET", "/operarios")
    for o in ops:
        admin("PUT", f"/operarios/{o['id']}/clave", {"clave": pin(o["id"])})
    return len(ops)
