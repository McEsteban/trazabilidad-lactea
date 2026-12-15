#!/usr/bin/env bash
# Trazabilidad Láctea · Respaldo de la base de datos (Linux/macOS). Conserva las últimas 30 copias.
set -euo pipefail
DESTINO="${TRAZA_RESPALDOS:-$HOME/trazabilidad_respaldos}"; BASE="${TRAZA_DB_NAME:-trazabilidad}"; GUARDAR=30
mkdir -p "$DESTINO"
ARCHIVO="$DESTINO/trazabilidad_$(date +%Y-%m-%d_%H-%M).backup"
pg_dump ${TRAZA_DB_HOST:+-h "$TRAZA_DB_HOST"} -U "${PGUSER:-postgres}" -F c -f "$ARCHIVO" "$BASE"   # la clave: variable PGPASSWORD o archivo ~/.pgpass
[ "$(stat -c%s "$ARCHIVO" 2>/dev/null || stat -f%z "$ARCHIVO")" -gt 10000 ] || { echo "El respaldo FALLÓ" >&2; exit 1; }
ls -1t "$DESTINO"/trazabilidad_*.backup | tail -n +$((GUARDAR+1)) | xargs -r rm -f
echo "Respaldo listo: $ARCHIVO"
