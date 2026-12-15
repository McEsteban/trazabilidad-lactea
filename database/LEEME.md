# Database · script order

Normally you **don't run them by hand**: `instalar.ps1` / `instalar.sh` run them in the right order
(see the main README). This table is for reference.

From 04 onwards they can be repeated without losing data. **02 is never** run on a database with data.

| Script | What it does |
|---|---|
| `01_schema_completo.sql` | Base tables, types and triggers (processes, lots, measurements, alerts, suppliers, operators) |
| `02_datos_semilla.sql` | Initial catalogs and 3 sample operators. **Stops if the database already has data** (uses TRUNCATE) |
| `03_crear_usuario_app.sql` | The `traza_app` user and its permissions |
| `04_laboratorio.sql` | Laboratory products with **illustrative** ranges (pH, moisture, salt…) and sensory descriptions |
| `05_produccion.sql` | Sample product catalog with packaging and shelf life, automatic lot, areas, types and forms |
| `06_recepcion_despacho.sql` | Raw material receiving and dispatch, agents and inbound/outbound documents |
| `07_limpieza.sql` | Removes old structures, only if they are empty |
| `08_configuracion.sql` | Sample operators per area (Laboratory, Receiving and the Production areas) |
| `09_powerbi.sql` | Read-only views and the `traza_bi` user for Power BI |
| `10_rendimiento.sql` | Indexes so the app stays fast with months of records |
| `11_lote_manual.sql` | Hand-typed lot for products with no code in the catalog (Classic Analog) |
| `14_proveedores_de_ejemplo.sql` | Fictitious suppliers (North, South, East Supplier…) and which product each one brings |
| `15_quitar_analogos.sql` | Hides the analogs from Production (deletes nothing) |
| `16_productos_de_recepcion.sql` | Products that are only received (butter, yogurts, dulce de leche…) |
| `17_pasteurizacion.sql` | Pasteurization sheet (F-PAS) with its lot `PAS` + year + julian day + sequence |
| `19_carta_control_n_fijo.sql` | Control charts with a fixed subgroup size per product and test |
| `20_claves_operarios.sql` | Columns for **each operator's PIN**: only the scrypt hash is stored, never the PIN |
| `12_seguridad.sql` | **Always last.** Record protection and minimum permissions |

`consultas_powerbi.sql` is not part of the install: it holds queries to review the data and the Power BI views.

## 12_seguridad.sql — protection against data loss
- The app (`traza_app`) can only **read and insert**. It can only modify operators (activate/deactivate, change PIN), suppliers and agents.
- Quality and production records have a **lock in the database**: `DELETE`, `UPDATE` and `TRUNCATE` cannot touch them, not even as `postgres`. To correct a value on purpose, in the same session:
  `SET traza.permitir_correccion = 'on';` → correction → `RESET traza.permitir_correccion;`
- Power BI (`traza_bi`) only reads the views. Each query has a 30 s limit.

## Backups
- **Windows:** `respaldo.ps1` (adjust the PostgreSQL path, destination folder and password). Schedule it in *Task Scheduler*: "Start a program" → `powershell.exe -ExecutionPolicy Bypass -File <folder>\respaldo.ps1`, daily. It keeps the last 30 copies.
- **Linux/macOS:** `respaldo.sh` with `cron`.
- Copy the backups to another machine or the cloud, and **test a restore** before you need it (pgAdmin → right-click an empty database → *Restore*).
