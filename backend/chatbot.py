"""
Dairy Traceability · Inventory ASSISTANT (read-only, no external services).
Understands short questions in English (Spanish also works) and answers with what is stored in the database:
  how many units there are (of a product or a lot) · which lots are the oldest · what was produced / dispatched / returned
  today, yesterday or on a date · what happened to a lot · how much the agents have dispatched and returned.
It never writes to the database or builds SQL from the person's text: it only recognizes words and calls fixed queries.
"""
import re, unicodedata
from datetime import timedelta, date
from fastapi import APIRouter
from modelos import Modelo
from database import query
from produccion import hoy
from inventario import diario, trazabilidad

router = APIRouter(prefix="/chatbot", tags=["Assistant"])


class Pregunta(Modelo):
    texto: str


def _n(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _fecha(t: str):
    if "anteayer" in t or "day before yesterday" in t:
        return hoy() - timedelta(days=2)
    if "ayer" in t or "yesterday" in t:
        return hoy() - timedelta(days=1)
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", t)
    if m:
        d, mo, a = int(m[1]), int(m[2]), int(m[3])
        try:
            return date(a + 2000 if a < 100 else a, mo, d)
        except ValueError:
            return None
    return hoy()


STOP = set(("cuanto cuantos cuantas hay de del la el los las que en un una queda quedan tengo tenemos hoy ayer unidades unidad saldo stock inventario producto lote lotes mas viejo viejos nuevo nuevos antiguo antiguos y por para se es son esta estan fue fueron cual cuales dame dime muestrame ver "
            "how many much is are there of the a an in on at left do we have today yesterday units unit balance stock inventory "
            "product products lot lots oldest older old newest new and for which what show me give tell was were").split())


RAICES = ("despach", "devol", "produc", "produj", "vend", "agent", "viej", "antig", "orden", "fifo", "primer", "quedan", "queda", "cuant", "hubo", "salio", "salid", "entr", "regres",
          "dispatch", "ship", "return", "sold", "sell", "sale", "agent", "first", "went", "came")


def _producto(t: str, filas):
    """Rows whose product name contains every useful word of the question."""
    pal = [p for p in re.findall(r"[a-z0-9]+", t) if p not in STOP and len(p) > 2 and not p.isdigit() and not p.startswith(RAICES)]
    if not pal:
        return [], []
    hit = [f for f in filas if all(p in _n(f["producto"] or "") for p in pal)]
    return hit, pal


def _u(x):
    return f"{x:,.0f}"


def responder(texto: str):
    t = _n(texto)
    if not t.strip():
        return {"respuesta": "Type a question, for example: “how many units of mozzarella are there?”", "filas": []}

    # 1) a specific lot (10 digits or similar)
    m = re.search(r"\b(\d{9,12})\b", t)
    if m:
        try:
            r = trazabilidad(m[1])
        except Exception:
            return {"respuesta": f"I could not find lot {m[1]}.", "filas": []}
        s, l = r["resumen"], r["lote"]
        return {"respuesta": f"Lot {m[1]} ({l['producto'] or l['proceso']}): produced {_u(s['producido'])}, dispatched {_u(s['despachado'])}, "
                             f"returned {_u(s['devuelto'])}, sold {_u(s['vendido'])}. Current balance: {_u(s['saldo'])} units.",
                "filas": [{"fecha": x["fecha_registro"], "movimiento": "Dispatch" if x["tipo"] == "despacho_agente" else "Return",
                           "agente": x["agente"], "cantidad": float(x["cantidad"])} for x in r["movimientos"]]}

    f = _fecha(t)
    filas = diario(f)

    # 2) agents
    if "agent" in t or "vendido" in t or "vendio" in t or "vendieron" in t or re.search(r"\b(sold|sales|sell)\b", t):
        ag = query("""SELECT a.nombre, COALESCE(SUM(CASE WHEN m.tipo='despacho_agente' THEN ml.cantidad END),0) AS desp,
                             COALESCE(SUM(CASE WHEN m.tipo='recepcion_agente' THEN ml.cantidad END),0) AS dev
                      FROM agentes a JOIN movimientos m ON m.agente_id = a.id AND m.tipo IN ('despacho_agente','recepcion_agente')
                      JOIN movimiento_lineas ml ON ml.movimiento_id = m.id
                      WHERE m.fecha_registro::date = %s GROUP BY a.nombre ORDER BY a.nombre;""", (f,))
        if not ag:
            return {"respuesta": f"There were no agent dispatches or returns on {f:%b %d, %Y}.", "filas": []}
        return {"respuesta": f"Agents on {f:%b %d, %Y}: " + "; ".join(f"{a['nombre']} dispatched {_u(float(a['desp']))} and returned {_u(float(a['dev']))}" for a in ag) + ".",
                "filas": [{"agente": a["nombre"], "despachado": float(a["desp"]), "devuelto": float(a["dev"])} for a in ag]}

    sel, pal = _producto(t, filas)
    if pal and not sel:
        return {"respuesta": f"I found no product matching “{' '.join(pal)}” in the inventory for {f:%b %d, %Y}.", "filas": []}
    if sel:
        filas = sel
    de = f" of {' '.join(pal)}" if pal else ""

    # 3) oldest / FIFO
    if any(w in t for w in ("viejo", "antiguo", "fifo", "primero", "orden")) or re.search(r"\b(old|oldest|older|first)\b", t):
        v = [x for x in filas if x["saldo_final"] > 0]
        if not v:
            return {"respuesta": f"There are no lots with a balance{de}.", "filas": []}
        p = v[0]
        return {"respuesta": f"From oldest to newest (the top one goes out first). The oldest is {p['lote']} ({p['producto']}), produced on "
                             f"{p['fecha_produccion']:%b %d, %Y}, with {_u(p['saldo_final'])} units.", "filas": v}

    # 4) the day's movements
    claves = ((r"despach|salio|salieron|dispatch|shipped|went out", "despachado", "Dispatched"), (r"devol|regres|return", "devuelto", "Returned"),
              (r"produj|produced", "producido", "Produced"))
    for raiz, campo, titulo in claves:
        if re.search(raiz, t):
            v = [x for x in filas if x[campo] > 0]
            tot = sum(x[campo] for x in v)
            return {"respuesta": f"{titulo}{de} on {f:%b %d, %Y}: {_u(tot)} units in {len(v)} lot(s).", "filas": v}

    # 5) how much there is (default)
    v = [x for x in filas if x["saldo_final"] > 0]
    tot = sum(x["saldo_final"] for x in v)
    cuando = "today" if f == hoy() else f"at the close of {f:%b %d, %Y}"
    return {"respuesta": f"There are {_u(tot)} units{de} {cuando}, spread over {len(v)} lot(s).", "filas": v}


@router.post("")
def preguntar(p: Pregunta):
    return responder(p.texto[:300])
