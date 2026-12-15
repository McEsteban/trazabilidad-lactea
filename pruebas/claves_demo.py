"""
TEST PINs for the scripts in pruebas/ and for loading the demo data.

Since every record is signed with the operator's PIN, the scripts that record things need to know it.
  asignar_claves(url)   gives each operator a test PIN (via the admin panel)
  firmar(cuerpo)        adds "clave" to request bodies that have operario_id but no clave
Test PINs are predictable on purpose: ONLY for test databases, never in the plant.
"""
import json
import os
import urllib.request

ADMIN = os.getenv("TRAZA_ADMIN_CLAVE", "admin-demo")


def pin(operario_id) -> str:
    """An operator's test PIN: 6 digits, not trivial (neither repeated nor sequential)."""
    return str(482000 + int(operario_id))


def firmar(cuerpo):
    if isinstance(cuerpo, dict) and isinstance(cuerpo.get("operario_id"), int) and "clave" not in cuerpo:
        return {**cuerpo, "clave": pin(cuerpo["operario_id"])}
    return cuerpo


def asignar_claves(url: str) -> int:
    """Assigns the test PIN to every operator. Returns how many."""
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
