#!/usr/bin/env bash
# Trazabilidad Láctea · Instalador de la base de datos (Linux/macOS). El equivalente para Windows es instalar.ps1.
#
#   ./instalar.sh nueva                    Base nueva: crea la base "trazabilidad" y corre TODOS los scripts en el orden correcto.
#   ./instalar.sh actualizar 20   Base que ya existe: corre solo los scripts indicados (por su número) y luego 12.
#
# Variables opcionales:
#   PGHOST, PGPORT, PGUSER (por defecto postgres) y PGPASSWORD   cómo conectarse a PostgreSQL (necesita un superusuario)
#   TRAZA_DB_NAME        nombre de la base (por defecto trazabilidad)
#   TRAZA_APP_CLAVE      clave nueva para el usuario traza_app (la que usa el backend)
#   TRAZA_BI_CLAVE       clave nueva para el usuario traza_bi (la que usa Power BI)
set -euo pipefail
cd "$(dirname "$0")"
BASE="${TRAZA_DB_NAME:-trazabilidad}"; export PGUSER="${PGUSER:-postgres}"
export PGOPTIONS="${PGOPTIONS:-} -c client_min_messages=warning"      # sin avisos de "no existe, se omite"
PSQL=(psql -v ON_ERROR_STOP=1 -q -X)
correr() { echo "  → $1"; "${PSQL[@]}" -d "$BASE" -f "$1" >/dev/null; }
script() { ls "$1"_*.sql 2>/dev/null | head -n1; }

MODO="${1:-}"; shift || true
case "$MODO" in
  nueva)
    if "${PSQL[@]}" -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='$BASE'" | grep -q 1; then
      echo "La base '$BASE' ya existe. Para no perder datos, use: ./instalar.sh actualizar <números>" >&2; exit 1
    fi
    "${PSQL[@]}" -d postgres -c "CREATE DATABASE \"$BASE\" ENCODING 'UTF8' TEMPLATE template0;"
    echo "Base '$BASE' creada. Corriendo scripts:"
    for n in 01 02 03 04 05 06 07 08 09 10 11 14 15 16 17 19 20; do correr "$(script $n)"; done ;;
  actualizar)
    [ "$#" -gt 0 ] || { echo "Indique los números de script a correr, por ejemplo: ./instalar.sh actualizar 20" >&2; exit 1; }
    for n in "$@"; do [ "$n" = "12" ] || correr "$(script "$(printf '%02d' "$((10#$n))")")"; done ;;
  *) sed -n '2,13p' "$0"; exit 1 ;;
esac
correr "$(script 12)"        # seguridad: siempre al final
[ -z "${TRAZA_APP_CLAVE:-}" ] || "${PSQL[@]}" -d "$BASE" -c "ALTER ROLE traza_app PASSWORD '${TRAZA_APP_CLAVE//\'/\'\'}'"
[ -z "${TRAZA_BI_CLAVE:-}" ]  || "${PSQL[@]}" -d "$BASE" -c "ALTER ROLE traza_bi PASSWORD '${TRAZA_BI_CLAVE//\'/\'\'}'"
echo "Listo. Base '$BASE' al día."
