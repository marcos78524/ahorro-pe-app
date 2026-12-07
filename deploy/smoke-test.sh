#!/usr/bin/env bash
# Prueba rápida de que todo responde.  Uso:  ./deploy/smoke-test.sh [URL]
# Sin URL prueba http://localhost (en el mismo servidor).
set -uo pipefail
cd "$(dirname "$0")/.."
URL="${1:-http://localhost}"
DC="docker compose -f docker-compose.prod.yml --env-file .env.prod"
ok=0; fail=0
check() { if eval "$2" >/dev/null 2>&1; then echo "OK    $1"; ok=$((ok+1)); else echo "FALLA $1"; fail=$((fail+1)); fi; }

check "contenedores encendidos" "[ \$($DC ps --status running -q | wc -l) -ge 5 ]"
check "API /health"            "$DC exec -T api python -c \"import urllib.request;urllib.request.urlopen('http://localhost:8080/health')\""
check "API /modules"           "$DC exec -T api python -c \"import urllib.request,json;assert json.load(urllib.request.urlopen('http://localhost:8080/modules'))\""
check "búsqueda con resultados" "$DC exec -T api python -c \"import urllib.request,json;assert json.load(urllib.request.urlopen('http://localhost:8080/search?q=leche'))['found']>0\""
check "web responde ($URL)"     "curl -fsS -o /dev/null $URL"
check "web muestra módulos"     "curl -fsS $URL | grep -qi supermercado"
check "web búsqueda"            "curl -fsS '$URL/buscar?q=leche' | grep -qi leche"

echo "---- $ok OK, $fail con falla"
[ "$fail" -eq 0 ]
