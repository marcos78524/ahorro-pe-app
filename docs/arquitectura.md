# Arquitectura (MVP en un servidor)

```
Internet ──► Caddy (HTTPS) ──► web (Next.js) ──► api (FastAPI) ──► Postgres + Typesense
                                                     ▲
              cron 5:00 y 13:00 ── pipeline.sh: scrapers → normalizer (IA) → indexer
```

| Capa | Componente | Notas |
|---|---|---|
| Entrada | Caddy | HTTPS automático (Let's Encrypt), compresión |
| Web | Next.js | ISR cada 10 min: rápido y bueno para SEO |
| API | FastAPI (monolito modular) | Interna: solo la usa la web |
| Extracción | `services/scrapers` | Una pasada por todas las tiendas activas |
| IA | `services/normalizer` | Claude Haiku o Gemini Flash-Lite, por lotes y con caché |
| Transaccional | PostgreSQL + PostGIS | Catálogo, historial diario, zonas y pedidos |
| Búsqueda | Typesense | Tolerante a errores de tipeo, filtros por tienda y marca |
| Tareas | cron del servidor | `deploy/pipeline.sh` y `deploy/backup.sh` |
| Secretos | `.env.prod` | Solo en el servidor, nunca en git |

Principios: todo en contenedores, solo los puertos 80/443 abiertos, tareas que se apagan al
terminar, respaldos diarios y despliegue con `git pull` + `docker compose up -d --build`.
