# Ahorro PE — Comparador de precios modular para Perú

Comparador de precios con módulos por vertical (supermercado, gas, bebés, tecnología…)
y delivery en los módulos que lo activan. Corre completo en **un solo servidor con Docker**
(~US$10–20 al mes).

## Estructura

```
ahorro-pe-app/
├── apps/
│   ├── api/                 # FastAPI — monolito modular (núcleo + módulos + pedidos)
│   │   ├── app/core/        # catálogo, búsqueda, eventos, registro de módulos, indexador
│   │   ├── app/modules/     # un directorio por módulo con su module.yaml
│   │   ├── app/orders/      # pedidos y delivery
│   │   └── migrations/      # SQL (PostgreSQL + PostGIS)
│   └── web/                 # Next.js (ISR para SEO)
├── services/
│   ├── scrapers/            # extracción de precios (conector VTEX)
│   └── normalizer/          # IA: título -> marca, tamaño, pack (por lotes)
├── deploy/                  # Caddy, cron, pipeline, respaldos, prueba automática, datos demo
├── docs/                    # arquitectura, módulos y guía de despliegue
├── docker-compose.yml       # desarrollo: Postgres + Typesense
└── docker-compose.prod.yml  # servidor: todo el sistema
```

## Desarrollo local

Requisitos: Docker Desktop, Python 3.12, Node 20.

```bash
cp .env.example .env
make up          # Postgres + Typesense
make migrate     # crea las tablas
make api         # http://localhost:8000/docs
make web         # http://localhost:3000
make scrape RETAILER=demo
make normalize   # IA sobre productos pendientes (máx. 50)
make index       # Postgres -> buscador
```

## Despliegue

Paso a paso (prueba en tu PC y luego en el VPS): [docs/despliegue-vps.md](docs/despliegue-vps.md)

Datos reales por módulo (ejemplo Bebés: Plaza Vea, Wong, Metro): [docs/datos-reales.md](docs/datos-reales.md)

## Flujo de datos

1. **cron** ejecuta `deploy/pipeline.sh` a las 5:00 y 13:00 (hora de Lima).
2. **scrapers** guarda en Postgres el precio actual (`listing`) y el resumen del día (`price_daily`).
3. **normalizer** pasa por la IA solo los productos nuevos o con título cambiado y los
   enlaza a un producto canónico, para comparar el mismo producto entre tiendas.
4. **indexer** copia los productos a Typesense para la búsqueda.
5. La **web** consulta la API; los módulos con delivery usan `/orders`.

## Normalizador IA

`LLM_PROVIDER=anthropic` (Claude Haiku) o `LLM_PROVIDER=gemini` (Gemini Flash-Lite).
Antes de producción ejecuta `services/normalizer/eval/evaluate.py` con 300–500 títulos
reales etiquetados y elige el modelo más barato que supere tu umbral de aciertos.

## Aviso legal

Respeta `robots.txt`, términos de uso y límites de frecuencia de cada tienda; cumple la
Ley 29733 (datos personales) y las normas de Indecopi/SUNAT para la venta con delivery.
