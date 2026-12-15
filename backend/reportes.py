"""
Dairy Traceability · PDF reports.

The TEMPLATE is at the top of this file (ENCABEZADO and FIRMAS). When the company provides
its official format (document code, version, logo), only those constants need to change.
"""
import io
import os
from typing import Optional
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image
from database import query
from laboratorio import analisis_completo

router = APIRouter(prefix="/reportes", tags=["Reportes PDF"])

# ---------------- PLANTILLA (editable) ----------------
ENCABEZADO = {
    "empresa": "Demo Dairy Inc. (fictitious company)",
    "codigo": "LAB-000",          # TO BE DEFINED with the company
    "version": "V1 provisional",    # TO BE DEFINED with the company
}
FIRMAS = ["Performed by (Analyst)", "Reviewed by (Quality Manager)"]
COLOR = colors.HexColor("#0f766e")
# -------------------------------------------------------

try:
    ZONA = ZoneInfo("America/Costa_Rica")
except Exception:  # Windows without the tzdata package: Costa Rica is UTC-6 all year round
    ZONA = timezone(timedelta(hours=-6))
EST = getSampleStyleSheet()
P = ParagraphStyle("p", parent=EST["Normal"], fontSize=9, leading=11)
PB = ParagraphStyle("pb", parent=P, fontName="Helvetica-Bold")


def _fecha(f):
    return f.strftime("%m/%d/%Y %H:%M") if f else "—"


def _cabecera(titulo, codigo=None):
    marca = Paragraph(f"<b>{ENCABEZADO['empresa']}</b>", P)
    if os.path.exists(LOGO):
        marca = Image(LOGO, width=3.6 * cm, height=3.6 * cm * 476 / 1044)
    t = Table(
        [[marca, Paragraph(f"<b>{titulo}</b>", P),
          Paragraph(f"Code: {codigo or ENCABEZADO['codigo']}<br/>Version: {ENCABEZADO['version']}<br/>"
                    f"Printed: {datetime.now(ZONA).strftime('%m/%d/%Y %H:%M')}", P)]],
        colWidths=[5 * cm, 7 * cm, 5.5 * cm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, COLOR), ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0fdfa"))]))
    return t


def _tabla(filas, anchos, cabecera=True):
    t = Table(filas, colWidths=anchos, repeatRows=1 if cabecera else 0)
    est = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    if cabecera:
        est += [("BACKGROUND", (0, 0), (-1, 0), COLOR), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(est))
    return t


def _firmas():
    t = Table([[Paragraph(f, P) for f in FIRMAS]], colWidths=[8.75 * cm, 8.75 * cm], rowHeights=[2 * cm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, colors.grey), ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.grey),
                           ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]))
    return t


LOGO = os.path.join(os.path.dirname(__file__), "assets", "logo.png")


def _pdf(elementos):
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=letter, leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                      topMargin=1.5 * cm, bottomMargin=1.5 * cm).build(
        elementos)
    return buf.getvalue()


def _entrega(data, nombre):
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{nombre}"'})


RESULTADO = {"conforme": "CONFORMING", "no_conforme": "NON-CONFORMING", "pendiente": "PENDING"}


@router.get("/laboratorio/{analisis_id}.pdf")
def pdf_analisis(analisis_id: int):
    a = analisis_completo(analisis_id)
    el = [_cabecera("LABORATORY ANALYSIS RECORD"), Spacer(1, 10)]
    datos = [
        ["Product", a["producto"], "Lot", a["lote"]],
        ["Sample type", "Raw material" if a["tipo_muestra"] == "materia_prima" else "Finished product",
         "Supplier", a["proveedor"] or "—"],
        ["Date", _fecha(a["fecha_registro"]), "Analyst", a["operario"]],
        ["Test temp.", f"{a['temperatura_prueba']} °C" if a["temperatura_prueba"] is not None else "—",
         "Resultado", RESULTADO.get(a["resultado"], a["resultado"])],
    ]
    t = _tabla(datos, [3.2 * cm, 5.5 * cm, 3.2 * cm, 5.6 * cm], cabecera=False)
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold")]))
    el += [t, Spacer(1, 10), Paragraph("Tests", PB), Spacer(1, 4)]
    filas = [["Test", "Value / result", "Expected range", "Status"]]
    for d in a["detalle"]:
        if d["tipo"] == "numerica":
            lo = float(d["valor_min"]) if d["valor_min"] is not None else None
            hi = float(d["valor_max"]) if d["valor_max"] is not None else None
            rango = f"{lo:g} – {hi:g}" if lo is not None and hi is not None else (f"max. {hi:g}" if hi is not None else (f"min. {lo:g}" if lo is not None else "—"))
            valor = f"{float(d['valor_numerico']):g} {d['unidad'] or ''}".strip()
        else:
            rango, valor = "Conforming", "Conforming" if d["conforme"] else "Non-conforming"
        estado = "—" if d["dentro_rango"] is None else ("Within" if d["dentro_rango"] else "OUT")
        filas.append([d["prueba"], valor, rango, estado])
    el.append(_tabla(filas, [5 * cm, 4.5 * cm, 4.5 * cm, 3.5 * cm]))
    if a["observaciones"]:
        el += [Spacer(1, 8), Paragraph("Notes", PB), Paragraph(a["observaciones"], P)]
    el += [Spacer(1, 30), _firmas()]
    return _entrega(_pdf(el), f"analysis_{a['lote']}.pdf")


@router.get("/proveedores.pdf")
def pdf_proveedores():
    filas_db = query(
        """SELECT prov.nombre AS proveedor, p.nombre AS producto, COUNT(*) AS analisis,
                  SUM(CASE WHEN a.resultado = 'no_conforme' THEN 1 ELSE 0 END) AS fuera
           FROM analisis_laboratorio a JOIN proveedores prov ON prov.id = a.proveedor_id
           JOIN productos p ON p.id = a.producto_id
           GROUP BY prov.nombre, p.nombre ORDER BY prov.nombre, p.nombre;""")
    el = [_cabecera("QUALITY HISTORY BY SUPPLIER"), Spacer(1, 10)]
    filas = [["Supplier", "Product", "Analyses", "Out of range", "% out"]]
    for r in filas_db:
        filas.append([r["proveedor"], r["producto"], r["analisis"], r["fuera"], f"{100 * r['fuera'] / r['analisis']:.1f}%"])
    if len(filas) == 1:
        filas.append(["No analyses recorded", "", "", "", ""])
    el += [_tabla(filas, [4.5 * cm, 5 * cm, 2.5 * cm, 3 * cm, 2.5 * cm]), Spacer(1, 30), _firmas()]
    return _entrega(_pdf(el), "supplier_history.pdf")


# ---------------- Inbound and outbound documents (with signatures) ----------------
TITULOS_MOV = {
    "recepcion_proveedor": "RAW MATERIAL RECEIPT (SUPPLIER)",
    "despacho_mp": "RAW MATERIAL DISPATCH",
    "despacho_agente": "PRODUCT DISPATCH TO AGENT",
    "recepcion_agente": "RECEIPT FROM AGENT (RETURN AND SETTLEMENT)",
}


def _hora(t):
    return t.strftime("%H:%M") if t else "—"


def _firmas_mov(nombres):
    ancho = 17.5 * cm / len(nombres)
    t = Table([[Paragraph(f"<br/><br/><br/>______________________________<br/>{n}<br/>Name and ID number:", P) for n in nombres]],
              colWidths=[ancho] * len(nombres), rowHeights=[3.2 * cm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, colors.grey), ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.grey),
                           ("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    return t


@router.get("/movimiento/{movimiento_id}.pdf")
def pdf_movimiento(movimiento_id: int):
    m = query(
        """SELECT m.*, prov.nombre AS proveedor, ag.nombre AS agente, o.nombre AS operario
           FROM movimientos m
           LEFT JOIN proveedores prov ON prov.id = m.proveedor_id
           LEFT JOIN agentes ag ON ag.id = m.agente_id
           JOIN operarios o ON o.id = m.operario_id
           WHERE m.id = %s;""", (movimiento_id,), fetch="one")
    if not m:
        raise HTTPException(status_code=404, detail="Document not found")
    lineas = query("SELECT lote, producto, cantidad, unidad FROM movimiento_lineas WHERE movimiento_id = %s ORDER BY id;", (movimiento_id,))
    contraparte = ("Supplier", m["proveedor"]) if m["proveedor"] else (("Agent", m["agente"]) if m["agente"] else ("Destination", m["destino"]))
    el = [_cabecera(TITULOS_MOV[m["tipo"]], "R-MOV-000"), Spacer(1, 10)]
    datos = [
        ["Document No.", str(m["id"]), "Date", _fecha(m["fecha_registro"])],
        [contraparte[0], contraparte[1] or "—", "Recorded by", m["operario"]],
        ["Driver", m["chofer"] or "—", "Truck temp.", f"{m['temperatura_camion']} °C" if m["temperatura_camion"] is not None else "—"],
        ["Arrival time", _hora(m["hora_llegada"]), "Departure time", _hora(m["hora_salida"])],
    ]
    if m["destino"] and m["tipo"] == "despacho_mp":
        datos.append(["Destino", m["destino"], "", ""])
    t = _tabla(datos, [3.2 * cm, 5.5 * cm, 3.2 * cm, 5.6 * cm], cabecera=False)
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold")]))
    el += [t, Spacer(1, 12), Paragraph("Product", PB), Spacer(1, 4)]
    if m["tipo"] == "recepcion_agente":
        desp = {l["lote"]: l for l in query("SELECT lote, cantidad FROM movimiento_lineas WHERE movimiento_id = %s;", (m["despacho_ref_id"],))}
        filas = [["Lot", "Product", "Dispatched", "Returned", "Sold"]]
        total_v = 0
        for l in lineas:
            d = float(desp.get(l["lote"], {}).get("cantidad", 0)); dev = float(l["cantidad"]); total_v += d - dev
            filas.append([l["lote"], Paragraph(l["producto"] or "—", P), f"{d:g}", f"{dev:g}", f"{d - dev:g}"])
        filas.append(["", Paragraph("<b>Total vendido</b>", P), "", "", f"{total_v:g}"])
        el.append(_tabla(filas, [3 * cm, 7 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm]))
        firmas = ["Plant supervisor", "Driver", "Agent"]
    else:
        filas = [["Lot", "Product", "Quantity"]] + [
            [l["lote"], Paragraph(l["producto"] or "—", P), f"{float(l['cantidad']):g} {l['unidad']}"] for l in lineas]
        el.append(_tabla(filas, [3.5 * cm, 10 * cm, 4 * cm]))
        firmas = ["Plant supervisor", "Driver", "Agent"] if m["tipo"] == "despacho_agente" else ["Plant supervisor", "Driver"]
    if m["tipo"] == "recepcion_proveedor" and lineas:
        rec = query("SELECT id, temperatura FROM recepcion_materia_prima WHERE lote_mp = %s;", (lineas[0]["lote"],), fetch="one")
        if rec:
            cars = query("SELECT caracteristica, conforme FROM recepcion_mp_caracteristicas WHERE recepcion_id = %s ORDER BY id;", (rec["id"],))
            if rec["temperatura"] is not None:
                el += [Spacer(1, 6), Paragraph(f"Product temperature: <b>{float(rec['temperatura']):g} °C</b>", P)]
            if cars:
                el += [Spacer(1, 8), Paragraph("Physical characteristics", PB), Spacer(1, 4),
                       _tabla([["Characteristic", "Result"]] + [[c["caracteristica"], "Conforming" if c["conforme"] else "NON-CONFORMING"] for c in cars],
                              [9 * cm, 8.5 * cm])]
    if m["observaciones"]:
        el += [Spacer(1, 8), Paragraph("Observaciones", PB), Paragraph(m["observaciones"], P)]
    el += [Spacer(1, 28), _firmas_mov(firmas)]
    return _entrega(_pdf(el), f"document_{m['id']}.pdf")


@router.get("/movimientos")
def ultimos_movimientos(limit: int = 15, desde: Optional[date] = None, hasta: Optional[date] = None):
    """Latest inbound and outbound documents, to print them again."""
    return query(
        """SELECT m.id, m.tipo, m.fecha_registro, COALESCE(prov.nombre, ag.nombre, m.destino) AS contraparte,
                  (SELECT string_agg(l.lote, ', ') FROM movimiento_lineas l WHERE l.movimiento_id = m.id) AS lotes,
                  o.nombre AS operario
           FROM movimientos m
           LEFT JOIN proveedores prov ON prov.id = m.proveedor_id
           LEFT JOIN agentes ag ON ag.id = m.agente_id
           JOIN operarios o ON o.id = m.operario_id
           WHERE (%s::date IS NULL OR m.fecha_registro::date >= %s) AND (%s::date IS NULL OR m.fecha_registro::date <= %s)
           ORDER BY m.fecha_registro DESC, m.id DESC LIMIT %s;""", (desde, desde, hasta, hasta, min(max(limit, 1), 200)))


# ---------------- Production records ----------------
SECCIONES_PROD = [("materia_prima", "Raw material"), ("recorte", "Trimmings"), ("aditivo", "Additives"),
                  ("producto_terminado", "Finished product"), ("material_empaque", "Packaging material")]


def _num(v, d=2):
    return "—" if v is None else f"{float(v):.{d}f}".rstrip("0").rstrip(".")


@router.get("/produccion/{registro_id}.pdf")
def pdf_produccion(registro_id: int):
    r = query(
        """SELECT r.*, l.codigo_lote, l.fecha_vencimiento, c.producto, c.marca, c.presentacion, o.nombre AS operario
           FROM registros_produccion r
           JOIN lotes_produccion l ON l.id = r.lote_id
           LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id
           LEFT JOIN operarios o ON o.id = l.operario_id
           WHERE r.id = %s;""", (registro_id,), fetch="one")
    if not r:
        raise HTTPException(status_code=404, detail="Record not found")
    lineas = query("SELECT seccion, tipo, lote, dimensiones, cantidad_kg, unidades, unidades_desechadas FROM registro_prod_lineas WHERE registro_id = %s ORDER BY orden, id;", (registro_id,))
    tipo = (r["tipo_produccion"] or "").strip()
    el = [_cabecera(f"PRODUCTION RECORD · {tipo.upper()}", r["formulario"]), Spacer(1, 10)]
    prod = " · ".join(x for x in [r["producto"], r["marca"], r["presentacion"]] if x) or "—"
    datos = [
        ["Lot", r["codigo_lote"], "Production date", r["fecha_elaboracion"].strftime("%m/%d/%Y")],
        ["Product", Paragraph(prod, P), "Expires", r["fecha_vencimiento"].strftime("%m/%d/%Y") if r["fecha_vencimiento"] else "—"],
        ["Start time", _hora(r["hora_inicio"]), "End time", _hora(r["hora_final"])],
        ["Recorded by", r["operario"] or "—", "Reviewed by", r["revisado_por"] or "—"],
    ]
    t = _tabla(datos, [3.2 * cm, 5.8 * cm, 3.7 * cm, 4.8 * cm], cabecera=False)
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold")]))
    el.append(t)
    for sec, nombre in SECCIONES_PROD:
        ls = [l for l in lineas if l["seccion"] == sec]
        if not ls:
            continue
        filas = [["Detail", "Lot", "Size", "Quantity (kg)", "Units", "Wasted"]]
        for l in ls:
            filas.append([Paragraph(l["tipo"] or "—", P), l["lote"] or "—", l["dimensiones"] or "—", _num(l["cantidad_kg"]),
                          "—" if l["unidades"] is None else l["unidades"], "—" if l["unidades_desechadas"] is None else l["unidades_desechadas"]])
        el += [Spacer(1, 10), Paragraph(nombre, PB), Spacer(1, 3), _tabla(filas, [4.6 * cm, 3.4 * cm, 2.2 * cm, 3 * cm, 2.1 * cm, 2.2 * cm])]
    bal = [["Raw material (kg)", _num(r["mp_total_kg"]), "Finished product (kg)", _num(r["pt_total_kg"])],
           ["Trimmings (kg)", _num(r["recortes_total_kg"]), "Units", "—" if r["unidades_total"] is None else str(r["unidades_total"])],
           ["Leftover (kg)", _num(r["sobrante_kg"]), "Loss (kg / %)", f"{_num(r['merma_kg'])} / {_num(r['merma_pct'], 1)} %"]]
    tb = _tabla(bal, [4 * cm, 4 * cm, 4.8 * cm, 4.7 * cm], cabecera=False)
    tb.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0fdfa"))]))
    el += [Spacer(1, 12), Paragraph("Balance", PB), Spacer(1, 3), tb]
    eq = {k: v for k, v in (r["equipo"] or {}).items() if v}
    if eq:
        el += [Spacer(1, 8), Paragraph("Equipment used: " + " · ".join(f"{k} {v}" for k, v in eq.items()), P)]
    rs = {k: v for k, v in (r["responsables"] or {}).items() if v}
    if rs:
        el += [Spacer(1, 4), Paragraph("People: " + " · ".join(f"{k}: {v}" for k, v in rs.items()), P)]
    if r["observaciones"]:
        el += [Spacer(1, 8), Paragraph("Notes", PB), Paragraph(r["observaciones"], P)]
    el += [Spacer(1, 26), _firmas_mov(["Responsible operator", "Reviewed by"])]
    return _entrega(_pdf(el), f"production_{r['codigo_lote']}.pdf")
