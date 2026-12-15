"""
Dairy Traceability · Inbound and outbound documents (trips with a driver) and balances per lot.
Shared by raw material (suppliers) and agents.
"""
from datetime import datetime
import re
from fastapi import HTTPException


def validar_temperatura(valor, nombre="The temperature", minimo=-30.0, maximo=60.0):
    """Prevents typing errors (for example 500 instead of 5.0). None = not measured."""
    from fastapi import HTTPException
    if valor is not None and not (minimo <= valor <= maximo):
        raise HTTPException(status_code=400, detail=f"{nombre} ({valor:g} °C) is impossible: it must be between {minimo:g} and {maximo:g} °C")


def a_hora(txt):
    """'07:30' -> time. Empty -> None."""
    if not txt:
        return None
    try:
        return datetime.strptime(str(txt).strip()[:5], "%H:%M").time()
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid time: {txt} (use HH:MM format)") from None


def insertar_movimiento(cur, tipo, operario_id, lineas, proveedor_id=None, agente_id=None, despacho_ref_id=None,
                        chofer=None, hora_llegada=None, hora_salida=None, temperatura_camion=None,
                        destino=None, observaciones=None):
    """Creates the document and its rows (lot, product, quantity, unit). Returns the id."""
    hl, hs = a_hora(hora_llegada), a_hora(hora_salida)
    cur.execute(
        """INSERT INTO movimientos (tipo, proveedor_id, agente_id, despacho_ref_id, chofer, hora_llegada, hora_salida,
                                    temperatura_camion, destino, operario_id, observaciones)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id;""",
        (tipo, proveedor_id, agente_id, despacho_ref_id, (chofer or "").strip() or None, hl, hs,
         temperatura_camion, (destino or "").strip() or None, operario_id, (observaciones or "").strip() or None))
    mov_id = cur.fetchone()["id"]
    for l in lineas:
        cur.execute(
            "INSERT INTO movimiento_lineas (movimiento_id, lote, producto, cantidad, unidad) VALUES (%s,%s,%s,%s,%s);",
            (mov_id, l["lote"], l.get("producto"), l["cantidad"], l.get("unidad", "kg")))
    return mov_id


def saldo_mp(cur, lote):
    """Raw material: (received, dispatched, unit, product) of a lot; None if it does not exist."""
    cur.execute("SELECT cantidad, unidad, producto FROM recepcion_materia_prima WHERE lote_mp = %s;", (lote,))
    r = cur.fetchone()
    if not r:
        return None
    cur.execute("SELECT COALESCE(SUM(cantidad), 0) AS t FROM despachos_materia_prima WHERE lote_mp = %s;", (lote,))
    return float(r["cantidad"]), float(cur.fetchone()["t"]), r["unidad"], r["producto"]


def saldo_pt(cur, lote):
    """Finished product: units produced, dispatched to agents and returned; None if the lot does not exist."""
    cur.execute(
        """SELECT r.unidades_total AS producidas, c.producto, c.marca, c.presentacion
           FROM lotes_produccion l
           JOIN registros_produccion r ON r.lote_id = l.id
           LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id
           WHERE l.codigo_lote = %s;""", (lote,))
    r = cur.fetchone()
    if not r or r["producidas"] is None:
        return None
    cur.execute(
        """SELECT COALESCE(SUM(CASE WHEN m.tipo = 'despacho_agente'  THEN ml.cantidad END), 0) AS desp,
                  COALESCE(SUM(CASE WHEN m.tipo = 'recepcion_agente' THEN ml.cantidad END), 0) AS dev
           FROM movimiento_lineas ml JOIN movimientos m ON m.id = ml.movimiento_id
           WHERE ml.lote = %s AND m.tipo IN ('despacho_agente', 'recepcion_agente');""", (lote,))
    s = cur.fetchone()
    nombre = " · ".join(x.strip() for x in (r["producto"], r["marca"], r["presentacion"]) if x)
    return {"producidas": float(r["producidas"]), "despachadas": float(s["desp"]), "devueltas": float(s["dev"]),
            "saldo": float(r["producidas"]) - float(s["desp"]) + float(s["dev"]), "producto": nombre}


_LOTE_OK = re.compile(r"^[A-Za-z0-9._-]{1,50}$")


def validar_lote(valor: str, nombre: str = "The lot") -> str:
    """A lot only contains letters, digits, dot and hyphen (never quotes, spaces or SQL symbols)."""
    v = (valor or "").strip()
    if not _LOTE_OK.match(v):
        raise HTTPException(status_code=400, detail=f"{nombre} can only contain letters, digits, dot and hyphen (max 50).")
    return v
