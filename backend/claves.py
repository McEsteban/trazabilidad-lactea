"""
Dairy Traceability · Operator authorization PINs

Every record (analysis, receipt, dispatch, production sheet) is signed with the PIN of the operator who makes it.
The backend checks it before saving: that way nobody can record on someone else's behalf by picking their
name from the list.

  - The PIN is never stored: only its scrypt hash with a random salt (Python's hashlib module).
  - The comparison is constant-time (hmac.compare_digest).
  - After MAX_FALLOS failed attempts in a row, that operator is locked for BLOQUEO_SEG seconds.
  - The operator must be active and assigned to the area where they record.
  - The administrator assigns or resets the PIN in Settings; operators can change it themselves
    if they know the current one (POST /operarios/{id}/clave).
"""
import hashlib
import hmac
import os
import secrets
import threading
import time
from typing import Optional

from fastapi import HTTPException

from database import query

LARGO_MIN, LARGO_MAX = 4, 8
MAX_FALLOS = int(os.getenv("TRAZA_PIN_MAX_FALLOS", "5"))
BLOQUEO_SEG = int(os.getenv("TRAZA_PIN_BLOQUEO_SEG", "300"))
_N, _R, _P = 2 ** 14, 8, 1          # scrypt cost (about 50 ms per check)

_fallos: dict[int, dict] = {}
_candado = threading.Lock()


# ---------------------------------------------------------------- PIN hash
def generar_huella(clave: str) -> str:
    sal = secrets.token_bytes(16)
    h = hashlib.scrypt(clave.encode(), salt=sal, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${sal.hex()}${h.hex()}"


def coincide(clave: str, huella: str) -> bool:
    try:
        alg, n, r, p, sal, h = huella.split("$")
        if alg != "scrypt":
            return False
        calc = hashlib.scrypt(clave.encode(), salt=bytes.fromhex(sal), n=int(n), r=int(r), p=int(p), dklen=len(h) // 2)
        return hmac.compare_digest(calc.hex(), h)
    except (ValueError, TypeError):
        return False


def validar_formato(clave: Optional[str]) -> str:
    """A valid PIN has 4 to 8 digits and is not trivial (1111, 1234, 4321...)."""
    c = (clave or "").strip()
    if not c.isdigit() or not (LARGO_MIN <= len(c) <= LARGO_MAX):
        raise HTTPException(status_code=400, detail=f"The PIN must have {LARGO_MIN} to {LARGO_MAX} digits, with no letters or spaces")
    pasos = {int(b) - int(a) for a, b in zip(c, c[1:])}
    if len(set(c)) == 1 or pasos in ({1}, {-1}):
        raise HTTPException(status_code=400, detail="That PIN is too easy to guess (repeated or sequential digits). Choose another one.")
    return c


# ---------------------------------------------------------------- lockout after failed attempts
def _bloqueado_hasta(operario_id: int) -> float:
    with _candado:
        f = _fallos.get(operario_id)
        return f["hasta"] if f else 0.0


def _registrar_fallo(operario_id: int):
    with _candado:
        f = _fallos.setdefault(operario_id, {"n": 0, "hasta": 0.0})
        f["n"] += 1
        if f["n"] >= MAX_FALLOS:
            f["n"], f["hasta"] = 0, time.time() + BLOQUEO_SEG


def _limpiar_fallos(operario_id: int):
    with _candado:
        _fallos.pop(operario_id, None)


# ---------------------------------------------------------------- verification
def verificar_operario(operario_id: int, clave: Optional[str], area: Optional[str] = None) -> dict:
    """Checks that the operator exists, is active, belongs to the area (if given) and that the PIN is theirs.
    Returns {id, nombre}. Raises 401/403/404/429 with a message to show on screen."""
    hasta = _bloqueado_hasta(operario_id)
    if hasta > time.time():
        minutos = max(1, round((hasta - time.time()) / 60))
        raise HTTPException(status_code=429, detail=f"Too many attempts with a wrong PIN. Wait {minutos} min or ask the administrator for help.")
    o = query("SELECT id, nombre, activo, clave_hash FROM operarios WHERE id = %s;", (operario_id,), fetch="one")
    if not o or not o["activo"]:
        raise HTTPException(status_code=404, detail="The operator does not exist or is deactivated")
    if area and not query("SELECT 1 AS ok FROM operario_areas WHERE operario_id = %s AND area = %s;", (operario_id, area), fetch="one"):
        raise HTTPException(status_code=403, detail=f"{o['nombre']} is not assigned to the {area} area")
    if not o["clave_hash"]:
        raise HTTPException(status_code=403, detail=f"{o['nombre']} does not have a PIN yet. Ask the administrator to assign one in Settings.")
    if not clave or not coincide(clave.strip(), o["clave_hash"]):
        _registrar_fallo(operario_id)
        raise HTTPException(status_code=401, detail=f"The PIN does not match {o['nombre']}")
    _limpiar_fallos(operario_id)
    return {"id": o["id"], "nombre": o["nombre"]}


def area_de_tipo(tipo: str) -> str:
    """Production sheet -> the area it belongs to (Bakery cheese hangs from Production, etc.)."""
    f = query("SELECT COALESCE(area, etiqueta) AS a FROM tipos_produccion WHERE etiqueta = %s;", (tipo,), fetch="one")
    return f["a"] if f else tipo


def guardar_clave(operario_id: int, clave: str):
    huella = generar_huella(validar_formato(clave))
    query("UPDATE operarios SET clave_hash = %s, clave_cambiada_en = now() WHERE id = %s;", (huella, operario_id), fetch="none")
    _limpiar_fallos(operario_id)
