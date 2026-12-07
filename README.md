# Ahorro PE — Comparador de precios modular para Perú

Monorepo cloud nativo (Google Cloud) para un comparador de precios con módulos por vertical
(supermercado, gas, bebés, tecnología…) y delivery en los módulos que lo activan.

## Estructura

```
ahorro-pe/
├── apps/
│   ├── api/                 # FastAPI — monolito modular (núcleo + módulos + pedidos)
│   │   ├── app/core/        # catálogo, búsqueda, eventos, registro de módulos
│   │   ├── app/modules/     # un directorio por módulo con su module.yaml
│   │   ├── app/orders/      # pedidos, franjas, despacho (módulos con delivery)
│   │   └── migrations/      # SQL (Cloud SQL PostgreSQL + PostGIS)
│   └── web/                 # Next.js (SSR/ISR para SEO)
├── services/
│   ├── scrapers/            # Cloud Run Jobs: conectores VTEX / HTML
│   └── normalizer/          # Worker IA: título -> JSON estructurado (Pub/Sub push)
├── infra/terraform/         # Cloud Run, Cloud SQL, Pub/Sub, BigQuery, Scheduler
├── .github/workflows/       # CI + despliegue a Cloud Run
├── docs/                    # arquitectura y guía de módulos
└── docker-compose.yml       # entorno local: Postgres+PostGIS, Typesense, Pub/Sub emulator
```

## Arranque local

Requisitos: Docker, Python 3.12, Node 20, (opcional) `gcloud` y Terraform.

```bash
cp .env.example .env
make up          # levanta postgres, typesense y el emulador de Pub/Sub
make migrate     # crea las tablas
make api         # http://localhost:8000/docs
make web         # http://localhost:3000
make scrape RETAILER=demo   # ejecuta un conector
```

## Despliegue

- **MVP en un VPS (~US$10–20 al mes):** [docs/despliegue-vps.md](docs/despliegue-vps.md)
- **Google Cloud (cuando haya tráfico):** `infra/terraform`

## Flujo de datos

1. **Cloud Scheduler** dispara el **Cloud Run Job** `scrapers` (una tarea por tienda).
2. El conector guarda/actualiza `listing` y el precio actual en Postgres y publica:
   - `precios` → suscripción directa a **BigQuery** (historial completo, datos B2B).
   - `productos-nuevos` → **normalizer** (IA) → atributos estructurados + producto canónico.
3. El **indexador** (en la API) sincroniza Typesense para la búsqueda.
4. La **web** consulta la API; los módulos con delivery usan `/orders`.

## Normalizador IA

`services/normalizer` soporta dos proveedores vía Vertex AI (`LLM_PROVIDER=claude|gemini`).
El modelo se configura con `LLM_MODEL`. Antes de producción ejecuta
`services/normalizer/eval/evaluate.py` con 300–500 títulos reales etiquetados y elige
el modelo más barato que supere tu umbral de aciertos.

## Aviso legal

Respeta `robots.txt`, términos de uso y límites de frecuencia de cada tienda; cumple la
Ley 29733 (datos personales) y las normas de Indecopi/SUNAT para la venta con delivery.
