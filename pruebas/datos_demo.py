"""
Trazabilidad Láctea · Datos de demostración (NO es una prueba)

Carga en una base de PRUEBA unas 20 jornadas hábiles seguidas, terminando ayer, con datos realistas:
recepción y despacho de materia prima, análisis de laboratorio y hojas de producción de cada área.
Cada producto que analiza Laboratorio (de los que maneja la planta en la demostración) tiene al menos 3 análisis
por jornada: primero se muestrean los lotes del día y, si ese día no hubo, los lotes recientes (contramuestras).
Usa solo los productos, proveedores, operarios y el catálogo que ya están en la base.

Todo entra por la API (mismas validaciones que las tabletas). Como la API registra la hora actual,
al final se corrigen las fechas con traza.permitir_correccion='on', solo en los registros que creó este script.

Uso (desde la carpeta del proyecto, con el python del backend porque necesita psycopg2):
  1) Backend apuntando a la base de prueba, en otro puerto:
       cd backend;  TRAZA_DB_NAME=trazabilidad_prueba uvicorn main:app --port 8001
  2) PGUSER=postgres PGPASSWORD=... backend/venv/Scripts/python pruebas/datos_demo.py [jornadas]

Variables:
  TRAZA_URL       backend de prueba (por defecto http://localhost:8001)
  TRAZA_DB_NAME   base de prueba (por defecto trazabilidad_prueba). Se niega a trabajar sobre "trazabilidad".
  PGHOST, PGPORT, PGUSER, PGPASSWORD   superusuario (o dueño de las tablas) para corregir las fechas.
                     Sin PGPASSWORD, deja las correcciones en correccion_fechas_demo.sql para correrlas con psql.
  TRAZA_SEMILLA   semilla del azar (por defecto 2026): la misma semilla da los mismos datos.
"""
import datetime as dt
import json
import os
import random
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from zoneinfo import ZoneInfo

import psycopg2
import psycopg2.extras

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claves_demo import asignar_claves, firmar  # noqa: E402

B = os.getenv("TRAZA_URL", "http://localhost:8001").rstrip("/")
BASE = os.getenv("TRAZA_DB_NAME", "trazabilidad_prueba")
JORNADAS = int(sys.argv[1]) if len(sys.argv) > 1 else 20
rnd = random.Random(int(os.getenv("TRAZA_SEMILLA", "2026")))
ZONA = ZoneInfo("America/Costa_Rica")
# Feriados de fecha fija (la planta no trabaja)
FERIADOS = {(1, 1), (4, 11), (5, 1), (7, 25), (8, 2), (8, 15), (8, 31), (9, 15), (12, 1), (12, 25)}

if BASE == "trazabilidad" or not re.fullmatch(r"[a-z0-9_]+", BASE):
    sys.exit(f"Este script solo carga datos en una base de prueba; '{BASE}' no se acepta.")


# ------------------------------------------------------------------ conexión
def conectar(superusuario=False):
    if superusuario:
        usuario, clave = os.getenv("PGUSER", "postgres"), os.getenv("PGPASSWORD")
    else:   # mismas credenciales que el backend: solo para leer
        usuario = os.getenv("TRAZA_DB_USER", "traza_app")
        clave = os.getenv("TRAZA_DB_PASSWORD", "traza_dev")
    return psycopg2.connect(host=os.getenv("PGHOST", "localhost"), port=int(os.getenv("PGPORT", "5432")),
                            dbname=BASE, user=usuario, password=clave, connect_timeout=10)


def leer(sql, params=None):
    with conectar(bool(os.getenv("PGPASSWORD"))) as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def api(metodo, ruta, cuerpo=None):
    cuerpo = firmar(cuerpo)
    datos = json.dumps(cuerpo, default=str).encode() if cuerpo is not None else None
    rq = urllib.request.Request(B + ruta, data=datos, method=metodo, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(rq, timeout=60) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{metodo} {ruta} -> {e.code}: {e.read().decode()[:300]}\n"
                           f"Cuerpo: {json.dumps(cuerpo, default=str, ensure_ascii=False)[:600]}") from None


def G(ruta): return api("GET", ruta)
def P(ruta, cuerpo): return api("POST", ruta, cuerpo)
def q(txt): return urllib.parse.quote(txt)


# ------------------------------------------------------------------ fechas
def jornadas_habiles(n):
    """Las n jornadas hábiles (lunes a viernes, sin feriados) que terminan ayer, de la más vieja a la más nueva."""
    d, dias = dt.datetime.now(ZONA).date() - dt.timedelta(days=1), []
    while len(dias) < n:
        if d.weekday() < 5 and (d.month, d.day) not in FERIADOS:
            dias.append(d)
        d -= dt.timedelta(days=1)
    return dias[::-1]


def a_las(dia, minutos):
    """Minutos desde medianoche -> datetime de ese día."""
    return dt.datetime.combine(dia, dt.time()) + dt.timedelta(minutes=int(minutos))


def hhmm(t): return t.strftime("%H:%M")
def redondear5(t): return t - dt.timedelta(minutes=t.minute % 5, seconds=t.second)
def segundos(t): return t.replace(second=rnd.randint(0, 59))


# Fechas a corregir al final: tabla -> {id: fecha y hora}
FECHAS = defaultdict(dict)
LOTES_MEDICION = {}       # lote_id -> fecha y hora (mediciones de empaque y sus alertas)
TABLAS = {"recepcion_materia_prima": "fecha_recepcion", "despachos_materia_prima": "fecha_registro",
          "movimientos": "fecha_registro", "analisis_laboratorio": "fecha_registro",
          "lotes_produccion": "fecha_registro", "registros_produccion": "fecha_registro"}
CUENTA = defaultdict(int)
ANALISIS_DIA = defaultdict(int)   # (producto de laboratorio, día) -> análisis hechos
LOTES_LAB = defaultdict(list)     # producto de laboratorio -> [(lote, desde cuándo se muestrea, tipo de muestra, proveedor)]
ULTIMO_PT = {}                    # producto de laboratorio -> último día en que se produjo
ULTIMA_RECEPCION = {}             # producto de MP -> último día en que se recibió
MIN_ANALISIS = 3


# ------------------------------------------------------------------ datos reales de la base
def cargar_referencias():
    global OPS_LAB, OPS_REC, PROV, PRODS, RANGOS, PROV_DE, CARAC, CAT, OPS
    asignar_claves(B)
    OPS_LAB = G("/operarios?area=Laboratorio")
    OPS_REC = G("/operarios?area=" + q("Recepción"))
    PROV = {p["nombre"]: p for p in G("/proveedores")}
    PRODS = {p["nombre"]: p for p in G("/lab/productos?para=recepcion")}
    RANGOS = {n: G(f"/lab/productos/{p['id']}/pruebas")["numericas"] for n, p in PRODS.items()}
    PROV_DE = {n: [x["nombre"] for x in G(f"/productos/{p['id']}/proveedores") if x["nombre"] in PROV]
               for n, p in PRODS.items()}
    CARAC = [c["nombre"] for c in G("/mp/caracteristicas")]
    tipos = {t["etiqueta"]: t for t in G("/prod/tipos")}
    CAT, OPS = {}, {}
    for t in ("Fraccionado", "Empaque", "Mozzarella", "Panadero", "Ahumado", "Pasteurización",
              "Entrada a deshidratado", "Salida de deshidratado"):
        if t not in tipos:
            sys.exit(f"El tipo de producción '{t}' no está activo en la base")
        CAT[t] = [c for c in G("/prod/catalogo?tipo=" + q(t)) if c["marca"] in ("Lácteos Demo", "Selecta")]
        OPS[t] = G("/operarios?tipo=" + q(t))
    if not (OPS_LAB and OPS_REC and all(OPS.values())):
        sys.exit("Faltan operarios asignados a Laboratorio, Recepción o a las áreas de producción")
    faltan = [p for p in list(MP_PRODUCCION) + list(MP_REVENTA) if not PROV_DE.get(p)]
    if faltan:
        sys.exit(f"Estos productos no existen o no tienen proveedor en la base: {', '.join(faltan)}")


# Materia prima que entra a producción y la que solo se recibe para distribuir.
# kg por entrega (mín, máx) y si viaja en frío.
MP_PRODUCCION = {"Semiduro": (500, 1100), "Mozzarella": (400, 900), "Cremoso": (150, 350),
                 "Fresco y blando": (300, 700), "Fresco y blando para fundir": (150, 350),
                 "Pizzero": (200, 500), "Turrialba": (100, 250)}
MP_REVENTA = {"Natilla": (60, 180), "Palmito": (40, 120), "Queso crema": (40, 100),
              "Yogurt fresa 1 L": (60, 150), "Yogurt mora 1 L": (60, 150),
              "Dulce de leche 200 g": (30, 80), "Dulce de leche 5 kg": (50, 150),
              "Fruta confitada 1 kg": (40, 120), "Mantequilla": (40, 120)}
AMBIENTE = ("Dulce de leche", "Fruta confitada")
CHOFERES = ["Chofer A", "Chofer B", "Chofer C", "Chofer D", "Chofer E", "Chofer F"]   # ficticios

# Producto del catálogo -> producto que analiza Laboratorio
LAB_DE = {"SEMIDURO": "Semiduro", "MOZZARELLA": "Mozzarella", "CREMOSO": "Cremoso", "QUESO FRESCO Y BLANDO": "Fresco y blando",
          "FRESCO Y BLANDO PARA FUNDIR": "Fresco y blando para fundir", "TURRIALBA": "Turrialba", "AHUMADO": "Ahumado",
          "PIZZERO": "Pizzero", "MEZCLA PIZZERA": "Mezcla pizzera",
          "MEZCLA NATILLERA": "Mezcla natillera",
          "MEZCLA PANADERA": "Mezcla panadera"}
# Fraccionado: producto del catálogo -> de dónde sale el queso (materia prima o bloque propio de ahumado)
FRACC_FUENTE = {"SEMIDURO": "Semiduro", "MOZZARELLA": "Mozzarella", "CREMOSO": "Cremoso",
                "QUESO FRESCO Y BLANDO": "Fresco y blando", "FRESCO Y BLANDO PARA FUNDIR": "Fresco y blando para fundir",
                "TURRIALBA": "Turrialba", "AHUMADO": "#ahumado"}


# ------------------------------------------------------------------ inventario
class Lote:
    def __init__(self, codigo, producto, kg, cuando, proveedor=None):
        self.codigo, self.producto, self.saldo, self.cuando, self.proveedor = codigo, producto, round(kg, 1), cuando, proveedor


MP = defaultdict(list)        # producto -> lotes recibidos (FIFO)
PROPIO = defaultdict(list)    # "#ahumado" | "#panadero" | "#recortes" -> lotes propios
DESH_ABIERTOS = []            # (lote de entrada, kg que entró, día)
TANDAS = defaultdict(int)     # (cód. producto, día) -> última tanda usada
N_LOTE_MP = defaultdict(int)


def saldo(lotes, antes_de):
    return round(sum(l.saldo for l in lotes if l.cuando < antes_de), 1)


def despachar(lote, kg, cuando, destino, operario, observaciones=None):
    r = P("/mp/despachos", {"lote_mp": lote.codigo, "cantidad": kg, "unidad": "kg", "destino": destino,
                            "operario_id": operario, "observaciones": observaciones})
    FECHAS["despachos_materia_prima"][r["id"]] = cuando
    FECHAS["movimientos"][r["movimiento_id"]] = cuando
    lote.saldo = round(lote.saldo - kg, 1)
    CUENTA["despachos"] += 1


def tomar_mp(producto, kg, cuando, hoja):
    """Despacha de bodega a Producción, del lote más viejo al más nuevo. Devuelve [(lote, kg)]."""
    sacado, falta = [], round(kg, 1)
    for l in MP[producto]:
        if falta <= 0:
            break
        if l.saldo <= 0 or l.cuando >= cuando:
            continue
        k = l.saldo if (l.saldo <= falta or l.saldo - falta < 3) else falta     # no dejar colas de menos de 3 kg
        despachar(l, k, cuando, "Producción", rnd.choice(OPS_REC)["id"], f"Para {hoja}")
        sacado.append((l, k)); falta = round(falta - k, 1)
    return sacado


def tomar_propio(clave, kg, cuando):
    sacado, falta = [], round(kg, 1)
    for l in PROPIO[clave]:
        if falta <= 0:
            break
        if l.saldo <= 0 or l.cuando >= cuando:
            continue
        k = min(l.saldo, falta)
        l.saldo = round(l.saldo - k, 1); sacado.append((l, k)); falta = round(falta - k, 1)
    return sacado


# ------------------------------------------------------------------ laboratorio
def decimales(prueba): return 1 if prueba == "Humedad" else 2


def valor(r, fuera):
    lo = float(r["valor_min"]) if r["valor_min"] is not None else None
    hi = float(r["valor_max"]) if r["valor_max"] is not None else None
    ancho = (hi - lo) if (lo is not None and hi is not None) else 4.0
    lo_ = lo if lo is not None else hi - ancho
    hi_ = hi if hi is not None else lo + ancho
    d = decimales(r["prueba"]); paso = 10 ** -d
    if not fuera:
        v = round(lo_ + (hi_ - lo_) * rnd.uniform(0.15, 0.85), d)
        return min(max(v, lo_), hi_)
    lados = [s for s, lim in (("bajo", lo), ("alto", hi)) if lim is not None and not (s == "bajo" and lim - paso < 0)]
    lado = rnd.choice(lados)
    desvio = max(ancho * rnd.uniform(0.08, 0.35), paso)
    v = round(lo - desvio - paso, d) if lado == "bajo" else round(hi + desvio + paso, d)
    return min(max(v, 0.0), 14.0 if r["prueba"].lower() == "ph" else 100.0)


def analizar(producto, lote, cuando, tipo_muestra="producto_terminado", proveedor_id=None):
    rangos = RANGOS.get(producto)
    if not rangos:
        return
    malo = rnd.choice(rangos) if rnd.random() < 0.10 else None      # ~10 % fuera de rango
    conformes = [{"prueba": a, "conforme": True} for a in ("Color", "Sabor", "Olor", "Textura")]
    if PRODS[producto]["aplica_fundido"]:
        conformes += [{"prueba": "Fundido", "conforme": True}, {"prueba": "Hilado", "conforme": True}]
    r = P("/lab/analisis", {
        "producto_id": PRODS[producto]["id"], "lote": lote, "tipo_muestra": tipo_muestra, "proveedor_id": proveedor_id,
        "operario_id": rnd.choice(OPS_LAB)["id"], "temperatura_prueba": round(rnd.uniform(18, 22), 1),
        "numericas": [{"prueba": x["prueba"], "valor": valor(x, x is malo)} for x in rangos], "conformes": conformes,
        "observaciones": "Se avisó a Producción" if malo else None})
    FECHAS["analisis_laboratorio"][r["id"]] = cuando
    ANALISIS_DIA[(producto, cuando.date())] += 1
    CUENTA["analisis"] += 1
    CUENTA["analisis_" + r["resultado"]] += 1


# ------------------------------------------------------------------ recepción
def recibir(producto, dia, cuando):
    proveedor = rnd.choice(PROV_DE[producto])
    sigla = "".join(w[0] for w in re.findall(r"[A-Za-zÁÉÍÓÚáéíóú]+", proveedor)).upper()[:3]
    sigla = sigla.translate(str.maketrans("ÁÉÍÓÚ", "AEIOU"))
    N_LOTE_MP[(sigla, dia)] += 1
    codigo = f"{sigla}{dia:%y%m%d}-{N_LOTE_MP[(sigla, dia)]}{rnd.randint(10, 99)}"
    kmin, kmax = (MP_PRODUCCION | MP_REVENTA)[producto]
    kg = round(round(rnd.uniform(kmin, kmax) / 5) * 5 + rnd.uniform(-2, 2), 1)
    frio = not producto.startswith(AMBIENTE)
    malas = [rnd.choice(CARAC)] if rnd.random() < 0.04 else []
    r = P("/mp/recepciones", {
        "lote_mp": codigo, "proveedor_id": PROV[proveedor]["id"], "producto": producto, "cantidad": kg, "unidad": "kg",
        "temperatura": round(rnd.uniform(2.0, 6.5), 1) if frio else round(rnd.uniform(22, 26), 1),
        "operario_id": rnd.choice(OPS_REC)["id"],
        "observaciones": "Se reportó al proveedor" if malas else None,
        "caracteristicas": [{"caracteristica": c, "conforme": c not in malas} for c in CARAC],
        "chofer": rnd.choice(CHOFERES), "hora_llegada": hhmm(cuando - dt.timedelta(minutes=rnd.randint(25, 45))),
        "hora_salida": hhmm(cuando + dt.timedelta(minutes=rnd.randint(10, 25))),
        "temperatura_camion": round(rnd.uniform(1.5, 5.5), 1) if frio else None})
    FECHAS["recepcion_materia_prima"][r["id"]] = cuando
    FECHAS["movimientos"][r["movimiento_id"]] = cuando
    CUENTA["recepciones"] += 1
    lote = Lote(codigo, producto, kg, cuando, proveedor)
    MP[producto].append(lote)
    ULTIMA_RECEPCION[producto] = dia
    if RANGOS.get(producto):
        LOTES_LAB[producto].append((codigo, cuando, "materia_prima", PROV[proveedor]["id"]))
    if malas:   # lo dañado se devuelve
        devolver = round(kg * rnd.uniform(0.04, 0.12), 1)
        despachar(lote, devolver, cuando + dt.timedelta(minutes=15), "Devolución al proveedor", rnd.choice(OPS_REC)["id"],
                  f"{malas[0]} no conforme")
    if RANGOS.get(producto):     # muestra para Laboratorio y su análisis
        t = cuando + dt.timedelta(minutes=rnd.randint(30, 75))
        despachar(lote, 0.5, t - dt.timedelta(minutes=10), "Laboratorio", rnd.choice(OPS_REC)["id"], "Muestra de recepción")
        analizar(producto, codigo, segundos(t), "materia_prima", PROV[proveedor]["id"])
    return lote


# ------------------------------------------------------------------ producción
class Linea:
    """Una mesa o equipo de la planta: los trabajos van uno detrás del otro."""
    def __init__(self, dia, inicio_min): self.libre = a_las(dia, inicio_min)

    def turno(self, horas):
        ini = redondear5(self.libre + dt.timedelta(minutes=rnd.randint(0, 15)))
        fin = redondear5(ini + dt.timedelta(hours=horas)) + dt.timedelta(minutes=5)
        self.libre = fin
        return ini, fin


def siguiente_tanda(c, dia):
    clave = (c["cod_producto"], dia)
    if TANDAS[clave] >= 5:
        return None
    TANDAS[clave] += 1
    return TANDAS[clave]


def guardar(tipo, cuerpo, ini, fin, dia):
    r = P("/prod/registros", {"tipo": tipo, "fecha_elaboracion": dia.isoformat(), "hora_inicio": hhmm(ini),
                              "hora_final": hhmm(fin), **cuerpo})
    cuando = segundos(fin + dt.timedelta(minutes=rnd.randint(5, 20)))
    FECHAS["registros_produccion"][r["registro_id"]] = cuando
    FECHAS["lotes_produccion"][r["lote_id"]] = cuando
    LOTES_MEDICION[r["lote_id"]] = cuando
    CUENTA["registros"] += 1
    CUENTA["hoja_" + r["formulario"]] += 1
    if r["advertencias"]:
        print("   aviso:", tipo, r["codigo_lote"], r["advertencias"])
    return r, cuando


def operario(tipo): return rnd.choice(OPS[tipo])


def muestreable(lab, codigo, cuando):
    """Lote de producto terminado que Laboratorio puede muestrear desde que se registra."""
    LOTES_LAB[lab].append((codigo, cuando, "producto_terminado", None))
    ULTIMO_PT[lab] = cuando.date()
    analizar(lab, codigo, segundos(cuando + dt.timedelta(minutes=rnd.randint(20, 60))))


def fraccionado(dia, linea, c):
    fuente = FRACC_FUENTE[c["producto"]]
    tanda = siguiente_tanda(c, dia)
    if tanda is None:
        return
    kg_u = c["kg_por_unidad"]
    kg = {"Turrialba": (40, 100), "#ahumado": (25, 60)}.get(fuente, (60, 220))
    horas = rnd.uniform(1.2, 2.6)
    ini, fin = linea.turno(horas)
    if fuente.startswith("#"):
        usados = tomar_propio(fuente, rnd.uniform(*kg), ini)
        tipo_mp = "Ahumado"
    else:
        usados = tomar_mp(fuente, rnd.uniform(*kg), ini - dt.timedelta(minutes=rnd.randint(10, 25)), "fraccionado")
        tipo_mp = fuente
    mp = round(sum(k for _, k in usados), 1)
    if mp < 10:
        TANDAS[(c["cod_producto"], dia)] -= 1
        return
    recortes = round(mp * rnd.uniform(0.03, 0.06), 1)
    merma = mp * rnd.uniform(0.005, 0.02)
    sobrepeso = rnd.uniform(1.005, 1.015)               # cada paquete lleva un poco más del peso nominal
    unidades = int((mp - recortes - merma) / (kg_u * sobrepeso))
    pt = round(unidades * kg_u * sobrepeso, 1)
    desechadas = rnd.randint(0, max(1, unidades // 60))
    o1, o2 = rnd.sample(OPS["Fraccionado"], 2)
    r, cuando = guardar("Fraccionado", {
        "catalogo_id": c["id"], "tanda": tanda, "operario_id": o1["id"],
        "materias_primas": [{"tipo": tipo_mp, "lote": l.codigo, "cantidad_kg": k} for l, k in usados],
        "recortes": [{"cantidad_kg": recortes}], "producto_terminado": [{"cantidad_kg": pt}],
        "materiales": [{"tipo": "Bolsa", "unidades": unidades + desechadas, "unidades_desechadas": desechadas or None},
                       {"tipo": "Etiqueta", "unidades": unidades}],
        "equipo": {"Balanza": str(rnd.randint(1, 3)), "S. vacío": str(rnd.randint(1, 2))},
        "responsables": {"Responsable fraccionado": o1["nombre"], "Responsable empaque": o2["nombre"]},
    }, ini, fin, dia)
    PROPIO["#recortes"].append(Lote(r["lote_recortes"], c["producto"], recortes, cuando))
    muestreable(LAB_DE[c["producto"]], r["codigo_lote"], cuando)


def familia(c):
    """Producto de laboratorio de una presentación de Empaque o Mozzarella (None si Laboratorio no lo analiza)."""
    return "Semiduro Rallado" if c["producto"] == "SEMIDURO" else LAB_DE.get(c["producto"])


def empaque(dia, linea, tipo, c, fuentes):
    """F-EMP (Empaque y Mozzarella): rallado, molido o rebanado. fuentes = [(fuente, proporción)]."""
    tanda = siguiente_tanda(c, dia)
    if tanda is None:
        return
    total = rnd.uniform(80, 250)
    ini, fin = linea.turno(rnd.uniform(1.5, 3.0))
    usados = []
    for fuente, prop in fuentes:
        if fuente.startswith("#"):
            usados += [("Panadero", l, k) for l, k in tomar_propio(fuente, total * prop, ini)]
        else:
            usados += [(fuente, l, k) for l, k in
                       tomar_mp(fuente, total * prop, ini - dt.timedelta(minutes=rnd.randint(10, 25)), tipo.lower())]
    mp = round(sum(k for *_, k in usados), 1)
    if mp < 10:
        TANDAS[(c["cod_producto"], dia)] -= 1
        return
    unidades = int(mp * (1 - rnd.uniform(0.01, 0.03)) / c["kg_por_unidad"])
    rallado = "rallado" in c["presentacion"].lower() or "molido" in c["presentacion"].lower()
    aditivos = ([{"tipo": "Desecante fibra / celulosa", "cantidad_kg": round(mp * rnd.uniform(0.004, 0.008), 2)},
                 {"tipo": "Desecante almidón", "cantidad_kg": round(mp * rnd.uniform(0.003, 0.006), 2)}] if rallado else [])
    o = rnd.sample(OPS[tipo], 3)
    desechadas = rnd.randint(0, max(1, unidades // 80))
    r, cuando = guardar(tipo, {
        "catalogo_id": c["id"], "tanda": tanda, "operario_id": o[0]["id"], "unidades_total": unidades,
        "materias_primas": [{"tipo": f, "lote": l.codigo, "cantidad_kg": k} for f, l, k in usados],
        "aditivos": aditivos,
        "materiales": [{"tipo": "Bolsa", "unidades": unidades + desechadas, "unidades_desechadas": desechadas or None},
                       {"tipo": "Etiqueta", "unidades": unidades}],
        "equipo": {**({"Molino": "1"} if rallado else {}), "Balanza": str(rnd.randint(1, 3)), "Selladora vacío": "1"},
        "responsables": {f"Colaborador {i + 1}": x["nombre"] for i, x in enumerate(o)},
    }, ini, fin, dia)
    lab = familia(c)
    if lab:
        muestreable(lab, r["codigo_lote"], cuando)


def panadero(dia, linea):
    c = CAT["Panadero"][0]
    tanda = siguiente_tanda(c, dia)
    ini, fin = linea.turno(rnd.uniform(3.0, 4.5))
    queso = tomar_mp("Fresco y blando", rnd.uniform(150, 260), ini - dt.timedelta(minutes=15), "panadero")
    rec = tomar_propio("#recortes", min(saldo(PROPIO["#recortes"], ini), rnd.uniform(40, 90)), ini)
    base = sum(k for _, k in queso) + sum(k for _, k in rec)
    if base < 50:
        return
    ingredientes = ([{"tipo": "Queso fresco y blando", "lote": l.codigo, "cantidad_kg": k} for l, k in queso] +
                    [{"tipo": "Recortes", "lote": l.codigo, "cantidad_kg": k} for l, k in rec] +
                    [{"tipo": "Citrato de sodio", "cantidad_kg": round(base * rnd.uniform(0.02, 0.03), 1)},
                     {"tipo": "Almidón", "cantidad_kg": round(base * rnd.uniform(0.03, 0.04), 1)},
                     {"tipo": "Almidón", "cantidad_kg": round(base * rnd.uniform(0.015, 0.025), 1)},
                     {"tipo": "Sal", "cantidad_kg": round(base * rnd.uniform(0.02, 0.03), 1)},
                     {"tipo": "Agua", "cantidad_kg": round(base * rnd.uniform(0.10, 0.14), 1)}])
    total = sum(x["cantidad_kg"] for x in ingredientes)
    pt = round(total * (1 - rnd.uniform(0.03, 0.07)), 1)
    r, cuando = guardar("Panadero", {
        "catalogo_id": c["id"], "tanda": tanda, "operario_id": operario("Panadero")["id"],
        "materias_primas": ingredientes, "producto_terminado": [{"cantidad_kg": pt}],
        "proceso": {"Marmita": str(rnd.randint(1, 2)), "Balanza": "1", "Tiempo adaptación (min)": str(rnd.randint(10, 15)),
                    "Tiempo cocción (min)": str(rnd.randint(25, 40)), "Temperatura cocción (°C)": str(rnd.randint(72, 80)),
                    "Número de moldes": str(round(pt / 10))},
    }, ini, fin, dia)
    PROPIO["#panadero"].append(Lote(r["codigo_lote"], "PANADERO", pt, cuando))
    return cuando


def ahumado(dia, linea):
    c = CAT["Ahumado"][0]
    tanda = siguiente_tanda(c, dia)
    ini, fin = linea.turno(rnd.uniform(5.0, 6.5))
    usados = tomar_mp("Semiduro", rnd.uniform(120, 220), ini - dt.timedelta(minutes=15), "ahumado")
    mp = sum(k for _, k in usados)
    if mp < 50:
        return
    pt = round(mp * (1 - rnd.uniform(0.03, 0.06)), 1)
    r, cuando = guardar("Ahumado", {
        "catalogo_id": c["id"], "tanda": tanda, "operario_id": operario("Ahumado")["id"],
        "materias_primas": [{"tipo": "Semiduro", "lote": l.codigo, "cantidad_kg": k} for l, k in usados],
        "producto_terminado": [{"cantidad_kg": pt}],
    }, ini, fin, dia)
    PROPIO["#ahumado"].append(Lote(r["codigo_lote"], "AHUMADO", pt, cuando))
    muestreable("Ahumado", r["codigo_lote"], cuando)


def pasteurizacion(dia, linea):
    ini, fin = linea.turno(rnd.uniform(2.0, 3.0))
    usados = tomar_mp("Fresco y blando", rnd.uniform(150, 300), ini - dt.timedelta(minutes=15), "pasteurización")
    mp = sum(k for _, k in usados)
    if mp < 50:
        return
    guardar("Pasteurización", {
        "operario_id": operario("Pasteurización")["id"],
        "materias_primas": [{"lote": l.codigo, "cantidad_kg": k} for l, k in usados],
        "producto_terminado": [{"cantidad_kg": round(mp * (1 - rnd.uniform(0.01, 0.03)), 1)}],
    }, ini, fin, dia)


def entrada_deshidratado(dia, linea):
    if saldo(PROPIO["#ahumado"], a_las(dia, 0)) < 60:
        return
    c = next(x for x in CAT["Entrada a deshidratado"] if x["presentacion"] == "Block")
    tanda = siguiente_tanda(c, dia)
    ini, fin = linea.turno(rnd.uniform(1.0, 1.5))
    usados = tomar_propio("#ahumado", rnd.uniform(60, 150), ini)
    queso = sum(k for _, k in usados)
    sal = round(queso * rnd.uniform(0.02, 0.03), 1)
    r, _ = guardar("Entrada a deshidratado", {
        "catalogo_id": c["id"], "tanda": tanda, "operario_id": operario("Entrada a deshidratado")["id"],
        "materias_primas": [{"tipo": "Ahumado", "lote": l.codigo, "cantidad_kg": k} for l, k in usados],
        "aditivos": [{"tipo": "Sal", "cantidad_kg": sal}], "proceso": {"Cajón #": str(rnd.randint(1, 4))},
    }, ini, fin, dia)
    DESH_ABIERTOS.append((r["codigo_lote"], r["mp_total_kg"], dia))


def salida_deshidratado(dia, linea, dias):
    for item in list(DESH_ABIERTOS):
        lote, entro, d_entrada = item
        if dias.index(dia) - dias.index(d_entrada) < 2:      # el secado tarda dos jornadas
            continue
        ini, fin = linea.turno(rnd.uniform(0.8, 1.2))
        total = float(entro) * rnd.uniform(0.58, 0.66)
        pesos, falta = [], total
        while falta > 0.5:
            p = round(min(falta, rnd.uniform(20, 25)), 1); pesos.append({"cantidad_kg": p}); falta -= p
        guardar("Salida de deshidratado", {"lote_origen": lote, "operario_id": operario("Salida de deshidratado")["id"],
                                           "producto_terminado": pesos}, ini, fin, dia)
        DESH_ABIERTOS.remove(item)


# ------------------------------------------------------------------ una jornada
def jornada(dia, dias):
    primera = dia == dias[0]      # la primera jornada arranca con de todo, para que Laboratorio tenga qué muestrear
    hay_panadero = primera or rnd.random() < 0.85
    hay_ahumado = primera or dia.weekday() in (0, 2, 4)
    hay_pasteur = dia.weekday() in (1, 3)
    hay_desh = dia.weekday() in (1, 3)

    # 1) Plan del día: qué se va a producir y cuánta materia prima hace falta
    fracc = [c for c in CAT["Fraccionado"] if c["producto"] in FRACC_FUENTE and c["kg_por_unidad"]]
    plan_fracc = rnd.sample([c for c in fracc if FRACC_FUENTE[c["producto"]] != "#ahumado"], rnd.randint(3, 4))
    if saldo(PROPIO["#ahumado"], a_las(dia, 0)) > 40 and rnd.random() < 0.6:
        plan_fracc.append(rnd.choice([c for c in fracc if FRACC_FUENTE[c["producto"]] == "#ahumado"]))
    cat_e = {(c["producto"], c["presentacion"]): c for c in CAT["Empaque"] if c["kg_por_unidad"]}
    cat_m = {(c["producto"], c["presentacion"]): c for c in CAT["Mozzarella"] if c["kg_por_unidad"]}
    opciones_e = [(c, [("Semiduro", 1.0)]) for (p, _), c in cat_e.items() if p in ("SEMIDURO", "MEZCLA NATILLERA")]
    if hay_panadero or saldo(PROPIO["#panadero"], a_las(dia, 0)) > 100:
        opciones_e += [(c, [("#panadero", 1.0)]) for (p, _), c in cat_e.items() if p.startswith("MEZCLA PANADERA")]
    opciones_m = ([(c, [("Mozzarella", 1.0)]) for (p, _), c in cat_m.items() if p == "MOZZARELLA"] +
                  [(c, [("Pizzero", 1.0)]) for (p, _), c in cat_m.items() if p == "PIZZERO"] +
                  [(c, [("Mozzarella", 0.6), ("Pizzero", 0.4)]) for (p, _), c in cat_m.items() if p.startswith("MEZCLA PIZZERA")])
    plan_e = rnd.sample(opciones_e, rnd.randint(1, 2))
    plan_m = rnd.sample(opciones_m, rnd.randint(1, 2))
    # Rallados y mezclas que llevan 3 jornadas o más sin producirse entran al plan (así siempre hay lotes recientes)
    for plan, opciones in ((plan_e, opciones_e), (plan_m, opciones_m)):
        en_plan = {familia(c) for c, _ in plan}
        for fam in sorted({familia(c) for c, _ in opciones} - {None} - en_plan):
            ultimo = ULTIMO_PT.get(fam)
            if ultimo is None or dias.index(dia) - dias.index(ultimo) >= 3:
                plan.append(rnd.choice([o for o in opciones if familia(o[0]) == fam]))

    necesidad = defaultdict(float)
    for c in plan_fracc:
        f = FRACC_FUENTE[c["producto"]]
        if not f.startswith("#"):
            necesidad[f] += 100 if f == "Turrialba" else 220
    for c, fuentes in plan_e + plan_m:
        for f, prop in fuentes:
            if not f.startswith("#"):
                necesidad[f] += 250 * prop
    if hay_panadero: necesidad["Fresco y blando"] += 260
    if hay_pasteur: necesidad["Fresco y blando"] += 300
    if hay_ahumado: necesidad["Semiduro"] += 220

    # 2) Recepción de 05:45 a 07:15: entra lo que falta (y a veces se adelanta una entrega)
    entregas = []
    for p in MP_PRODUCCION:
        disponible = saldo(MP[p], a_las(dia, 23 * 60))
        while disponible < necesidad[p] * 1.3 or (necesidad[p] == 0 and disponible < 50 and (primera or rnd.random() < 0.3)):
            entregas.append(p); disponible += MP_PRODUCCION[p][0]
        if disponible < necesidad[p] * 2.5 and rnd.random() < 0.15:
            entregas.append(p)
    # productos de distribución que Laboratorio analiza: entran por lo menos cada 4 días
    con_rango = [p for p in MP_REVENTA if RANGOS.get(p)]
    for p in con_rango:
        u = ULTIMA_RECEPCION.get(p)
        if u is None or dias.index(dia) - dias.index(u) >= 4 or rnd.random() < 0.15:
            entregas.append(p)
    entregas += rnd.sample([p for p in MP_REVENTA if p not in con_rango], rnd.choice([0, 1, 1, 2]))
    rnd.shuffle(entregas)
    horas = sorted(rnd.sample(range(5 * 60 + 45, 7 * 60 + 15), len(entregas)))
    for p, m in zip(entregas, horas):
        recibir(p, dia, segundos(a_las(dia, m)))

    # 3) Producción: cada área con sus mesas o equipos. La cocina va primero: el bloque panadero de hoy
    #    puede entrar a la mezcla panadera cuando ya salió de la marmita.
    cocina = Linea(dia, 7 * 60 + 20)
    fin_panadero = panadero(dia, cocina) if hay_panadero else None
    if hay_pasteur: pasteurizacion(dia, cocina)
    if hay_ahumado: ahumado(dia, Linea(dia, 7 * 60 + 45))
    mesas_f = [Linea(dia, 7 * 60 + 20), Linea(dia, 7 * 60 + 30)]
    for c in plan_fracc:
        fraccionado(dia, min(mesas_f, key=lambda l: l.libre), c)
    mesa_e, mesa_m = Linea(dia, 7 * 60 + 30), Linea(dia, 7 * 60 + 40)
    for c, fuentes in sorted(plan_e, key=lambda x: x[1][0][0] == "#panadero"):
        if fuentes[0][0] == "#panadero" and fin_panadero:
            mesa_e.libre = max(mesa_e.libre, fin_panadero)
        empaque(dia, mesa_e, "Empaque", c, fuentes)
    for c, fuentes in plan_m:
        empaque(dia, mesa_m, "Mozzarella", c, fuentes)
    secador = Linea(dia, 8 * 60)
    salida_deshidratado(dia, secador, dias)
    if hay_desh: entrada_deshidratado(dia, secador)

    # 4) Productos de distribución: salen de bodega en las jornadas siguientes
    for p in MP_REVENTA:
        for l in MP[p]:
            if l.saldo > 0 and l.cuando.date() < dia:
                k = l.saldo if l.saldo < 40 or rnd.random() < 0.4 else round(l.saldo * rnd.uniform(0.3, 0.6), 1)
                despachar(l, k, segundos(a_las(dia, rnd.randint(10 * 60, 14 * 60))), "Bodega de distribución",
                          rnd.choice(OPS_REC)["id"])

    # 5) Laboratorio completa por lo menos 3 análisis por producto: lotes del día o, si no hubo, contramuestras recientes
    completar_laboratorio(dia)


def completar_laboratorio(dia):
    for producto in sorted(LOTES_LAB):
        meta = rnd.randint(MIN_ANALISIS, MIN_ANALISIS + 1)
        del_dia = [x for x in LOTES_LAB[producto] if x[1].date() == dia]
        candidatos = del_dia or [x for x in LOTES_LAB[producto] if x[1].date() < dia][-6:]
        while ANALISIS_DIA[(producto, dia)] < meta:
            lote, desde, tipo, proveedor = rnd.choice(candidatos)
            cuando = (desde + dt.timedelta(minutes=rnd.randint(20, 120)) if desde.date() == dia
                      else a_las(dia, rnd.randint(8 * 60, 15 * 60)))
            analizar(producto, lote, segundos(cuando), tipo, proveedor)


# ------------------------------------------------------------------ verificación y corrección de fechas
def ultimo_id_api_vs_base():
    """¿El backend ve exactamente lo mismo que la base de prueba? Compara (id, lote) de lo último que lista la API."""
    pruebas = [("/mp/recepciones?limit=50", "lote_mp", "SELECT id, lote_mp AS l FROM recepcion_materia_prima"),
               ("/lab/analisis?limit=50", "lote", "SELECT id, lote AS l FROM analisis_laboratorio"),
               ("/prod/registros?limit=50", "codigo_lote",
                "SELECT r.id, l.codigo_lote AS l FROM registros_produccion r JOIN lotes_produccion l ON l.id = r.lote_id")]
    for ruta, campo, sql in pruebas:
        de_api = {(x["id"], x[campo]) for x in G(ruta)}
        hay = leer(f"SELECT count(*) AS n FROM ({sql}) x")[0]["n"]
        if bool(de_api) != bool(hay):
            return False
        if de_api:
            en_base = {(x["id"], x["l"]) for x in leer(f"SELECT * FROM ({sql}) x WHERE id = ANY(%s)", ([i for i, _ in de_api],))}
            if de_api != en_base:
                return False
    return True


def sentencias_correccion():
    s = []
    for tabla, columna in TABLAS.items():
        filas = FECHAS.get(tabla)
        if filas:
            valores = ",".join(f"({i},'{t:%Y-%m-%d %H:%M:%S}'::timestamp)" for i, t in filas.items())
            s.append(f"UPDATE {tabla} t SET {columna} = v.ts FROM (VALUES {valores}) v(id, ts) WHERE t.id = v.id;")
    if LOTES_MEDICION:
        valores = ",".join(f"({i},'{t:%Y-%m-%d %H:%M:%S}'::timestamp)" for i, t in LOTES_MEDICION.items())
        s.append(f"UPDATE mediciones t SET fecha_medicion = v.ts FROM (VALUES {valores}) v(id, ts) WHERE t.lote_id = v.id;")
        ids = ",".join(str(i) for i in LOTES_MEDICION)
        s.append(f"UPDATE alertas a SET fecha_creacion = m.fecha_medicion FROM mediciones m "
                 f"WHERE a.medicion_id = m.id AND m.lote_id IN ({ids});")
    return s


GUARDIA = (f"DO $$ BEGIN IF current_database() <> '{BASE}' THEN "
           f"RAISE EXCEPTION 'Esta corrección es para la base {BASE}'; END IF; END $$;")


def corregir_fechas():
    s = sentencias_correccion()
    if not s:
        return
    if not os.getenv("PGPASSWORD"):
        archivo = os.path.abspath(os.getenv("TRAZA_SQL_SALIDA", "correccion_fechas_demo.sql"))
        with open(archivo, "w", encoding="utf-8") as f:
            f.write("-- Generado por pruebas/datos_demo.py: pasa los registros de demostración a sus jornadas.\n"
                    f"-- psql -v ON_ERROR_STOP=1 -U postgres -d {BASE} -f correccion_fechas_demo.sql\n"
                    "BEGIN;\n" + GUARDIA + "\nSET LOCAL traza.permitir_correccion = 'on';\n" + "\n".join(s) + "\nCOMMIT;\n")
        print(f"\nSin PGPASSWORD no puedo corregir las fechas. Quedaron en {archivo}")
        return False
    with conectar(superusuario=True) as conn, conn.cursor() as cur:
        cur.execute(GUARDIA)
        cur.execute("SET LOCAL traza.permitir_correccion = 'on';")
        for x in s:
            cur.execute(x)
    print("Fechas corregidas.")
    return True


def resumen():
    filas = leer("""
        SELECT 'Recepción de MP' AS modulo, 'recepciones' AS que, count(*) AS n FROM recepcion_materia_prima
        UNION ALL SELECT 'Recepción de MP', 'características revisadas', count(*) FROM recepcion_mp_caracteristicas
        UNION ALL SELECT 'Despacho de MP', 'despachos', count(*) FROM despachos_materia_prima
        UNION ALL SELECT 'Despacho de MP', '  a ' || destino, count(*) FROM despachos_materia_prima GROUP BY destino
        UNION ALL SELECT 'Documentos (viajes)', 'movimientos', count(*) FROM movimientos
        UNION ALL SELECT 'Documentos (viajes)', 'renglones', count(*) FROM movimiento_lineas
        UNION ALL SELECT 'Laboratorio', 'análisis', count(*) FROM analisis_laboratorio
        UNION ALL SELECT 'Laboratorio', '  ' || resultado, count(*) FROM analisis_laboratorio GROUP BY resultado
        UNION ALL SELECT 'Laboratorio', 'mediciones de detalle', count(*) FROM analisis_lab_detalle
        UNION ALL SELECT 'Producción', 'hojas (registros)', count(*) FROM registros_produccion
        UNION ALL SELECT 'Producción', '  ' || formulario || ' ' || tipo_produccion, count(*) FROM registros_produccion
                  GROUP BY formulario, tipo_produccion
        UNION ALL SELECT 'Producción', 'lotes', count(*) FROM lotes_produccion
        UNION ALL SELECT 'Producción', 'renglones de las hojas', count(*) FROM registro_prod_lineas
        UNION ALL SELECT 'Producción', 'mediciones de merma de empaque', count(*) FROM mediciones
        UNION ALL SELECT 'Producción', 'alertas', count(*) FROM alertas""")
    print("\nRegistros en la base", BASE)
    modulo = None
    for f in filas:
        if f["modulo"] != modulo:
            modulo = f["modulo"]; print(f"  {modulo}")
        print(f"    {f['que']:<45}{f['n']:>6}")
    for f in leer("""
            SELECT 'recepciones' AS que, min(fecha_recepcion)::date AS desde, max(fecha_recepcion)::date AS hasta,
                   count(DISTINCT fecha_recepcion::date) AS dias FROM recepcion_materia_prima
            UNION ALL SELECT 'despachos', min(fecha_registro)::date, max(fecha_registro)::date, count(DISTINCT fecha_registro::date)
                   FROM despachos_materia_prima
            UNION ALL SELECT 'análisis', min(fecha_registro)::date, max(fecha_registro)::date, count(DISTINCT fecha_registro::date)
                   FROM analisis_laboratorio
            UNION ALL SELECT 'hojas de producción', min(fecha_registro)::date, max(fecha_registro)::date,
                   count(DISTINCT fecha_registro::date) FROM registros_produccion"""):
        print(f"  Fechas de {f['que']:<22}{f['desde']} a {f['hasta']}  ({f['dias']} días)")
    print("\nAnálisis por producto y jornada (mínimo · máximo · jornadas con análisis)")
    for f in leer("""
            SELECT p.nombre, min(x.n) AS minimo, max(x.n) AS maximo, count(*) AS dias
            FROM (SELECT producto_id, fecha_registro::date AS dia, count(*) AS n FROM analisis_laboratorio GROUP BY 1, 2) x
            JOIN productos p ON p.id = x.producto_id GROUP BY p.nombre ORDER BY p.nombre"""):
        print(f"    {f['nombre']:<45}{f['minimo']:>4}{f['maximo']:>4}{f['dias']:>6}")


def main():
    dias = jornadas_habiles(JORNADAS)
    print(f"Backend {B} · base {BASE} · {len(dias)} jornadas: {dias[0]} a {dias[-1]}")
    if leer("SELECT current_database() AS b")[0]["b"] != BASE:
        sys.exit("La conexión directa no quedó en la base de prueba")
    if not ultimo_id_api_vs_base():
        sys.exit(f"El backend {B} no parece estar conectado a la base {BASE}: no se cargó nada.")
    if leer("SELECT 1 FROM registros_produccion WHERE fecha_elaboracion BETWEEN %s AND %s LIMIT 1", (dias[0], dias[-1])):
        sys.exit("Ya hay hojas de producción en esas fechas: este script se corre una sola vez sobre una base recién instalada.")
    cargar_referencias()

    error = None
    try:
        for i, dia in enumerate(dias):
            antes = dict(CUENTA)
            jornada(dia, dias)
            if i == 0 and not ultimo_id_api_vs_base():
                raise RuntimeError(f"Lo registrado por el backend no aparece en {BASE}. Se detiene la carga.")
            print(f"  {dia:%a %d/%m}  recepciones {CUENTA['recepciones'] - antes.get('recepciones', 0):>2} · "
                  f"despachos {CUENTA['despachos'] - antes.get('despachos', 0):>2} · "
                  f"hojas {CUENTA['registros'] - antes.get('registros', 0):>2} · "
                  f"análisis {CUENTA['analisis'] - antes.get('analisis', 0):>2}")
    except Exception as e:                         # se corrigen las fechas de lo que sí entró
        error = e
    corregido = corregir_fechas()
    nc = CUENTA["analisis_no_conforme"]
    print(f"Análisis no conformes: {nc} de {CUENTA['analisis']} ({100 * nc / max(CUENTA['analisis'], 1):.1f} %)")
    resumen()
    if corregido is False:
        print("  (las fechas siguen siendo las de hoy hasta correr el archivo de corrección)")
    if error:
        sys.exit(f"\nLa carga se detuvo: {error}")


if __name__ == "__main__":
    main()
