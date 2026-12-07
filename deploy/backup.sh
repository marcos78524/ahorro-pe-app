#!/usr/bin/env bash
# Respaldo diario de Postgres en ./backups (guarda 14 días).
# Copia también los respaldos fuera del VPS (ver docs/despliegue-vps.md).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
FILE="backups/ahorro-$(date +%F).sql.gz"
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T postgres \
  pg_dump -U ahorro -d ahorro | gzip > "$FILE"
find backups -name 'ahorro-*.sql.gz' -mtime +14 -delete
echo "respaldo: $FILE ($(du -h "$FILE" | cut -f1))"
