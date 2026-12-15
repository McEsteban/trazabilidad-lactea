"""
Dairy Traceability · Digital PRODUCTION forms (the plant's paper sheets)

  F-FRA  Portioning                      -> units, trimmings (leftover) and LOSS
  F-EMP  Packaging and processing        -> product = units x weight and LEFTOVER (used by Packaging and Mozzarella)
  F-ANA  Analog production               -> ingredients and process (kettle, times, temperature)
  F-PAN  Bakery cheese production        -> ingredients and process
  F-AHU  Smoked cheese production        -> raw materials and quantity produced
  F-DES-E  Product into dehydration      -> cheeses (lot, product, supplier) and salt; generates the lot
  F-DES-S  Dehydrated product out        -> net weights of the lot that went in; calculates the drying loss

One record = one product / one lot. The lot and its expiry are generated with the rules in produccion.py;
the trimmings lot uses variant 99 of the coding catalog ("Trimmings"), as on the real forms.
The dehydration output sheet does NOT create a new lot: it uses the input lot.
"""
import logging
from datetime import date, datetime, timedelta
from fastapi import APIRouter, HTTPException
from modelos import Modelo
from typing import Optional
import psycopg2.extras
from database import query, get_conn
from produccion import hoy, prefijo_lote, kg_por_unidad
from claves import verificar_operario, area_de_tipo
from documentos import validar_lote

router = APIRouter(prefix="/prod", tags=["Production · forms"])

FORMULARIOS = {
    "F-FRA": "Portioning",
    "F-EMP": "Cheese packaging and processing",
    "F-ANA": "Analog production",
    "F-PAN": "Bakery cheese production",
    "F-AHU": "Smoked cheese production",
    "F-DES-E": "Product into dehydration",
    "F-DES-S": "Dehydrated product out",
    "F-PAS": "Pasteurization",
}
ELABORACION = ("F-ANA", "F-PAN", "F-AHU", "F-PAS")     # ingredients -> quantity produced
TOLERANCIA_KG = 0.05          # smaller differences are treated as scale rounding


class Linea(Modelo):
    tipo: Optional[str] = None            # raw material name, material type, additive
    lote: Optional[str] = None
    dimensiones: Optional[str] = None
    detalle: Optional[str] = None         # cheese supplier, etc.
    cantidad_kg: Optional[float] = None
    unidades: Optional[int] = None
    unidades_desechadas: Optional[int] = None


class NuevoRegistro(Modelo):
    tipo: str                             # Portioning, Mozzarella, Bakery cheese... (defines the sheet used)
    catalogo_id: Optional[int] = None     # not used in the dehydration output (uses the input lot)
    operario_id: int
    clave: str = ""                               # operator PIN: it is checked and never stored
    fecha_elaboracion: Optional[date] = None
    revisado_por: Optional[str] = None
    materias_primas: list[Linea] = []
    recortes: list[Linea] = []
    aditivos: list[Linea] = []
    producto_terminado: list[Linea] = []
    materiales: list[Linea] = []
    equipo: dict[str, str] = {}
    responsables: dict[str, str] = {}
    proceso: dict[str, str] = {}          # kettle, times, temperature, molds, bin...
    hora_inicio: Optional[str] = None
    hora_final: Optional[str] = None
    observaciones: Optional[str] = None
    unidades_total: Optional[int] = None
    lote_origen: Optional[str] = None     # dehydration output: the lot that went in
    tanda: Optional[int] = None           # 1 to 5, chosen by the operator (last digit of the lot)
    lote_manual: Optional[str] = None     # types with no catalog code (Classic Analog): lot typed in by the operator


def resolver_tipo(tipo: str):
    """tipo -> (form, process code). Mozzarella and Packaging share the F-EMP sheet."""
    t = query("SELECT etiqueta, proceso_codigo, formulario FROM tipos_produccion WHERE etiqueta = %s;", (tipo,), fetch="one")
    if not t:
        raise HTTPException(status_code=404, detail=f"Production type '{tipo}' does not exist")
    if t["formulario"] not in FORMULARIOS:
        raise HTTPException(status_code=400, detail=f"The {tipo} form is not digitized yet")
    return t["formulario"], t["proceso_codigo"]


def suma(lineas, campo="cantidad_kg"):
    return round(sum((getattr(l, campo) or 0) for l in lineas), 3)


def entrada_deshidratado(lote_origen: str):
    """Data from the input sheet (F-DES-E) of the given lot; 404 if it does not exist."""
    e = query(
        """SELECT l.id AS lote_id, l.catalogo_id, l.fecha_vencimiento, r.mp_total_kg, r.proceso, r.fecha_elaboracion,
                  c.producto, c.presentacion
           FROM registros_produccion r
           JOIN lotes_produccion l ON l.id = r.lote_id
           LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id
           WHERE r.formulario = 'F-DES-E' AND l.codigo_lote = %s;""", (lote_origen,), fetch="one")
    if not e:
        raise HTTPException(status_code=404, detail=f"Lot {lote_origen} has no dehydration input recorded")
    return e


def calcular(formulario, kg_u, r: NuevoRegistro, mp_origen=None):
    """Totals and mass balance of the form (same keys for every sheet)."""
    mp = suma(r.materias_primas)
    rec = suma(r.recortes)
    unidades = r.unidades_total
    sobrante = merma = None
    if formulario == "F-FRA":
        pt = suma(r.producto_terminado)
        if unidades is None:
            u_lineas = suma(r.producto_terminado, "unidades")
            unidades = int(u_lineas) if u_lineas else (round(pt / kg_u) if kg_u else None)
        sobrante = rec                                    # leftover: trimmings
        merma = round(mp - pt - rec, 3)
    elif formulario == "F-EMP":
        pt = round(unidades * kg_u, 3) if (unidades is not None and kg_u) else 0.0
        sobrante = round(mp - pt, 3)                      # what is left of the raw material
    elif formulario in ELABORACION:
        mp = round(mp + suma(r.aditivos), 3)              # the total includes salt, water and the rest
        pt = suma(r.producto_terminado)
        merma = round(mp - pt, 3)                         # cooking / evaporation loss
        unidades = None
    elif formulario == "F-DES-E":
        mp = round(mp + suma(r.aditivos), 3)              # cheese + salt going into the bin
        pt = 0.0
        unidades = None
    else:                                                 # F-DES-S: what goes out versus what went in
        mp = float(mp_origen or 0)
        pt = suma(r.producto_terminado)
        merma = round(mp - pt, 3) if mp_origen is not None else None
        unidades = None
    base = sobrante if formulario == "F-EMP" else merma
    pct = round(100 * base / mp, 3) if (mp and base is not None) else None
    return {"mp_total_kg": mp, "recortes_total_kg": rec, "pt_total_kg": pt, "unidades_total": unidades,
            "sobrante_kg": sobrante, "merma_kg": merma, "merma_pct": pct}


def advertencias(formulario, t):
    base = t["sobrante_kg"] if formulario == "F-EMP" else t["merma_kg"]
    if t["mp_total_kg"] and base is not None and base < -TOLERANCIA_KG:
        return [f"What came out exceeds the raw material by {abs(base):.2f} kg. Check the quantities."]
    return []


@router.post("/calcular")
def vista_previa(r: NuevoRegistro):
    """Live calculation for the screen (saves nothing)."""
    formulario, _ = resolver_tipo(r.tipo)
    kg_u = None
    if r.catalogo_id:
        c = query("SELECT presentacion FROM catalogo_codificacion WHERE id = %s;", (r.catalogo_id,), fetch="one")
        if not c:
            raise HTTPException(status_code=404, detail="Catalog product not found")
        kg_u = kg_por_unidad(c["presentacion"])
    mp_origen = float(entrada_deshidratado(r.lote_origen)["mp_total_kg"]) if (formulario == "F-DES-S" and r.lote_origen) else None
    t = calcular(formulario, kg_u, r, mp_origen)
    return {**t, "advertencias": advertencias(formulario, t)}


def _a_hora(txt):
    if not txt:
        return None
    try:
        return datetime.strptime(txt.strip(), "%H:%M").time()
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid time: {txt} (use HH:MM format)") from None


def es_lote_manual(tipo: str) -> bool:
    t = query("SELECT lote_manual FROM tipos_produccion WHERE etiqueta = %s;", (tipo,), fetch="one")
    return bool(t and t["lote_manual"])


def _validar(formulario, r: NuevoRegistro, manual=False):
    todas = r.materias_primas + r.recortes + r.aditivos + r.producto_terminado + r.materiales
    for l in todas:
        if l.lote and l.lote.strip():
            validar_lote(l.lote, "The lot")
    if any((l.cantidad_kg or 0) < 0 or (l.unidades or 0) < 0 or (l.unidades_desechadas or 0) < 0 for l in todas) \
            or (r.unidades_total is not None and r.unidades_total < 0):
        raise HTTPException(status_code=400, detail="Quantities cannot be negative")
    if formulario != "F-DES-S" and (not r.materias_primas or suma(r.materias_primas) <= 0):
        raise HTTPException(status_code=400, detail="Enter at least one raw material with its quantity")
    if formulario in ("F-FRA", "F-DES-S") + ELABORACION and suma(r.producto_terminado) <= 0:
        raise HTTPException(status_code=400, detail="Enter the quantity produced")
    if formulario == "F-EMP" and not r.unidades_total:
        raise HTTPException(status_code=400, detail="Enter the units produced")
    if formulario == "F-DES-S" and not r.lote_origen:
        raise HTTPException(status_code=400, detail="Choose the lot coming out of dehydration")
    if manual:
        if not (r.lote_manual and r.lote_manual.isdigit() and len(r.lote_manual) == 10):
            raise HTTPException(status_code=400, detail="Type the lot with all 10 digits, no letters or spaces")
    elif formulario not in ("F-DES-S", "F-PAS") and not r.catalogo_id:
        raise HTTPException(status_code=400, detail="Choose the product, brand and pack size")


@router.post("/registros", status_code=201)
def guardar_registro(r: NuevoRegistro):
    formulario, proceso_codigo = resolver_tipo(r.tipo)
    verificar_operario(r.operario_id, r.clave, area_de_tipo(r.tipo))
    manual = es_lote_manual(r.tipo)
    _validar(formulario, r, manual)
    salida = formulario == "F-DES-S"
    pasteur = formulario == "F-PAS"       # no catalog product or batch: the lot is generated per day
    fecha = r.fecha_elaboracion or hoy()
    if fecha > hoy():
        raise HTTPException(status_code=400, detail="The production date cannot be in the future")
    proceso = query("SELECT id FROM procesos WHERE codigo = %s;", (proceso_codigo,), fetch="one")
    if not proceso:
        raise HTTPException(status_code=404, detail="Process not found")
    if salida:
        origen = entrada_deshidratado(r.lote_origen)
        if query("""SELECT 1 AS ok FROM registros_produccion x JOIN lotes_produccion l ON l.id = x.lote_id
                    WHERE x.formulario = 'F-DES-S' AND l.codigo_lote = %s;""", (r.lote_origen,), fetch="one"):
            raise HTTPException(status_code=409, detail=f"Lot {r.lote_origen} already has its output recorded")
        c = query("SELECT * FROM catalogo_codificacion WHERE id = %s;", (origen["catalogo_id"],), fetch="one")
        catalogo_id, venc, mp_origen = origen["catalogo_id"], origen["fecha_vencimiento"], float(origen["mp_total_kg"])
        # A lot has only one output: if an impossible weight were saved it would be stuck, so it is not allowed here.
        if suma(r.producto_terminado) > mp_origen + TOLERANCIA_KG:
            raise HTTPException(status_code=400, detail=f"What goes out ({suma(r.producto_terminado):g} kg) exceeds what went in "
                                f"({mp_origen:g} kg). Check the weights before saving.")
    elif pasteur:
        c, catalogo_id, venc, mp_origen = None, None, None, None
    elif manual:
        if query("SELECT 1 AS ok FROM lotes_produccion WHERE codigo_lote = %s;", (r.lote_manual,), fetch="one"):
            raise HTTPException(status_code=409, detail=f"Lot {r.lote_manual} is already recorded")
        c, catalogo_id, venc, mp_origen = None, None, None, None
    else:
        permitido = query("SELECT 1 AS ok FROM tipo_produccion_catalogo WHERE tipo_etiqueta = %s AND catalogo_id = %s;",
                          (r.tipo, r.catalogo_id), fetch="one")
        if not permitido:
            raise HTTPException(status_code=400, detail=f"That product is not produced as {r.tipo}")
        c = query("SELECT * FROM catalogo_codificacion WHERE id = %s;", (r.catalogo_id,), fetch="one")
        if not c:
            raise HTTPException(status_code=404, detail="Catalog product not found")
        catalogo_id, mp_origen = c["id"], None
        venc = fecha + timedelta(days=c["vencimiento_dias"]) if c["vencimiento_dias"] else None
    if not salida and not manual and not pasteur and (r.tanda is None or not 1 <= r.tanda <= 5):
        raise HTTPException(status_code=400, detail="Choose the batch (1 to 5)")
    kg_u = kg_por_unidad(c["presentacion"]) if c else None
    t = calcular(formulario, kg_u, r, mp_origen)
    h_ini, h_fin = _a_hora(r.hora_inicio), _a_hora(r.hora_final)
    mp_lotes = ", ".join(l.lote.strip() for l in r.materias_primas if l.lote and l.lote.strip())[:50] or None
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                lote_recortes = None
                if salida:
                    codigo = r.lote_origen
                elif pasteur:
                    pref = f"PAS{fecha.strftime('%y')}{fecha.timetuple().tm_yday:03d}"   # PAS + year + julian day + daily sequence
                    cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s));", (pref,))
                    cur.execute("SELECT COUNT(*) AS n FROM lotes_produccion WHERE codigo_lote LIKE %s;", (pref + "%",))
                    codigo = f"{pref}{cur.fetchone()['n'] + 1}"
                elif manual:
                    codigo = r.lote_manual
                else:
                    pref = prefijo_lote(c["cod_producto"], c["cod_variante"], fecha)
                    cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s));", (pref,))
                    n = r.tanda
                    cur.execute("SELECT 1 FROM lotes_produccion WHERE codigo_lote = %s;", (f"{pref}{n}",))
                    if cur.fetchone():
                        raise HTTPException(status_code=409, detail=f"Lot {pref}{n} already exists: batch {n} of that product was already recorded on that date. Choose another batch.")
                    codigo = f"{pref}{n}"
                    if formulario == "F-FRA":
                        lote_recortes = f"{c['cod_producto']}99{fecha.strftime('%y')}{fecha.timetuple().tm_yday:03d}{n}"
                cur.execute(
                    """INSERT INTO lotes_produccion
                       (proceso_id, codigo_lote, operario_id, lote_materia_prima, cantidad_materia_prima,
                        cantidad_producto_terminado, catalogo_id, fecha_vencimiento)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id, fecha_registro;""",
                    (proceso["id"], codigo, r.operario_id, mp_lotes, t["mp_total_kg"], t["pt_total_kg"], catalogo_id, venc))
                lote = dict(cur.fetchone())
                cur.execute(
                    """INSERT INTO registros_produccion
                       (lote_id, formulario, tipo_produccion, fecha_elaboracion, revisado_por, proceso, equipo,
                        responsables, hora_inicio, hora_final, observaciones, unidades_total, kg_por_unidad, mp_total_kg,
                        recortes_total_kg, pt_total_kg, sobrante_kg, merma_kg, merma_pct)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id;""",
                    (lote["id"], formulario, r.tipo, fecha, (r.revisado_por or "").strip() or None,
                     psycopg2.extras.Json(r.proceso), psycopg2.extras.Json(r.equipo), psycopg2.extras.Json(r.responsables),
                     h_ini, h_fin, (r.observaciones or "").strip() or None, t["unidades_total"], kg_u, t["mp_total_kg"],
                     t["recortes_total_kg"], t["pt_total_kg"], t["sobrante_kg"], t["merma_kg"], t["merma_pct"]))
                reg_id = cur.fetchone()["id"]

                def lineas(seccion, items, lote_defecto=None):
                    for i, l in enumerate(items):
                        if not any([l.tipo, l.lote, l.dimensiones, l.detalle, l.cantidad_kg, l.unidades, l.unidades_desechadas]):
                            continue
                        cur.execute(
                            """INSERT INTO registro_prod_lineas
                               (registro_id, seccion, tipo, lote, dimensiones, detalle, cantidad_kg, unidades, unidades_desechadas, orden)
                               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s);""",
                            (reg_id, seccion, (l.tipo or "").strip() or None, (l.lote or "").strip() or lote_defecto,
                             (l.dimensiones or "").strip() or None, (l.detalle or "").strip() or None,
                             l.cantidad_kg, l.unidades, l.unidades_desechadas, i))
                lineas("materia_prima", r.materias_primas)
                lineas("recorte", r.recortes, lote_defecto=lote_recortes)
                lineas("aditivo", r.aditivos)
                lineas("producto_terminado", r.producto_terminado, lote_defecto=codigo)
                lineas("material_empaque", r.materiales)

                # Packaging: the leftover % feeds the "Packaging loss percentage" variable
                if formulario == "F-EMP" and t["merma_pct"] is not None:
                    cur.execute(
                        """INSERT INTO mediciones (lote_id, variable_id, valor_numerico)
                           SELECT %s, v.id, %s FROM variables_control v
                           WHERE v.proceso_id = %s AND v.nombre = 'Packaging loss percentage'
                           ON CONFLICT (lote_id, variable_id) DO NOTHING;""",
                        (lote["id"], t["merma_pct"], proceso["id"]))
    except HTTPException:
        raise
    except Exception as e:
        logging.getLogger("trazabilidad").exception("registros_produccion.py"); raise HTTPException(status_code=400, detail="The record could not be saved. Try again; if it keeps failing, tell the administrator.") from e
    return {"registro_id": reg_id, "lote_id": lote["id"], "codigo_lote": codigo, "lote_recortes": lote_recortes,
            "fecha_vencimiento": venc, "fecha_elaboracion": fecha, "formulario": formulario, **t,
            "advertencias": advertencias(formulario, t)}


@router.get("/deshidratado/lotes-abiertos")
def lotes_deshidratado_abiertos():
    """Lots that went into dehydration and do not have their output yet (chosen with buttons on the F-DES-S sheet)."""
    return query(
        """SELECT l.codigo_lote AS lote, r.fecha_elaboracion AS fecha_entrada, r.mp_total_kg AS entrada_kg,
                  r.proceso ->> 'Bin #' AS cajon, c.producto, c.presentacion
           FROM registros_produccion r
           JOIN lotes_produccion l ON l.id = r.lote_id
           LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id
           WHERE r.formulario = 'F-DES-E'
             AND NOT EXISTS (SELECT 1 FROM registros_produccion s JOIN lotes_produccion ls ON ls.id = s.lote_id
                              WHERE s.formulario = 'F-DES-S' AND ls.codigo_lote = l.codigo_lote)
           ORDER BY r.fecha_registro DESC;""")


@router.get("/registros")
def listar_registros(limit: int = 20, desde: Optional[date] = None, hasta: Optional[date] = None):
    return query(
        """SELECT r.id, l.codigo_lote, r.formulario, r.tipo_produccion, r.fecha_elaboracion, c.producto, c.marca, c.presentacion,
                  r.unidades_total, r.mp_total_kg, r.pt_total_kg, r.sobrante_kg, r.merma_kg, r.merma_pct
           FROM registros_produccion r
           JOIN lotes_produccion l ON l.id = r.lote_id
           LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id
           WHERE (%s::date IS NULL OR r.fecha_registro::date >= %s) AND (%s::date IS NULL OR r.fecha_registro::date <= %s)
           ORDER BY r.fecha_registro DESC LIMIT %s;""", (desde, desde, hasta, hasta, min(max(limit, 1), 200)))
