<p align="center"><img src="frontend/public/logo.png" alt="Dairy Traceability" width="320"></p>

# Dairy Traceability · Traceability and quality control for dairy plants

A web app to record, paper-free and from a tablet or a computer, what happens in a cheese plant:
laboratory analyses, production sheets, raw material receiving and dispatch to agents.
Every product gets a **lot number** and can be traced end to end.
**Every record is signed with the operator's personal PIN**, so nobody can record on someone else's behalf.

> **Demo version.** All products, brands, suppliers, quality ranges and people's names
> are **fictitious** ("Demo Dairy" does not exist). The form codes (F-FRA, F-EMP…) are made up too.
> The project started as a professional internship at a real plant; this copy contains no data from that company.

[![Tests](https://github.com/McEsteban/trazabilidad-lactea/actions/workflows/pruebas.yml/badge.svg)](https://github.com/McEsteban/trazabilidad-lactea/actions/workflows/pruebas.yml)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-5-646CFF?logo=vite&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?logo=postgresql&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?logo=tailwindcss&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)

<p align="center"><img src="docs/pantallas.png" width="900" alt="Laboratory, PIN signature of the person recording and inventory by lot (demo data)"></p>

### Highlights
- **PIN signature per operator:** nothing is saved without the correct PIN. Lockout after several failed attempts.
- **Error-proof numeric fields:** letters cannot be typed on screen, and the server still rejects text such as `12abc`, `NaN` or `Infinity`.
- **Automatic lot number** built from product, brand, julian date and batch; nobody types it.
- **Records protected in the database:** they cannot be deleted or edited by accident, not even by the superuser.
- **PDF reports**, control charts (X̄‑R) and read-only views for **Power BI**.
- Designed for **tablets**: large buttons and a numeric keypad where it makes sense.

---

## 1. What it does, at a glance

| Tab | What it is for |
|---|---|
| **Laboratory** | Product analyses (pH, acidity, moisture, fat, salt, etc.) with a traffic light against each product's ranges. Control charts. |
| **Production** | Plant forms: Portioning (F-FRA), Packaging and Mozzarella (F-EMP), Bakery cheese (F-PAN), Smoked (F-AHU), Dehydration input/output (F-DES-E / F-DES-S) and **Pasteurization** (F-PAS). Each form generates the lot automatically. |
| **Receiving** | Raw material intake from **suppliers**, dispatch to production and stock. Also **agents**: dispatch product to an agent and receive returns. |
| **Inventory** | Daily movement per product and **traceability** of a lot (where it came from, where it went). |
| **Settings** (button with password) | Operators per area and **their PINs**, products per area, suppliers (with the products each one brings), agents. Every operator can change their own PIN here without being an administrator. |

There are also **PDF** reports (with the project logo) and a `powerbi/` folder with what the dashboards need.

### How the lot number is built
`[product 2 digits][brand 2][year 2][julian day 3][batch 1]` — for example, a lot from day 320 of 2026 ends in `26320` + the batch.
Pasteurization uses `PAS` + year + julian day + daily sequence (for example `PAS2632001`: year 26, day 320, first of the day).
The system generates it; nobody types it.

---

## 2. How it is built

```
trazabilidad-lactea/
├── backend/            Python API (FastAPI). One file per area: laboratorio.py, produccion.py,
│                       registros_produccion.py, materia_prima.py, agentes.py, proveedores.py,
│                       inventario.py, reportes.py (PDF), admin.py (Settings), chatbot.py, database.py,
│                       claves.py (PIN signature) and modelos.py (strict number validation)
├── frontend/           Screens in React + Vite + Tailwind (src/*.jsx). Opened from the browser.
├── database/           SQL scripts 01–20, installers (instalar.sh / instalar.ps1) and backups
├── powerbi/            Theme, DAX measures and connection for the Power BI dashboards
├── pruebas/            Automated tests (a simulated workday, security, load)
└── README.md           This file
```

**Technology:** React 18 + Vite 5 + Tailwind CSS 3 (screens) · Python + FastAPI (API) · PostgreSQL 16+ · ReportLab (PDF) · Power BI (reads read-only views).

```
 Browser (tablet/PC)  ──►  Frontend :5173  ──►  Backend :8000  ──►  PostgreSQL :5432  ◄──  Power BI
```

> The frontend looks for the backend on **the same machine, port 8000** (`http://<machine>:8000`). If the backend lives at another address, set it at build time with `VITE_API_URL` (for example `VITE_API_URL=https://api.my-plant.com npm run build`).
> That is why the usual setup is to install all three parts on a single server in the plant.

---

## 3. Step-by-step installation (new server)

### Requirements
- PostgreSQL 16 or later (with `postgres` superuser access)
- Python 3.10 or later
- Node.js 18 or later
- Ports **5173** (screens) and **8000** (API) open on the plant's internal network

### Step 1 · Database
From the `database/` folder:

**Linux / macOS**
```bash
export PGPASSWORD='postgres_user_password'
export TRAZA_APP_CLAVE='a_new_password_for_the_app'        # optional but recommended
export TRAZA_BI_CLAVE='a_new_password_for_power_bi'       # optional but recommended
./instalar.sh nueva
```

**Windows (PowerShell)**
```powershell
$env:PGPASSWORD = "postgres_user_password"
$env:TRAZA_APP_CLAVE = "a_new_password_for_the_app"
$env:TRAZA_BI_CLAVE  = "a_new_password_for_power_bi"
.\instalar.ps1 nueva
```
It creates the `trazabilidad` database, runs every script in the right order and applies the security script last.
If the database already exists it refuses to continue (so no data is deleted). (`new` works in place of `nueva`.)

### Step 2 · Backend (API)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate            # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
export TRAZA_DB_PASSWORD='the_traza_app_password'      # on Windows: $env:TRAZA_DB_PASSWORD = "..."
export TRAZA_ADMIN_CLAVE='settings_panel_password'
uvicorn main:app --host 0.0.0.0 --port 8000
```
Check in the browser: `http://<server>:8000/docs` should list the services.

### Step 3 · Frontend (screens)
```bash
cd frontend
npm install
npm run build
npx vite preview --host 0.0.0.0 --port 5173
```
Tablets open `http://<server>:5173`. (For development with live reload: `npm run dev`.)

### Step 4 · Give each operator a PIN
Go to **Settings** (admin password) → **Operators** → open each name → **Assign PIN** (4 to 8 digits).
Operators without a PIN are marked "No PIN" and cannot record. Hand each PIN over in person;
afterwards everyone can change theirs in Settings → "I'm an operator: change my PIN".

### Step 5 · Change the default passwords (required before using it in the plant)
| What | Factory value | How to change it |
|---|---|---|
| App user password (`traza_app`) | `traza_dev` | `TRAZA_APP_CLAVE` when installing, and the same one in the backend's `TRAZA_DB_PASSWORD` |
| Power BI password (`traza_bi`) | `cambiar_esta_clave` | `TRAZA_BI_CLAVE` when installing |
| Settings panel password | `admin-demo` | `TRAZA_ADMIN_CLAVE` when starting the backend |
| Allowed origins (CORS) | `*` (accepts any) | `TRAZA_CORS` (comma-separated list) with the real address of the screens |

---

## 4. Backend environment variables

| Variable | What for | Default |
|---|---|---|
| `TRAZA_DB_HOST` / `TRAZA_DB_PORT` | Where PostgreSQL is | `localhost` / `5432` |
| `TRAZA_DB_NAME` | Database name | `trazabilidad` |
| `TRAZA_DB_USER` / `TRAZA_DB_PASSWORD` | App user and password | `traza_app` / `traza_dev` |
| `TRAZA_DB_POOL` | Simultaneous database connections | `30` |
| `TRAZA_ADMIN_CLAVE` | Settings panel password | `admin-demo` |
| `TRAZA_CORS` | Addresses the app is accepted from (comma-separated) | `*` (any) |
| `TRAZA_MAX_CUERPO` | Maximum request size (bytes) | `1000000` (1 MB) |
| `TRAZA_MAX_POR_MINUTO` | Requests per minute per device | `1200` |
| `TRAZA_PIN_MAX_FALLOS` | Failed PIN attempts before the operator is locked | `5` |
| `TRAZA_PIN_BLOQUEO_SEG` | Lockout length in seconds | `300` (5 min) |

---

## 5. Day-to-day tasks

| I want to… | Where |
|---|---|
| Add or remove an **operator** | Settings → Operators |
| An operator **forgot their PIN** | Settings → Operators → their name → Reset PIN |
| **Change my own PIN** | Settings → "I'm an operator: change my PIN" (no administrator needed) |
| Change which **products** appear in each area | Settings → Products by area |
| Add a **supplier** or change the products it brings | Settings → Suppliers → "Products (n)" |
| Add an **agent** | Settings → Agents |
| Change the **ranges** of an analysis (pH, moisture…) | The `parametros_producto` table (see `database/04_laboratorio.sql`) |
| Get a **PDF** | PDF button next to each record in the history, or when saving a form |
| **Correct** a mistyped record | Records are protected. With a database administrator user: `SET traza.permitir_correccion='on';` and then the needed `UPDATE` |

---

## 6. Database: what each script does

They are installed in this order by `instalar.sh` / `instalar.ps1` (12, the security one, always last).

| Script | Contents |
|---|---|
| `01_schema_completo` | Base tables, functions and views |
| `02_datos_semilla` | Initial data. **Deletes what exists: never run it on a database with data** |
| `03_crear_usuario_app` | The `traza_app` user |
| `04_laboratorio` | Laboratory products and their (illustrative) ranges |
| `05_produccion` | Product catalog and production forms |
| `06_recepcion_despacho` | Raw material, suppliers, agents, receipts and dispatches |
| `07_limpieza` | Removes structures no longer in use |
| `08_configuracion` | Operators per area and admin panel |
| `09_powerbi` | Read-only views and the `traza_bi` user |
| `10_rendimiento` | Indexes |
| `11_lote_manual` | Support for a hand-typed lot (turned off) |
| `14_proveedores_de_ejemplo` | Fictitious suppliers and the products each one brings |
| `15_quitar_analogos` | Hides Classic Analog and Mozzarella Analog |
| `16_productos_de_recepcion` | Products that are only received |
| `17_pasteurizacion` | Pasteurization sheet |
| `19_carta_control_n_fijo` | Control charts with a fixed subgroup size |
| `20_claves_operarios` | Each operator's PIN; only its scrypt hash is stored |
| `12_seguridad` | Protects the records (they cannot be deleted or edited by accident) and limits `traza_app` to reading and inserting |

**Update a database that is already in use** (only the new scripts, never 02):
```bash
./instalar.sh actualizar 20          # runs 20 and then 12
```

### Backups
- Linux/macOS: `database/respaldo.sh` — keeps the last 30 copies in `~/trazabilidad_respaldos` (or `TRAZA_RESPALDOS`).
- Windows: `database/respaldo.ps1` — edit the first lines (PostgreSQL path, destination folder, password) and schedule it **once** in Task Scheduler, daily.
- Recommended: have the backup folder copied to another computer or to the cloud.

---

## 7. Power BI

The `powerbi/` folder contains:
- `conexion_PowerQuery.txt` — how to connect (server, database, `traza_bi` user, the 5 views).
- `medidas_DAX.txt` — measures ready to paste.
- `tema.json` — the project colors (View → Themes → Browse).
- `consultas_de_revision.sql` — queries to review the data before charting.

Power BI can only **read** (it modifies nothing). The views are: `vista_laboratorio_detalle`, `vista_produccion_balance`, `vista_mediciones_detalle`, `vista_agentes_resumen`, `vista_carta_control`.

---

## 8. Tests

With the backend running (`TRAZA_URL` if it is not on `localhost:8000`):

No database needed (seconds):
```bash
backend/.venv/Scripts/python -m unittest pruebas/test_claves_y_numeros.py -v   # Linux/macOS: backend/.venv/bin/python
```
Tests the PIN signature (correct, wrong, another operator's, no PIN, outside their area, lockout) and that
numbers reject letters, `NaN` and `Infinity`.

With the backend running and the **admin password** in `TRAZA_ADMIN_CLAVE` (the scripts assign
test PINs to the operators with `pruebas/claves_demo.py`):
```bash
python pruebas/simulacion_jornada.py        # a full plant workday, including impersonation attempts: none should fail
python pruebas/seguridad_inyeccion.py       # SQL injection and tampering attempts: nothing must be deleted
pip install httpx
python pruebas/prueba_de_carga.py 40 60     # load: 40 simultaneous users for 60 seconds
```
The tests create records and **change the operators' PINs** to test PINs: use them only on a test database.

---

## 9. Security (summary)

- The app connects as `traza_app`, which can only **read and insert** (not delete).
- Records are protected by triggers: correcting a value requires `traza.permitir_correccion='on'`.
- Every query is parameterized (tested against SQL injection).
- **Every record requires the PIN of the operator who signs it.** The PIN is stored only as a salted *scrypt* hash
  (it cannot be read or recovered), it is compared in constant time, and after 5 failed attempts that operator is
  locked for 5 minutes. The operator must also belong to the area where they record.
- Trivial PINs (`1111`, `1234`, `9876`…) are rejected.
- Numbers are validated twice: the screen does not allow letters and the server rejects `NaN`, `Infinity` and text.
- The Settings panel requires the admin password on every operation.
- There are limits on request size and requests per minute.
- It is meant for the plant's internal network. To expose it to the internet, use HTTPS and restrict `TRAZA_CORS`.

---

## 10. Features turned off on purpose (do not delete them)

| Feature | Status | To turn it on |
|---|---|---|
| Classic Analog / Mozzarella Analog (F-ANA form) | Hidden | `UPDATE tipos_produccion SET activo = true WHERE …` |
| Hand-typed lot (`lote_manual`) | Off | Used by Classic Analog |
| `alertas` table and its triggers | Exist, no screen | Described in the project document |

---

## 11. Ideas for what's next

- Export to an ERP (format to be defined).
- Sample Power BI dashboards with demo data (`pruebas/datos_demo.py` generates months of data).
- Product photos in the catalog.

---

## 12. Troubleshooting

| Symptom | What to check |
|---|---|
| The screen opens but loads no data | Is the backend running? Open `http://<server>:8000/docs`. The frontend always looks for the backend on the same machine, port 8000. |
| The backend says "password authentication failed" | `TRAZA_DB_PASSWORD` does not match the `traza_app` password. |
| Nothing shows up on the tablet | Firewall: open ports 5173 and 8000. Start with `--host 0.0.0.0`. |
| "CORS" in the browser console | Add the address of the screens to `TRAZA_CORS`. |
| Settings says "Incorrect admin password" | Check the `TRAZA_ADMIN_CLAVE` the backend was started with. |
| "… does not have a PIN yet" | Assign one in Settings → Operators. |
| "Too many attempts" | Wait 5 minutes (or what `TRAZA_PIN_BLOQUEO_SEG` says) or restart the backend. |
| Error when correcting/deleting a record | That is the protection (script 12). See section 5, "Correct a mistyped record". |
| `instalar` says the database already exists | Correct: use `actualizar <numbers>`, never `nueva`, on a database with data. |

---

*Author: Esteban Mayorga Castro · 2026*
