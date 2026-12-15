"""
Trazabilidad Láctea · ASISTENTE de inventario (solo lectura, sin servicios externos).
Entiende preguntas cortas en español y las contesta con lo que está guardado en la base de datos:
  cuántas unidades hay (de un producto o de un lote) · qué lotes son los más viejos · qué se produjo / despachó / devolvió
  hoy, ayer o en una fecha · qué pasó con un lote · cuánto llevan despachado y devuelto los agentes.
Nunca escribe en la base ni arma SQL con el texto de la persona: solo reconoce palabras y llama a consultas fijas.
"""
import re, unicodedata
from datetime import timedelta, date
from fastapi import APIRouter
from modelos import Modelo
from database import query
from produccion import hoy
from inventario import diario, trazabilidad

router = APIRouter(prefix="/chatbot", tags=["Asistente"])


class Pregunta(Modelo):
    texto: str


def _n(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _fecha(t: str):
    if "anteayer" in t:
        return hoy() - timedelta(days=2)
    if "ayer" in t:
        return hoy() - timedelta(days=1)
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", t)
    if m:
        d, mo, a = int(m[1]), int(m[2]), int(m[3])
        try:
            return date(a + 2000 if a < 100 else a, mo, d)
        except ValueError:
            return None
    return hoy()


STOP = set("cuanto cuantos cuantas hay de del la el los las que en un una queda quedan tengo tenemos hoy ayer unidades unidad saldo stock inventario producto lote lotes mas viejo viejos nuevo nuevos antiguo antiguos y por para se es son esta estan fue fueron cual cuales dame dime muestrame ver".split())


RAICES = ("despach", "devol", "produc", "produj", "vend", "agent", "viej", "antig", "orden", "fifo", "primer", "quedan", "queda", "cuant", "hubo", "salio", "salid", "entr", "regres")


def _producto(t: str, filas):
    """Filas cuyo nombre de producto contiene todas las palabras útiles de la pregunta."""
    pal = [p for p in re.findall(r"[a-z0-9]+", t) if p not in STOP and len(p) > 2 and not p.isdigit() and not p.startswith(RAICES)]
    if not pal:
        return [], []
    hit = [f for f in filas if all(p in _n(f["producto"] or "") for p in pal)]
    return hit, pal


def _u(x):
    return f"{x:,.0f}".replace(",", " ")


def responder(texto: str):
    t = _n(texto)
    if not t.strip():
        return {"respuesta": "Escriba una pregunta, por ejemplo: «¿cuántas unidades hay de mozzarella?»", "filas": []}

    # 1) un lote concreto (10 dígitos o similar)
    m = re.search(r"\b(\d{9,12})\b", t)
    if m:
        try:
            r = trazabilidad(m[1])
        except Exception:
            return {"respuesta": f"No encontré el lote {m[1]}.", "filas": []}
        s, l = r["resumen"], r["lote"]
        return {"respuesta": f"Lote {m[1]} ({l['producto'] or l['proceso']}): producido {_u(s['producido'])}, despachado {_u(s['despachado'])}, "
                             f"devuelto {_u(s['devuelto'])}, vendido {_u(s['vendido'])}. Saldo actual: {_u(s['saldo'])} unidades.",
                "filas": [{"fecha": x["fecha_registro"], "movimiento": "Despacho" if x["tipo"] == "despacho_agente" else "Devolución",
                           "agente": x["agente"], "cantidad": float(x["cantidad"])} for x in r["movimientos"]]}

    f = _fecha(t)
    filas = diario(f)

    # 2) agentes
    if "agente" in t or "vendido" in t or "vendio" in t or "vendieron" in t:
        ag = query("""SELECT a.nombre, COALESCE(SUM(CASE WHEN m.tipo='despacho_agente' THEN ml.cantidad END),0) AS desp,
                             COALESCE(SUM(CASE WHEN m.tipo='recepcion_agente' THEN ml.cantidad END),0) AS dev
                      FROM agentes a JOIN movimientos m ON m.agente_id = a.id AND m.tipo IN ('despacho_agente','recepcion_agente')
                      JOIN movimiento_lineas ml ON ml.movimiento_id = m.id
                      WHERE m.fecha_registro::date = %s GROUP BY a.nombre ORDER BY a.nombre;""", (f,))
        if not ag:
            return {"respuesta": f"El {f:%d/%m/%Y} no hubo despachos ni devoluciones de agentes.", "filas": []}
        return {"respuesta": f"Agentes el {f:%d/%m/%Y}: " + "; ".join(f"{a['nombre']} despachó {_u(float(a['desp']))} y devolvió {_u(float(a['dev']))}" for a in ag) + ".",
                "filas": [{"agente": a["nombre"], "despachado": float(a["desp"]), "devuelto": float(a["dev"])} for a in ag]}

    sel, pal = _producto(t, filas)
    if pal and not sel:
        return {"respuesta": f"No encontré producto con «{' '.join(pal)}» en el inventario de {f:%d/%m/%Y}.", "filas": []}
    if sel:
        filas = sel
    de = f" de {' '.join(pal)}" if pal else ""

    # 3) más viejos / FIFO
    if any(w in t for w in ("viejo", "antiguo", "fifo", "primero", "orden")):
        v = [x for x in filas if x["saldo_final"] > 0]
        if not v:
            return {"respuesta": f"No hay lotes con saldo{de}.", "filas": []}
        p = v[0]
        return {"respuesta": f"Del más viejo al más nuevo (sale primero el de arriba). El más viejo es {p['lote']} ({p['producto']}), producido el "
                             f"{p['fecha_produccion']:%d/%m/%Y}, con {_u(p['saldo_final'])} unidades.", "filas": v}

    # 4) movimientos del día
    claves = ((r"despach|salio|salieron", "despachado", "Lo despachado"), (r"devol|regres", "devuelto", "Lo devuelto"), ("produj", "producido", "Lo producido"))
    for raiz, campo, titulo in claves:
        if re.search(raiz, t):
            v = [x for x in filas if x[campo] > 0]
            tot = sum(x[campo] for x in v)
            return {"respuesta": f"{titulo}{de} el {f:%d/%m/%Y}: {_u(tot)} unidades en {len(v)} lote(s).", "filas": v}

    # 5) cuánto hay (por defecto)
    v = [x for x in filas if x["saldo_final"] > 0]
    tot = sum(x["saldo_final"] for x in v)
    cuando = "hoy" if f == hoy() else f"al cierre del {f:%d/%m/%Y}"
    return {"respuesta": f"Hay {_u(tot)} unidades{de} {cuando}, repartidas en {len(v)} lote(s).", "filas": v}


@router.post("")
def preguntar(p: Pregunta):
    return responder(p.texto[:300])
