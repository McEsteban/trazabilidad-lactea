# Base de datos · orden de los scripts

Lo normal es **no correrlos a mano**: `instalar.ps1` / `instalar.sh` los ejecutan en el orden correcto
(ver el README principal). Esta tabla es de consulta.

Del 04 en adelante se pueden repetir sin perder datos. El **02 nunca** se corre en una base con datos.

| Script | Qué hace |
|---|---|
| `01_schema_completo.sql` | Tablas, tipos y triggers base (procesos, lotes, mediciones, alertas, proveedores, operarios) |
| `02_datos_semilla.sql` | Catálogos iniciales y 3 operarios de ejemplo. **Se detiene si la base ya tiene datos** (usa TRUNCATE) |
| `03_crear_usuario_app.sql` | Usuario `traza_app` y sus permisos |
| `04_laboratorio.sql` | Productos de laboratorio con rangos **ilustrativos** (pH, humedad, sal…) y descripciones sensoriales |
| `05_produccion.sql` | Catálogo de productos de ejemplo con empaque y vida útil, lote automático, áreas, tipos y formularios |
| `06_recepcion_despacho.sql` | Recepción y despacho de materia prima, agentes y documentos de entrada/salida |
| `07_limpieza.sql` | Retira estructuras viejas, solo si están vacías |
| `08_configuracion.sql` | Operarios de ejemplo por área (Laboratorio, Recepción y las áreas de Producción) |
| `09_powerbi.sql` | Vistas de solo lectura y usuario `traza_bi` para Power BI |
| `10_rendimiento.sql` | Índices para que la app siga rápida con meses de registros |
| `11_lote_manual.sql` | Lote digitado a mano para productos sin código en el catálogo (Análogo Clásico) |
| `14_proveedores_de_ejemplo.sql` | Proveedores ficticios (Proveedor Norte, Sur, Este…) y qué producto trae cada uno |
| `15_quitar_analogos.sql` | Oculta los análogos de Producción (no borra nada) |
| `16_productos_de_recepcion.sql` | Productos que solo se reciben (mantequilla, yogures, dulce de leche…) |
| `17_pasteurizacion.sql` | Hoja de Pasteurización (F-PAS) con su lote `PAS` + año + día juliano + consecutivo |
| `19_carta_control_n_fijo.sql` | Cartas de control con tamaño de subgrupo fijo por producto y prueba |
| `20_claves_operarios.sql` | Columnas de la **clave (PIN) de cada operario**: solo se guarda la huella scrypt, nunca la clave |
| `12_seguridad.sql` | **Siempre al final.** Protección de los registros y permisos mínimos |

`consultas_powerbi.sql` no es de instalación: son consultas para revisar los datos y las vistas de Power BI.

## 12_seguridad.sql — protección contra pérdida de datos
- La app (`traza_app`) solo puede **leer e insertar**. Solo puede modificar operarios (activar/desactivar, cambiar clave), proveedores y agentes.
- Los registros de calidad y producción llevan un **seguro en la base**: ni `DELETE`, `UPDATE` ni `TRUNCATE` los tocan, ni siquiera con `postgres`. Para corregir un dato a propósito, en la misma sesión:
  `SET traza.permitir_correccion = 'on';` → corrección → `RESET traza.permitir_correccion;`
- Power BI (`traza_bi`) solo lee las vistas. Cada consulta tiene un máximo de 30 s.

## Respaldos
- **Windows:** `respaldo.ps1` (ajuste ruta de PostgreSQL, carpeta de destino y clave). Prográmelo en el *Programador de tareas*: «Iniciar un programa» → `powershell.exe -ExecutionPolicy Bypass -File <carpeta>\respaldo.ps1`, diario. Guarda las últimas 30 copias.
- **Linux/macOS:** `respaldo.sh` con `cron`.
- Copie los respaldos a otro equipo o a la nube, y **pruebe una restauración** antes de necesitarla (pgAdmin → clic derecho sobre una base vacía → *Restore*).
