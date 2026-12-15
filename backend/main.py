"""
Trazabilidad Láctea · Backend de captura de calidad e inocuidad (FastAPI + PostgreSQL)

Arranque:   python -m uvicorn main:app --host 0.0.0.0 --port 8000
Documentación interactiva de la API:   http://localhost:8000/docs

Módulos (un archivo por pestaña o tema):
  laboratorio.py          /lab/...          análisis con rangos automáticos, sensorial y fundido (mozzarella)
  produccion.py           /prod/...         tipos y áreas, catálogo de codificación y lote automático
  registros_produccion.py /prod/registros   todas las hojas de producción (F-...), con balance, merma y advertencias
  materia_prima.py        /mp/...           recepción y despacho de materia prima, existencias (sin despachar más del saldo)
  agentes.py              /agentes/...      despacho de producto a agentes y liquidación de lo vendido
  proveedores.py          /proveedores, /estadistica/proveedores    alta, productos por proveedor, historial
  inventario.py           /inventario/...   saldo diario por lote (FIFO) y trazabilidad, solo lectura
  chatbot.py              /chatbot          asistente de consulta del inventario (sin servicios externos)
  admin.py                /admin/...        Configuración (protegida con clave): operarios, proveedores y sus productos, agentes, productos por área
  reportes.py             /reportes/...pdf  PDF con plantilla, logo y espacios de firma
  documentos.py           (interno)         documentos de entrada/salida con chofer y saldos por lote
  database.py             (interno)         conexión a PostgreSQL con grupo de conexiones

Aquí solo van las listas pequeñas que comparten varias pestañas.
"""
import os, time, logging
from collections import defaultdict, deque
from fastapi import FastAPI, Request, HTTPException
from modelos import Modelo
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from database import query
from laboratorio import router as lab_router
from proveedores import router as prov_router
from produccion import router as prod_router
from registros_produccion import router as regprod_router
from materia_prima import router as mp_router
from agentes import router as agentes_router
from reportes import router as rep_router
from admin import router as admin_router
from inventario import router as inv_router
from chatbot import router as chat_router
from claves import verificar_operario, guardar_clave

app = FastAPI(title="Trazabilidad Láctea", version="1.0.0")

for router in (lab_router, prov_router, prod_router, regprod_router, mp_router, agentes_router, rep_router, admin_router, inv_router, chat_router):
    app.include_router(router)

# En desarrollo se permite cualquier origen. En producción: TRAZA_CORS="https://planta.ejemplo.com"
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("TRAZA_CORS", "*").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---- Protección de la API ----
MAX_CUERPO = int(os.getenv("TRAZA_MAX_CUERPO", str(1_000_000)))       # 1 MB: ningún formulario pesa más
MAX_POR_MINUTO = int(os.getenv("TRAZA_MAX_POR_MINUTO", "1200"))        # por dispositivo (dirección IP)
_visitas: dict = defaultdict(deque)
if os.getenv("TRAZA_ADMIN_CLAVE", "admin-demo") == "admin-demo":
    logging.getLogger("trazabilidad").warning("ATENCIÓN: se usa la clave de administrador de desarrollo; defina TRAZA_ADMIN_CLAVE antes de usar la app en planta.")


@app.middleware("http")
async def proteger(request: Request, call_next):
    ip = request.client.host if request.client else "?"
    ahora = time.monotonic(); q = _visitas[ip]
    while q and ahora - q[0] > 60:
        q.popleft()
    if len(q) >= MAX_POR_MINUTO:
        return JSONResponse(status_code=429, content={"detail": "Demasiadas solicitudes desde este dispositivo. Espere un momento."})
    q.append(ahora)
    if int(request.headers.get("content-length") or 0) > MAX_CUERPO:
        return JSONResponse(status_code=413, content={"detail": "El envío es demasiado grande."})
    if "\x00" in request.url.query or "%00" in request.url.query:
        return JSONResponse(status_code=400, content={"detail": "Parámetro no válido."})
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp


@app.get("/")
def root():
    return {"status": "ok", "servicio": "Trazabilidad Láctea"}


@app.get("/operarios")
def listar_operarios(area: str = "", tipo: str = ""):
    """Operarios activos. ?area=Laboratorio|Recepción|Fraccionado... o ?tipo=<hoja de producción>
    filtran por las áreas que se asignan en el panel de Configuración."""
    if tipo:  # una hoja (Panadero, Pasteurización...) pertenece al área de la que cuelga
        f = query("SELECT COALESCE(area, etiqueta) AS a FROM tipos_produccion WHERE etiqueta = %s;", (tipo,), fetch="one")
        area = f["a"] if f else tipo
    if area:
        return query(
            """SELECT o.id, o.nombre, o.puesto FROM operarios o
               JOIN operario_areas oa ON oa.operario_id = o.id AND oa.area = %s
               WHERE o.activo ORDER BY o.nombre;""", (area,))
    return query("SELECT id, nombre, puesto FROM operarios WHERE activo ORDER BY nombre;")


class CambioClave(Modelo):
    actual: str
    nueva: str


@app.post("/operarios/{operario_id}/clave")
def cambiar_mi_clave(operario_id: int, c: CambioClave):
    """El operario cambia su propia clave: necesita la actual (así nadie se la cambia a otro)."""
    verificar_operario(operario_id, c.actual)
    if c.actual.strip() == c.nueva.strip():
        raise HTTPException(status_code=400, detail="La clave nueva tiene que ser distinta de la actual")
    guardar_clave(operario_id, c.nueva)
    return {"ok": True}


@app.get("/proveedores")
def listar_proveedores():
    return query("SELECT id, nombre, tipo_materia_prima FROM proveedores WHERE activo ORDER BY nombre;")


@app.get("/materia-prima")
def listar_materia_prima():
    """Lotes de materia prima recibidos (sugerencias para los formularios de producción)."""
    return query(
        """SELECT r.lote_mp, r.producto, r.cantidad, r.unidad, p.nombre AS proveedor
           FROM recepcion_materia_prima r JOIN proveedores p ON p.id = r.proveedor_id
           ORDER BY r.fecha_recepcion DESC;""")
