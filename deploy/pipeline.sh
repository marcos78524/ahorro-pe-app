#!/usr/bin/env bash
# Ronda completa: extraer precios -> normalizar con IA -> actualizar el buscador.
# La ejecuta cron (deploy/crontab). Manual:  ./deploy/pipeline.sh
set -uo pipefail
cd "$(dirname "$0")/.."
DC="docker compose -f docker-compose.prod.yml --env-file .env.prod"
log() { echo "$(date '+%F %T') $*"; }

log "1/3 extracción"
$DC run --rm scrapers || log "AVISO: alguna tienda falló (se sigue con lo extraído)"
log "2/3 normalización IA"
$DC run --rm normalizer || log "AVISO: falló la normalización"
log "3/3 indexación"
$DC run --rm indexer || { log "ERROR: falló el indexador"; exit 1; }
log "listo"
