# Arquitectura (GCP, cloud nativa)

| Capa | Servicio |
|---|---|
| Web | Next.js en Cloud Run + Cloud CDN + Load Balancer + Cloud Armor |
| API | FastAPI (monolito modular) en Cloud Run |
| Extracción | Cloud Run Jobs + Cloud Scheduler (una tarea por tienda) |
| Eventos | Pub/Sub (`precios`, `productos-nuevos`, `pedido.*`) |
| Transaccional | Cloud SQL PostgreSQL + PostGIS |
| Historial / B2B | BigQuery (suscripción Pub/Sub → BigQuery) |
| Búsqueda | Typesense Cloud |
| Tiempo real delivery | Firestore |
| Auth | Identity Platform / Firebase Auth |
| Secretos | Secret Manager |
| IaC / CI | Terraform + GitHub Actions (Workload Identity Federation) |

Principios: contenedores sin estado, todo como código, comunicación por eventos,
escala a cero en jobs/workers, observabilidad con OpenTelemetry.
