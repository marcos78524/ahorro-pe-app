# Despliegue de Ahorro PE en Google Cloud (entorno dev)

Los comandos son para **PowerShell en Windows**, ejecutados desde la carpeta `ahorro-pe`.
Tiempo estimado la primera vez: 1–2 horas.

## 0. Requisitos (una sola vez)

1. Cuenta de Google Cloud con **facturación activa**.
   Crea una **alerta de presupuesto** (por ejemplo, US$30) en *Facturación → Presupuestos*.
2. Instala:
   - [Google Cloud CLI](https://cloud.google.com/sdk/docs/install)
   - [Terraform](https://developer.hashicorp.com/terraform/install) 1.6 o superior
   - [Docker Desktop](https://www.docker.com/products/docker-desktop/)
   - [Cloud SQL Auth Proxy](https://cloud.google.com/sql/docs/postgres/sql-proxy#install) (`cloud-sql-proxy.exe`)
3. Un buscador **Typesense**. Elige una opción:
   - **Typesense Cloud** (la más simple): crea un clúster pequeño y anota el *host* y la *Admin API key*.
   - **VM propia:** una e2-small con Docker, puerto 8108. En ese caso usa `typesense_port = 8108` y `typesense_protocol = "http"`.

## 1. Crear el proyecto de GCP

```powershell
gcloud auth login
gcloud auth application-default login
$PROJECT = "ahorro-pe-dev-123"        # debe ser único en todo Google Cloud
gcloud projects create $PROJECT
gcloud billing accounts list           # copia el ID de tu cuenta de facturación
gcloud billing projects link $PROJECT --billing-account=XXXXXX-XXXXXX-XXXXXX
gcloud config set project $PROJECT
```

**Para usar Claude en Vertex AI:** ve a *Vertex AI → Model Garden*, busca **Claude Haiku** y pulsa *Habilitar*.
Si prefieres Gemini, pon `LLM_PROVIDER=gemini` y un modelo Gemini en `llm_model`.

## 2. Configurar Terraform

Edita `infra/terraform/envs/dev.tfvars`:
- `project_id`: tu proyecto.
- `typesense_host`: el host de Typesense, sin `https://`.

## 3. Primera fase: registro, base de datos y secretos

Los servicios de Cloud Run necesitan imágenes y secretos antes de poder crearse, así que primero se crea solo la base.

```powershell
cd infra/terraform
terraform init
terraform apply -var-file="envs/dev.tfvars" `
  -target="google_artifact_registry_repository.repo" `
  -target="google_sql_database.db" `
  -target="google_secret_manager_secret.database_url" `
  -target="google_secret_manager_secret.typesense_key"
cd ../..
```

Crear Cloud SQL tarda unos 10 minutos.

## 4. Usuario de base de datos y secretos

```powershell
$REGION = "southamerica-west1"
$DBPASS = -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 24 | % {[char]$_})
gcloud sql users create ahorro --instance=ahorro-dev-pg --password=$DBPASS
$CONN = gcloud sql instances describe ahorro-dev-pg --format="value(connectionName)"

# DATABASE_URL vía socket de Cloud SQL (sin salto de línea al final)
Set-Content -NoNewline -Path secreto.tmp -Value "postgresql://ahorro:$DBPASS@/ahorro?host=/cloudsql/$CONN"
gcloud secrets versions add ahorro-dev-database-url --data-file=secreto.tmp

Set-Content -NoNewline -Path secreto.tmp -Value "TU_ADMIN_KEY_DE_TYPESENSE"
gcloud secrets versions add ahorro-dev-typesense-key --data-file=secreto.tmp
Remove-Item secreto.tmp
```

Guarda `$DBPASS` en tu gestor de contraseñas: lo necesitarás para las migraciones.

## 5. Crear las tablas (migraciones)

En **otra ventana** de PowerShell, abre el túnel a Cloud SQL y déjalo corriendo:

```powershell
cloud-sql-proxy.exe TU_CONNECTION_NAME --port 5433
```

En la ventana original, ejecuta la migración. Usa `psql` desde Docker, así no tienes que instalarlo:

```powershell
Get-Content apps/api/migrations/001_init.sql -Raw |
  docker run --rm -i postgres:16 psql "postgresql://ahorro:$DBPASS@host.docker.internal:5433/ahorro"
```

Cuando termine, cierra el proxy.

## 6. Construir y subir las imágenes

```powershell
$REG = "$REGION-docker.pkg.dev/$PROJECT/ahorro"
gcloud auth configure-docker "$REGION-docker.pkg.dev" --quiet
foreach ($c in @(@("api","apps/api"), @("web","apps/web"), @("normalizer","services/normalizer"), @("scrapers","services/scrapers"))) {
  docker build -t "$REG/$($c[0]):latest" $c[1]
  docker push "$REG/$($c[0]):latest"
}
```

## 7. Segunda fase: todo lo demás

```powershell
cd infra/terraform
terraform apply -var-file="envs/dev.tfvars"
terraform output web_url
cd ../..
```

Abre la URL de `web_url`. Para revisar la API, abre `<api_url>/health`; debe responder `{"ok": true}`.
La web se verá vacía hasta que cargues datos (paso 8).

## 8. Cargar los primeros precios

1. En `services/scrapers/retailers.yaml`, activa una tienda (`enabled: true`).
   Antes revisa sus términos de uso y su `robots.txt`.
2. Pon `retailer_count` en `dev.tfvars` igual al número de tiendas activas.
3. Pon los dominios de esas tiendas en `allowed_retail_hosts`.
4. Reconstruye y sube la imagen de scrapers (paso 6, solo `scrapers`) y vuelve a correr `terraform apply`.
5. Ejecuta la extracción a mano y luego el indexador:

```powershell
gcloud run jobs execute ahorro-dev-scrapers --region $REGION --wait
gcloud run jobs execute ahorro-dev-indexer --region $REGION --wait
```

A partir de aquí, **Cloud Scheduler** corre la extracción a las 5:00 y 13:00 (hora de Lima) y el indexador una hora después.
El normalizador con IA se activa solo con los productos nuevos.

## 9. Despliegue automático con GitHub Actions (opcional, recomendado)

Sube el proyecto a un repositorio de GitHub y conecta GCP **sin llaves JSON**, con Workload Identity Federation:

```powershell
$REPO = "tu-usuario/ahorro-pe"
$PNUM = gcloud projects describe $PROJECT --format="value(projectNumber)"
gcloud iam workload-identity-pools create github --location=global
gcloud iam workload-identity-pools providers create-oidc github --location=global `
  --workload-identity-pool=github --issuer-uri="https://token.actions.githubusercontent.com" `
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" `
  --attribute-condition="assertion.repository=='$REPO'"
gcloud iam service-accounts create github-deploy
$SA = "github-deploy@$PROJECT.iam.gserviceaccount.com"
foreach ($r in "roles/run.admin","roles/artifactregistry.writer","roles/iam.serviceAccountUser") {
  gcloud projects add-iam-policy-binding $PROJECT --member="serviceAccount:$SA" --role=$r
}
gcloud iam service-accounts add-iam-policy-binding $SA --role=roles/iam.workloadIdentityUser `
  --member="principalSet://iam.googleapis.com/projects/$PNUM/locations/global/workloadIdentityPools/github/attribute.repository/$REPO"
```

En GitHub, ve a *Settings → Secrets and variables → Actions → Variables* y crea:

| Variable | Valor |
|---|---|
| `GCP_PROJECT` | tu proyecto |
| `GCP_WIF_PROVIDER` | `projects/<PNUM>/locations/global/workloadIdentityPools/github/providers/github` |
| `GCP_DEPLOY_SA` | `github-deploy@<proyecto>.iam.gserviceaccount.com` |

Desde entonces, cada `git push` a `main` construye y despliega todo.
Terraform ignora la etiqueta de imagen, así que no deshace esos despliegues.

## 10. Dominio propio (ahorro.pe)

El mapeo de dominios de Cloud Run no está disponible en todas las regiones. Las opciones más simples son:
- **Firebase Hosting** con un *rewrite* hacia el servicio `ahorro-dev-web`; incluye SSL gratis.
- **Cloudflare** delante, con un Load Balancer de GCP. Esto sale más caro y conviene en producción.

## Costos y cómo apagarlo

- **Fijo:** Cloud SQL `db-f1-micro` (lo más barato) más Typesense.
- **Casi gratis con poco tráfico:** Cloud Run, Pub/Sub, Scheduler y BigQuery.
- **IA:** se cobra por producto nuevo. Los títulos ya procesados quedan en caché.
- **Para borrar todo:** ejecuta `terraform destroy -var-file="envs/dev.tfvars"` en `infra/terraform`.
