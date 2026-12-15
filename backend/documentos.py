"""
Trazabilidad Láctea · Documentos de entrada y salida (viajes con chofer) y saldos por lote.
Lo comparten materia prima (proveedores) y agentes.
"""
from datetime import datetime
import re
from fastapi import HTTPException


def validar_temperatura(valor, nombre="La temperatura", minimo=-30.0, maximo=60.0):
    """Evita errores de digitación (por ejemplo 500 en lugar de 5.0). None = no se midió."""
    from fastapi import HTTPException
    if valor is not None and not (minimo <= valor <= maximo):
        raise HTTPException(status_code=400, detail=f"{nombre} ({valor:g} °C) está fuera de lo posible: debe estar entre {minimo:g} y {maximo:g} °C")


def a_hora(txt):
    """'07:30' -> time. Vacío -> None."""
    if not txt:
        return None
    try:
        return datetime.strptime(str(txt).strip()[:5], "%H:%M").time()
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Hora inválida: {txt} (use formato HH:MM)") from None


def insertar_movimiento(cur, tipo, operario_id, lineas, proveedor_id=None, agente_id=None, despacho_ref_id=None,
                        chofer=None, hora_llegada=None, hora_salida=None, temperatura_camion=None,
                        destino=None, observaciones=None):
    """Crea el documento y sus renglones (lote, producto, cantidad, unidad). Devuelve el id."""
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
    """Materia prima: (recibido, despachado, unidad, producto) de un lote; None si no existe."""
    cur.execute("SELECT cantidad, unidad, producto FROM recepcion_materia_prima WHERE lote_mp = %s;", (lote,))
    r = cur.fetchone()
    if not r:
        return None
    cur.execute("SELECT COALESCE(SUM(cantidad), 0) AS t FROM despachos_materia_prima WHERE lote_mp = %s;", (lote,))
    return float(r["cantidad"]), float(cur.fetchone()["t"]), r["unidad"], r["producto"]


def saldo_pt(cur, lote):
    """Producto terminado: unidades producidas, despachadas a agentes y devueltas; None si el lote no existe."""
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


def validar_lote(valor: str, nombre: str = "El lote") -> str:
    """Un lote solo lleva letras, números, punto y guion (nunca comillas, espacios ni símbolos de SQL)."""
    v = (valor or "").strip()
    if not _LOTE_OK.match(v):
        raise HTTPException(status_code=400, detail=f"{nombre} solo puede llevar letras, números, punto y guion (máximo 50).")
    return v
