#!/usr/bin/env bash
# Dairy Traceability · Database installer (Linux/macOS). The Windows equivalent is instalar.ps1.
#
#   ./instalar.sh nueva                    New database: creates the "trazabilidad" database and runs EVERY script in the right order.
#   ./instalar.sh actualizar 20   Existing database: runs only the given scripts (by number) and then 12.
#   ("new" and "update" also work in place of "nueva" and "actualizar".)
#
# Optional variables:
#   PGHOST, PGPORT, PGUSER (default postgres) and PGPASSWORD   how to connect to PostgreSQL (needs a superuser)
#   TRAZA_DB_NAME        database name (default trazabilidad)
#   TRAZA_APP_CLAVE      new password for the traza_app user (the one the backend uses)
#   TRAZA_BI_CLAVE       new password for the traza_bi user (the one Power BI uses)
set -euo pipefail
cd "$(dirname "$0")"
BASE="${TRAZA_DB_NAME:-trazabilidad}"; export PGUSER="${PGUSER:-postgres}"
export PGOPTIONS="${PGOPTIONS:-} -c client_min_messages=warning"      # no "does not exist, skipping" notices
PSQL=(psql -v ON_ERROR_STOP=1 -q -X)
correr() { echo "  → $1"; "${PSQL[@]}" -d "$BASE" -f "$1" >/dev/null; }
script() { ls "$1"_*.sql 2>/dev/null | head -n1; }

MODO="${1:-}"; shift || true
case "$MODO" in
  nueva|new)
    if "${PSQL[@]}" -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='$BASE'" | grep -q 1; then
      echo "The database '$BASE' already exists. To avoid losing data, use: ./instalar.sh actualizar <numbers>" >&2; exit 1
    fi
    "${PSQL[@]}" -d postgres -c "CREATE DATABASE \"$BASE\" ENCODING 'UTF8' TEMPLATE template0;"
    echo "Database '$BASE' created. Running scripts:"
    for n in 01 02 03 04 05 06 07 08 09 10 11 14 15 16 17 19 20; do correr "$(script $n)"; done ;;
  actualizar|update)
    [ "$#" -gt 0 ] || { echo "Give the script numbers to run, for example: ./instalar.sh actualizar 20" >&2; exit 1; }
    for n in "$@"; do [ "$n" = "12" ] || correr "$(script "$(printf '%02d' "$((10#$n))")")"; done ;;
  *) sed -n '2,13p' "$0"; exit 1 ;;
esac
correr "$(script 12)"        # security: always last
[ -z "${TRAZA_APP_CLAVE:-}" ] || "${PSQL[@]}" -d "$BASE" -c "ALTER ROLE traza_app PASSWORD '${TRAZA_APP_CLAVE//\'/\'\'}'"
[ -z "${TRAZA_BI_CLAVE:-}" ]  || "${PSQL[@]}" -d "$BASE" -c "ALTER ROLE traza_bi PASSWORD '${TRAZA_BI_CLAVE//\'/\'\'}'"
echo "Done. Database '$BASE' is up to date."
