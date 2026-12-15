"""
Dairy Traceability · AGENTS: dispatch of finished product and receipt of what comes back.
  Dispatch: the agent takes product (cannot take more than what is left of the lot).
  Receipt: the agent returns with what was not sold; sold = dispatched - returned.
"""
import logging
from fastapi import APIRouter, HTTPException
from modelos import Modelo
from typing import Optional
import psycopg2.extras
from database import query, get_conn
from documentos import insertar_movimiento, saldo_pt, validar_temperatura
from claves import verificar_operario

router = APIRouter(prefix="/agentes", tags=["Agentes"])


class NuevoAgente(Modelo):
    nombre: str


class LineaDespacho(Modelo):
    lote: str
    cantidad: float


class NuevoDespachoAgente(Modelo):
    agente_id: int
    operario_id: int
    clave: str = ""                               # operator PIN: it is checked and never stored
    chofer: str
    hora_llegada: Optional[str] = None
    hora_salida: Optional[str] = None
    temperatura_camion: Optional[float] = None
    observaciones: Optional[str] = None
    lineas: list[LineaDespacho]


class LineaRecepcion(Modelo):
    lote: str
    devuelta: float = 0


class NuevaRecepcionAgente(Modelo):
    despacho_id: int
    operario_id: int
    clave: str = ""                               # operator PIN: it is checked and never stored
    chofer: str
    hora_llegada: Optional[str] = None
    hora_salida: Optional[str] = None
    temperatura_camion: Optional[float] = None
    observaciones: Optional[str] = None
    lineas: list[LineaRecepcion]


@router.get("")
def listar_agentes():
    return query("SELECT id, nombre FROM agentes WHERE activo ORDER BY nombre;")


@router.post("", status_code=201)
def crear_agente(a: NuevoAgente):
    nombre = a.nombre.strip()
    if not nombre:
        raise HTTPException(status_code=400, detail="The agent's name is missing")
    if query("SELECT 1 AS ok FROM agentes WHERE lower(nombre) = lower(%s);", (nombre,), fetch="one"):
        raise HTTPException(status_code=409, detail="An agent with that name already exists")
    return query("INSERT INTO agentes (nombre) VALUES (%s) RETURNING id, nombre;", (nombre,), fetch="one")


@router.get("/producto-disponible")
def producto_disponible():
    """Finished product lots with a balance (units) to dispatch to an agent. A single query for all lots."""
    filas = query(
        """WITH recientes AS (
               SELECT l.codigo_lote, r.unidades_total AS producidas, r.fecha_elaboracion AS fecha_prod, c.producto, c.marca, c.presentacion
               FROM lotes_produccion l
               JOIN registros_produccion r ON r.lote_id = l.id
               LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id
               WHERE r.unidades_total > 0 ORDER BY r.fecha_registro DESC LIMIT 200
           ), mov AS (
               SELECT ml.lote,
                      COALESCE(SUM(CASE WHEN m.tipo = 'despacho_agente'  THEN ml.cantidad END), 0) AS desp,
                      COALESCE(SUM(CASE WHEN m.tipo = 'recepcion_agente' THEN ml.cantidad END), 0) AS dev
               FROM movimiento_lineas ml JOIN movimientos m ON m.id = ml.movimiento_id
               WHERE m.tipo IN ('despacho_agente', 'recepcion_agente')
                 AND ml.lote IN (SELECT codigo_lote FROM recientes)
               GROUP BY ml.lote
           )
           SELECT r.codigo_lote, r.producidas, r.fecha_prod, r.producto, r.marca, r.presentacion,
                  r.producidas - COALESCE(m.desp, 0) + COALESCE(m.dev, 0) AS saldo
           FROM recientes r LEFT JOIN mov m ON m.lote = r.codigo_lote
           ORDER BY r.fecha_prod, r.codigo_lote;""")  # FIFO: oldest first
    salida = []
    for f in filas:
        if f["saldo"] > 0:
            nombre = " · ".join(x.strip() for x in (f["producto"], f["marca"], f["presentacion"]) if x)
            salida.append({"lote": f["codigo_lote"], "producto": nombre, "fecha_produccion": f["fecha_prod"], "producidas": float(f["producidas"]), "saldo": float(f["saldo"])})
    return salida


@router.post("/despachos", status_code=201)
def despachar_a_agente(d: NuevoDespachoAgente):
    verificar_operario(d.operario_id, d.clave, "Receiving")
    if not d.chofer.strip():
        raise HTTPException(status_code=400, detail="Enter the driver's name")
    validar_temperatura(d.temperatura_camion, "The truck temperature")
    lineas = [l for l in d.lineas if l.cantidad > 0]
    if not lineas:
        raise HTTPException(status_code=400, detail="Choose at least one lot and the quantity going out")
    if len({l.lote for l in lineas}) != len(lineas):
        raise HTTPException(status_code=400, detail="A lot appears twice; combine the quantities")
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT pg_advisory_xact_lock(hashtext('agentes-pt'));")
                cur.execute("SELECT id FROM agentes WHERE id = %s;", (d.agente_id,))
                if not cur.fetchone():
                    raise HTTPException(status_code=404, detail="Agent not found")
                registro = []
                for l in lineas:
                    s = saldo_pt(cur, l.lote)
                    if s is None:
                        raise HTTPException(status_code=404, detail=f"Lot {l.lote} is not recorded in production")
                    if l.cantidad > s["saldo"] + 1e-9:
                        raise HTTPException(status_code=409, detail=f"Cannot dispatch {l.cantidad:g} units of lot {l.lote}: "
                                            f"only {s['saldo']:g} left (produced {s['producidas']:g}).")
                    registro.append({"lote": l.lote, "producto": s["producto"], "cantidad": l.cantidad, "unidad": "units"})
                mov_id = insertar_movimiento(
                    cur, "despacho_agente", d.operario_id, registro, agente_id=d.agente_id, chofer=d.chofer,
                    hora_llegada=d.hora_llegada, hora_salida=d.hora_salida, temperatura_camion=d.temperatura_camion,
                    observaciones=d.observaciones)
    except HTTPException:
        raise
    except Exception as e:
        logging.getLogger("trazabilidad").exception("agentes.py"); raise HTTPException(status_code=400, detail="The dispatch could not be recorded. Try again; if it keeps failing, tell the administrator.") from e
    return {"movimiento_id": mov_id, "lineas": registro}


@router.get("/{agente_id}/despachos-abiertos")
def despachos_abiertos(agente_id: int):
    """Agent dispatches that do not have their receipt yet (what was taken and has not been settled)."""
    despachos = query(
        """SELECT d.id, d.fecha_registro, d.chofer FROM movimientos d
           WHERE d.tipo = 'despacho_agente' AND d.agente_id = %s
             AND NOT EXISTS (SELECT 1 FROM movimientos r WHERE r.tipo = 'recepcion_agente' AND r.despacho_ref_id = d.id)
           ORDER BY d.fecha_registro DESC;""", (agente_id,))
    for d in despachos:
        d["lineas"] = query("SELECT lote, producto, cantidad, unidad FROM movimiento_lineas WHERE movimiento_id = %s ORDER BY id;", (d["id"],))
    return despachos


@router.post("/recepciones", status_code=201)
def recibir_de_agente(r: NuevaRecepcionAgente):
    verificar_operario(r.operario_id, r.clave, "Receiving")
    if not r.chofer.strip():
        raise HTTPException(status_code=400, detail="Enter the driver's name")
    validar_temperatura(r.temperatura_camion, "The truck temperature")
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT pg_advisory_xact_lock(hashtext('agentes-pt'));")
                cur.execute("SELECT id, agente_id FROM movimientos WHERE id = %s AND tipo = 'despacho_agente';", (r.despacho_id,))
                desp = cur.fetchone()
                if not desp:
                    raise HTTPException(status_code=404, detail="Dispatch not found")
                cur.execute("SELECT 1 FROM movimientos WHERE tipo = 'recepcion_agente' AND despacho_ref_id = %s;", (r.despacho_id,))
                if cur.fetchone():
                    raise HTTPException(status_code=409, detail="That dispatch was already received")
                cur.execute("SELECT lote, producto, cantidad, unidad FROM movimiento_lineas WHERE movimiento_id = %s ORDER BY id;", (r.despacho_id,))
                despachadas = {l["lote"]: l for l in cur.fetchall()}
                devueltas = {l.lote: l.devuelta for l in r.lineas}
                for lote, dev in devueltas.items():
                    if lote not in despachadas:
                        raise HTTPException(status_code=400, detail=f"Lot {lote} was not in that dispatch")
                    if dev < 0 or dev > float(despachadas[lote]["cantidad"]) + 1e-9:
                        raise HTTPException(status_code=409, detail=f"{float(despachadas[lote]['cantidad']):g} of lot {lote} went out; "
                                            f"{dev:g} cannot come back.")
                registro, resumen = [], []
                for lote, l in despachadas.items():
                    dev = float(devueltas.get(lote, 0))
                    registro.append({"lote": lote, "producto": l["producto"], "cantidad": dev, "unidad": l["unidad"]})
                    resumen.append({"lote": lote, "producto": l["producto"], "despachado": float(l["cantidad"]), "devuelto": dev,
                                    "vendido": float(l["cantidad"]) - dev, "unidad": l["unidad"]})
                mov_id = insertar_movimiento(
                    cur, "recepcion_agente", r.operario_id, registro, agente_id=desp["agente_id"], despacho_ref_id=r.despacho_id,
                    chofer=r.chofer, hora_llegada=r.hora_llegada, hora_salida=r.hora_salida,
                    temperatura_camion=r.temperatura_camion, observaciones=r.observaciones)
    except HTTPException:
        raise
    except Exception as e:
        logging.getLogger("trazabilidad").exception("agentes.py"); raise HTTPException(status_code=400, detail="The receipt could not be recorded. Try again; if it keeps failing, tell the administrator.") from e
    return {"movimiento_id": mov_id, "resumen": resumen, "vendido_total": sum(x["vendido"] for x in resumen)}


@router.get("/resumen")
def resumen_agentes():
    """Per agent: dispatched, returned and sold (only dispatches already received)."""
    return query(
        """SELECT a.id AS agente_id, a.nombre AS agente,
                  COUNT(DISTINCT d.id) AS despachos,
                  COALESCE(SUM(dl.cantidad), 0) AS despachado,
                  COALESCE(SUM(dev.cantidad), 0) AS devuelto,
                  COALESCE(SUM(dl.cantidad), 0) - COALESCE(SUM(dev.cantidad), 0) AS vendido
           FROM agentes a
           JOIN movimientos d ON d.agente_id = a.id AND d.tipo = 'despacho_agente'
           JOIN movimiento_lineas dl ON dl.movimiento_id = d.id
           JOIN movimientos r ON r.tipo = 'recepcion_agente' AND r.despacho_ref_id = d.id
           LEFT JOIN LATERAL (SELECT SUM(rl.cantidad) AS cantidad FROM movimiento_lineas rl
                               WHERE rl.movimiento_id = r.id AND rl.lote = dl.lote) dev ON TRUE
           GROUP BY a.id, a.nombre ORDER BY a.nombre;""")
