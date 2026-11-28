#!/usr/bin/env bash
# Back up local SQLite data and (optionally) dump Postgres.
set -euo pipefail
TS=$(date +%Y%m%d_%H%M%S)
OUT="backups/$TS"
mkdir -p "$OUT"
cp -r data "$OUT/" 2>/dev/null || true
if [ -n "${DB_URL:-}" ]; then
  pg_dump "$DB_URL" -Fc -f "$OUT/postgres.dump" 2>/dev/null || true
fi
echo "Backup written to $OUT"