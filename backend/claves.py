"""
Trazabilidad Láctea · Claves de autorización de los operarios (PIN)

Cada registro (análisis, recepción, despacho, hoja de producción) se firma con el PIN del operario que lo hace.
El backend lo verifica antes de guardar: así nadie puede registrar a nombre de otra persona eligiendo su
nombre en la lista.

  - La clave nunca se guarda: solo su huella scrypt con una sal aleatoria (módulo hashlib de Python).
  - La comparación es de tiempo constante (hmac.compare_digest).
  - Después de MAX_FALLOS intentos fallidos seguidos, ese operario queda bloqueado BLOQUEO_SEG segundos.
  - Se exige que el operario esté activo y asignado al área donde registra.
  - El administrador asigna o restablece la clave en Configuración; el operario puede cambiarla él mismo
    sabiendo la actual (POST /operarios/{id}/clave).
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
_N, _R, _P = 2 ** 14, 8, 1          # costo de scrypt (unos 50 ms por verificación)

_fallos: dict[int, dict] = {}
_candado = threading.Lock()


# ---------------------------------------------------------------- huella de la clave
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
    """Una clave válida tiene de 4 a 8 dígitos y no es trivial (1111, 1234, 4321...)."""
    c = (clave or "").strip()
    if not c.isdigit() or not (LARGO_MIN <= len(c) <= LARGO_MAX):
        raise HTTPException(status_code=400, detail=f"La clave debe tener de {LARGO_MIN} a {LARGO_MAX} números, sin letras ni espacios")
    pasos = {int(b) - int(a) for a, b in zip(c, c[1:])}
    if len(set(c)) == 1 or pasos in ({1}, {-1}):
        raise HTTPException(status_code=400, detail="Esa clave es muy fácil de adivinar (números repetidos o seguidos). Elija otra.")
    return c


# ---------------------------------------------------------------- bloqueo por intentos fallidos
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


# ---------------------------------------------------------------- verificación
def verificar_operario(operario_id: int, clave: Optional[str], area: Optional[str] = None) -> dict:
    """Comprueba que el operario existe, está activo, pertenece al área (si se indica) y que la clave es la suya.
    Devuelve {id, nombre}. Lanza 401/403/404/429 con un mensaje para mostrar en la pantalla."""
    hasta = _bloqueado_hasta(operario_id)
    if hasta > time.time():
        minutos = max(1, round((hasta - time.time()) / 60))
        raise HTTPException(status_code=429, detail=f"Demasiados intentos con una clave incorrecta. Espere {minutos} min o pida ayuda al administrador.")
    o = query("SELECT id, nombre, activo, clave_hash FROM operarios WHERE id = %s;", (operario_id,), fetch="one")
    if not o or not o["activo"]:
        raise HTTPException(status_code=404, detail="El operario no existe o está desactivado")
    if area and not query("SELECT 1 AS ok FROM operario_areas WHERE operario_id = %s AND area = %s;", (operario_id, area), fetch="one"):
        raise HTTPException(status_code=403, detail=f"{o['nombre']} no está asignado al área {area}")
    if not o["clave_hash"]:
        raise HTTPException(status_code=403, detail=f"{o['nombre']} todavía no tiene clave. Pídale al administrador que se la asigne en Configuración.")
    if not clave or not coincide(clave.strip(), o["clave_hash"]):
        _registrar_fallo(operario_id)
        raise HTTPException(status_code=401, detail=f"La clave no corresponde a {o['nombre']}")
    _limpiar_fallos(operario_id)
    return {"id": o["id"], "nombre": o["nombre"]}


def area_de_tipo(tipo: str) -> str:
    """Hoja de producción -> área a la que pertenece (Panadero cuelga de Producción, etc.)."""
    f = query("SELECT COALESCE(area, etiqueta) AS a FROM tipos_produccion WHERE etiqueta = %s;", (tipo,), fetch="one")
    return f["a"] if f else tipo


def guardar_clave(operario_id: int, clave: str):
    huella = generar_huella(validar_formato(clave))
    query("UPDATE operarios SET clave_hash = %s, clave_cambiada_en = now() WHERE id = %s;", (huella, operario_id), fetch="none")
    _limpiar_fallos(operario_id)
