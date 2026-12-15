<p align="center"><img src="frontend/public/logo.png" alt="Trazabilidad Láctea" width="320"></p>

# Trazabilidad Láctea · Trazabilidad y control de calidad para plantas de lácteos

Aplicación web para registrar sin papel, desde una tablet o una computadora, lo que pasa en una planta de quesos:
análisis de laboratorio, hojas de producción, recepción de materia prima y despacho a agentes.
Cada producto queda con un **número de lote** y se puede rastrear de punta a punta.
**Cada registro se firma con la clave personal del operario**, así nadie puede registrar en nombre de otro.

> **Versión de demostración.** Todos los productos, marcas, proveedores, rangos de calidad y nombres de personas
> son **ficticios** («Lácteos Demo S.A.» no existe). Los códigos de formulario (F-FRA, F-EMP…) también son inventados.
> El proyecto nació como práctica profesional en una planta real; esta copia no contiene ningún dato de esa empresa.

[![Pruebas](https://github.com/McEsteban/trazabilidad-lactea/actions/workflows/pruebas.yml/badge.svg)](https://github.com/McEsteban/trazabilidad-lactea/actions/workflows/pruebas.yml)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-5-646CFF?logo=vite&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?logo=postgresql&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?logo=tailwindcss&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)

<p align="center"><img src="docs/pantallas.png" width="900" alt="Laboratorio, firma con PIN de quien registra e inventario por lote (datos de demostración)"></p>

### Lo más destacado
- **Firma con clave (PIN) por operario:** sin la clave correcta no se guarda nada. Bloqueo tras varios intentos fallidos.
- **Campos numéricos a prueba de errores:** en pantalla no se pueden escribir letras, y el servidor rechaza igual textos como `12abc`, `NaN` o `Infinity`.
- **Lote automático** con producto, marca, fecha juliana y tanda; nadie lo digita.
- **Registros protegidos en la base de datos:** no se pueden borrar ni editar por accidente, ni siquiera con el superusuario.
- **Reportes PDF**, cartas de control (X̄‑R) y vistas de solo lectura para **Power BI**.
- Pensada para **tablets**: botones grandes y teclado numérico donde corresponde.

---

## 1. Qué hace, en una mirada

| Pestaña | Para qué sirve |
|---|---|
| **Laboratorio** | Análisis de producto (pH, acidez, humedad, grasa, sal, etc.) con semáforo contra los rangos de cada producto. Cartas de control. |
| **Producción** | Formularios de planta: Fraccionados (F-FRA), Empaque y Mozzarella (F-EMP), Panadero (F-PAN), Ahumado (F-AHU), Deshidratado entrada/salida (F-DES-E / F-DES-S) y **Pasteurización** (F-PAS). Cada formulario genera el lote automáticamente. |
| **Recepción** | Entrada de materia prima de **proveedores**, despacho a producción y existencias. También **agentes**: despachar producto a un agente y recibir devoluciones. |
| **Inventario** | Movimiento diario por producto y **trazabilidad** de un lote (de dónde vino, a dónde fue). |
| **Configuración** (botón con clave) | Operarios por área y **sus claves**, productos por área, proveedores (con los productos que trae cada uno), agentes. Cada operario puede cambiar su propia clave desde aquí sin ser administrador. |

Además hay reportes en **PDF** (con el logo del proyecto) y una carpeta `powerbi/` con lo necesario para los tableros.

### Cómo se forma el número de lote
`[producto 2 dígitos][marca 2][año 2][día juliano 3][tanda 1]` — por ejemplo, un lote del día 320 de 2026 termina en `26320` + la tanda.
Pasteurización usa `PAS` + año + día juliano + consecutivo del día (por ejemplo `PAS2632001`: año 26, día 320, primera del día).
El sistema lo genera solo; nadie lo digita.

---

## 2. Cómo está armado

```
trazabilidad-lactea/
├── backend/            API en Python (FastAPI). Un archivo por área: laboratorio.py, produccion.py,
│                       registros_produccion.py, materia_prima.py, agentes.py, proveedores.py,
│                       inventario.py, reportes.py (PDF), admin.py (Configuración), chatbot.py, database.py,
│                       claves.py (firma con PIN) y modelos.py (validación estricta de números)
├── frontend/           Pantallas en React + Vite + Tailwind (src/*.jsx). Se abre desde el navegador.
├── database/           Scripts SQL 01–20, instaladores (instalar.sh / instalar.ps1) y respaldos
├── powerbi/            Tema, medidas DAX y conexión para los tableros de Power BI
├── pruebas/            Pruebas automáticas (simulación de una jornada, seguridad, carga)
└── README.md           Este archivo
```

**Tecnología:** React 18 + Vite 5 + Tailwind CSS 3 (pantallas) · Python + FastAPI (API) · PostgreSQL 16+ · ReportLab (PDF) · Power BI (lee vistas de solo lectura).

```
 Navegador (tablet/PC)  ──►  Frontend :5173  ──►  Backend :8000  ──►  PostgreSQL :5432  ◄──  Power BI
```

> El frontend busca el backend en **el mismo equipo, puerto 8000** (`http://<equipo>:8000`). Si el backend está en otra dirección, se indica al compilar con `VITE_API_URL` (por ejemplo `VITE_API_URL=https://api.mi-planta.com npm run build`).
> Por eso lo normal es instalar las tres partes en un mismo servidor de la planta.

---

## 3. Instalación paso a paso (servidor nuevo)

### Requisitos
- PostgreSQL 16 o superior (con acceso de superusuario `postgres`)
- Python 3.10 o superior
- Node.js 18 o superior
- Que los puertos **5173** (pantallas) y **8000** (API) estén abiertos en la red interna de la planta

### Paso 1 · Base de datos
Desde la carpeta `database/`:

**Linux / macOS**
```bash
export PGPASSWORD='clave_del_usuario_postgres'
export TRAZA_APP_CLAVE='una_clave_nueva_para_la_app'      # opcional pero recomendado
export TRAZA_BI_CLAVE='una_clave_nueva_para_power_bi'     # opcional pero recomendado
./instalar.sh nueva
```

**Windows (PowerShell)**
```powershell
$env:PGPASSWORD = "clave_del_usuario_postgres"
$env:TRAZA_APP_CLAVE = "una_clave_nueva_para_la_app"
$env:TRAZA_BI_CLAVE  = "una_clave_nueva_para_power_bi"
.\instalar.ps1 nueva
```
Crea la base `trazabilidad`, corre todos los scripts en el orden correcto y aplica la seguridad al final.
Si la base ya existe se niega a continuar (para no borrar datos).

### Paso 2 · Backend (API)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate            # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
export TRAZA_DB_PASSWORD='la_clave_de_traza_app'      # en Windows: $env:TRAZA_DB_PASSWORD = "..."
export TRAZA_ADMIN_CLAVE='clave_del_panel_configuracion'
uvicorn main:app --host 0.0.0.0 --port 8000
```
Compruebe en el navegador: `http://<servidor>:8000/docs` debe mostrar la lista de servicios.

### Paso 3 · Frontend (pantallas)
```bash
cd frontend
npm install
npm run build
npx vite preview --host 0.0.0.0 --port 5173
```
Las tablets entran a `http://<servidor>:5173`. (Para desarrollar con recarga automática: `npm run dev`.)

### Paso 4 · Darle una clave a cada operario
Entre a **Configuración** (clave de administrador) → **Operarios** → abra cada nombre → **Asignar clave** (4 a 8 números).
Los operarios sin clave aparecen marcados «Sin clave» y no pueden registrar. Entregue cada clave en persona;
después cada uno puede cambiarla en Configuración → «Soy operario: cambiar mi clave».

### Paso 5 · Cambiar las claves por defecto (obligatorio antes de usar en planta)
| Qué | Valor de fábrica | Cómo cambiarlo |
|---|---|---|
| Clave del usuario de la app (`traza_app`) | `traza_dev` | `TRAZA_APP_CLAVE` al instalar, y la misma en `TRAZA_DB_PASSWORD` del backend |
| Clave de Power BI (`traza_bi`) | `cambiar_esta_clave` | `TRAZA_BI_CLAVE` al instalar |
| Clave del panel Configuración | `admin-demo` | `TRAZA_ADMIN_CLAVE` al iniciar el backend |
| Orígenes permitidos (CORS) | `*` (acepta cualquiera) | `TRAZA_CORS` (lista separada por comas) con la dirección real de las pantallas |

---

## 4. Variables de entorno del backend

| Variable | Para qué | Valor por defecto |
|---|---|---|
| `TRAZA_DB_HOST` / `TRAZA_DB_PORT` | Dónde está PostgreSQL | `localhost` / `5432` |
| `TRAZA_DB_NAME` | Nombre de la base | `trazabilidad` |
| `TRAZA_DB_USER` / `TRAZA_DB_PASSWORD` | Usuario y clave de la app | `traza_app` / `traza_dev` |
| `TRAZA_DB_POOL` | Conexiones simultáneas a la base | `30` |
| `TRAZA_ADMIN_CLAVE` | Clave del panel Configuración | `admin-demo` |
| `TRAZA_CORS` | Direcciones desde donde se acepta la app (separadas por coma) | `*` (cualquiera) |
| `TRAZA_MAX_CUERPO` | Tamaño máximo de una petición (bytes) | `1000000` (1 MB) |
| `TRAZA_MAX_POR_MINUTO` | Peticiones por minuto por equipo | `1200` |
| `TRAZA_PIN_MAX_FALLOS` | Intentos de clave fallidos antes de bloquear al operario | `5` |
| `TRAZA_PIN_BLOQUEO_SEG` | Segundos que dura el bloqueo | `300` (5 min) |

---

## 5. Tareas del día a día

| Quiero… | Dónde |
|---|---|
| Agregar o quitar un **operario** | Configuración → Operarios |
| Un operario **olvidó su clave** | Configuración → Operarios → su nombre → Restablecer clave |
| **Cambiar mi propia clave** | Configuración → «Soy operario: cambiar mi clave» (no requiere administrador) |
| Cambiar qué **productos** aparecen en cada área | Configuración → Productos por área |
| Agregar un **proveedor** o cambiar los productos que trae | Configuración → Proveedores → «Productos (n)» |
| Agregar un **agente** | Configuración → Agentes |
| Cambiar **rangos** de un análisis (pH, humedad…) | Tabla `parametros_producto` (ver `database/04_laboratorio.sql`) |
| Sacar un **PDF** | Botón PDF junto a cada registro del historial, o al guardar un formulario |
| **Corregir** un registro mal digitado | Los registros están protegidos. Con un usuario administrador de la base: `SET traza.permitir_correccion='on';` y luego el `UPDATE` necesario |

---

## 6. Base de datos: qué hace cada script

Se instalan en este orden con `instalar.sh` / `instalar.ps1` (el 12, de seguridad, siempre al final).

| Script | Contenido |
|---|---|
| `01_schema_completo` | Tablas, funciones y vistas base |
| `02_datos_semilla` | Datos iniciales. **Borra lo existente: nunca correrlo en una base con datos** |
| `03_crear_usuario_app` | Usuario `traza_app` |
| `04_laboratorio` | Productos de laboratorio y sus rangos (ilustrativos) |
| `05_produccion` | Catálogo de productos y formularios de producción |
| `06_recepcion_despacho` | Materia prima, proveedores, agentes, recepciones y despachos |
| `07_limpieza` | Retira estructuras que ya no se usan |
| `08_configuracion` | Operarios por área y panel de administración |
| `09_powerbi` | Vistas de solo lectura y usuario `traza_bi` |
| `10_rendimiento` | Índices |
| `11_lote_manual` | Soporte para lote digitado a mano (apagado) |
| `14_proveedores_de_ejemplo` | Proveedores ficticios y los productos que trae cada uno |
| `15_quitar_analogos` | Oculta Análogo Clásico y Análogo Mozzarella |
| `16_productos_de_recepcion` | Productos que solo se reciben |
| `17_pasteurizacion` | Hoja de Pasteurización |
| `19_carta_control_n_fijo` | Cartas de control con subgrupo de tamaño fijo |
| `20_claves_operarios` | Clave (PIN) de cada operario; solo se guarda su huella scrypt |
| `12_seguridad` | Protege los registros (no se pueden borrar ni editar por accidente) y limita a `traza_app` a leer e insertar |

**Actualizar una base que ya está en uso** (solo los scripts nuevos, nunca el 02):
```bash
./instalar.sh actualizar 20          # corre el 20 y luego el 12
```

### Respaldos
- Linux/macOS: `database/respaldo.sh` — guarda las últimas 30 copias en `~/trazabilidad_respaldos` (o `TRAZA_RESPALDOS`).
- Windows: `database/respaldo.ps1` — edite las primeras líneas (ruta de PostgreSQL, carpeta destino, clave) y prográmelo **una vez** en el Programador de tareas, diario.
- Recomendado: que la carpeta de respaldos se copie a otra computadora o a la nube.

---

## 7. Power BI

La carpeta `powerbi/` trae:
- `conexion_PowerQuery.txt` — cómo conectarse (servidor, base, usuario `traza_bi`, las 5 vistas).
- `medidas_DAX.txt` — medidas listas para pegar.
- `tema.json` — colores del proyecto (Vista → Temas → Examinar).
- `consultas_de_revision.sql` — consultas para revisar los datos antes de graficar.

Power BI solo puede **leer** (no modifica nada). Las vistas son: `vista_laboratorio_detalle`, `vista_produccion_balance`, `vista_mediciones_detalle`, `vista_agentes_resumen`, `vista_carta_control`.

---

## 8. Pruebas

Con el backend encendido (`TRAZA_URL` si no está en `localhost:8000`):

Sin base de datos (segundos):
```bash
backend/.venv/Scripts/python -m unittest pruebas/test_claves_y_numeros.py -v   # Linux/macOS: backend/.venv/bin/python
```
Prueba la firma con clave (correcta, incorrecta, de otro operario, sin clave, fuera de su área, bloqueo) y que los
números rechacen letras, `NaN` e `Infinity`.

Con el backend encendido y la **clave de administrador** en `TRAZA_ADMIN_CLAVE` (los scripts les asignan
claves de prueba a los operarios con `pruebas/claves_demo.py`):
```bash
python pruebas/simulacion_jornada.py        # un día completo de planta, incluidos intentos de suplantación: no debe fallar ninguno
python pruebas/seguridad_inyeccion.py       # intentos de inyección SQL y manipulación: no debe borrar nada
pip install httpx
python pruebas/prueba_de_carga.py 40 60     # carga: 40 usuarios simultáneos durante 60 segundos
```
Las pruebas crean registros y **cambian las claves de los operarios** por claves de prueba: úselas solo en una base de pruebas.

---

## 9. Seguridad (resumen)

- La app se conecta con `traza_app`, que solo puede **leer e insertar** (no borrar).
- Los registros están protegidos por triggers: corregir un dato requiere `traza.permitir_correccion='on'`.
- Todas las consultas van parametrizadas (probado contra inyección SQL).
- **Cada registro exige la clave del operario que firma.** La clave se guarda solo como huella *scrypt* con sal
  (no se puede leer ni recuperar), se compara en tiempo constante, y tras 5 intentos fallidos ese operario queda
  bloqueado 5 minutos. Además se valida que el operario pertenezca al área donde registra.
- Las claves triviales (`1111`, `1234`, `9876`…) se rechazan.
- Los números se validan dos veces: la pantalla no deja escribir letras y el servidor rechaza `NaN`, `Infinity` y textos.
- El panel Configuración exige la clave de administrador en cada operación.
- Hay límites de tamaño y de peticiones por minuto.
- Está pensada para la red interna de la planta. Para exponerla a internet use HTTPS y restrinja `TRAZA_CORS`.

---

## 10. Funciones apagadas a propósito (no las borre)

| Función | Estado | Para activarla |
|---|---|---|
| Análogo Clásico / Análogo Mozzarella (formulario F-ANA) | Oculto | `UPDATE tipos_produccion SET activo = true WHERE …` |
| Lote digitado a mano (`lote_manual`) | Apagado | Lo usa el Análogo Clásico |
| Tabla `alertas` y sus triggers | Existen, sin pantalla | Descritos en el documento del proyecto |

---

## 11. Ideas para seguir

- Exportación a un ERP (formato por definir).
- Tableros de Power BI de ejemplo con datos de demostración (`pruebas/datos_demo.py` genera meses de datos).
- Fotos de los productos en el catálogo.

---

## 12. Si algo falla

| Síntoma | Qué revisar |
|---|---|
| La pantalla abre pero no carga datos | ¿Está encendido el backend? Abra `http://<servidor>:8000/docs`. El frontend siempre busca el backend en el mismo equipo, puerto 8000. |
| El backend dice «password authentication failed» | `TRAZA_DB_PASSWORD` no coincide con la clave de `traza_app`. |
| Desde la tablet no se ve nada | Firewall: abrir puertos 5173 y 8000. Iniciar con `--host 0.0.0.0`. |
| «CORS» en la consola del navegador | Agregar la dirección de las pantallas en `TRAZA_CORS`. |
| Configuración dice «clave incorrecta» | Revisar `TRAZA_ADMIN_CLAVE` con la que se inició el backend. |
| «El operario no tiene clave asignada» | Asígnela en Configuración → Operarios. |
| «Demasiados intentos» | Espere 5 minutos (o lo configurado en `TRAZA_PIN_BLOQUEO_SEG`) o reinicie el backend. |
| Error al corregir/borrar un registro | Es la protección (script 12). Ver sección 5, «Corregir un registro». |
| `instalar` dice que la base ya existe | Correcto: use `actualizar <números>`, nunca `nueva`, en una base con datos. |

---

*Autor: Esteban Mayorga Castro · 2026*
