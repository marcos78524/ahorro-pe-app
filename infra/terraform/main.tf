terraform {
  required_version = ">= 1.6"
  required_providers {
    google = { source = "hashicorp/google", version = "~> 6.0" }
  }
  # backend "gcs" { bucket = "ahorro-pe-tfstate" prefix = "env" }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  name     = "ahorro-${var.env}"
  registry = "${var.region}-docker.pkg.dev/${var.project_id}/ahorro"
  apis = [
    "run.googleapis.com", "sqladmin.googleapis.com", "pubsub.googleapis.com",
    "bigquery.googleapis.com", "cloudscheduler.googleapis.com", "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com", "aiplatform.googleapis.com",
  ]
}

resource "google_project_service" "apis" {
  for_each           = toset(local.apis)
  service            = each.value
  disable_on_destroy = false
}

# ---------- Artifact Registry ----------
resource "google_artifact_registry_repository" "repo" {
  repository_id = "ahorro"
  format        = "DOCKER"
  location      = var.region
  depends_on    = [google_project_service.apis]
}

# ---------- Cuentas de servicio (una por componente, mínimo privilegio) ----------
resource "google_service_account" "sa" {
  for_each     = toset(["api", "web", "scrapers", "normalizer"])
  account_id   = "${local.name}-${each.key}"
  display_name = "${local.name} ${each.key}"
}

resource "google_project_iam_member" "sql_client" {
  for_each = toset(["api", "scrapers", "normalizer"])
  project  = var.project_id
  role     = "roles/cloudsql.client"
  member   = "serviceAccount:${google_service_account.sa[each.key].email}"
}

resource "google_project_iam_member" "vertex_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.sa["normalizer"].email}"
}

# ---------- Cloud SQL (PostgreSQL + PostGIS) ----------
resource "google_sql_database_instance" "pg" {
  name             = "${local.name}-pg"
  database_version = "POSTGRES_16"
  region           = var.region
  settings {
    tier              = var.db_tier
    availability_type = var.env == "prod" ? "REGIONAL" : "ZONAL"
    backup_configuration { enabled = true }
    ip_configuration { ipv4_enabled = true } # en prod: IP privada + VPC
  }
  deletion_protection = var.env == "prod"
  depends_on          = [google_project_service.apis]
}

resource "google_sql_database" "db" {
  name     = "ahorro"
  instance = google_sql_database_instance.pg.name
}

# La URL de conexión se guarda en Secret Manager (crea la versión fuera de Terraform)
resource "google_secret_manager_secret" "database_url" {
  secret_id = "${local.name}-database-url"
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_iam_member" "db_secret" {
  for_each  = toset(["api", "scrapers", "normalizer"])
  secret_id = google_secret_manager_secret.database_url.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.sa[each.key].email}"
}

# ---------- Pub/Sub ----------
resource "google_pubsub_topic" "topics" {
  for_each = toset(["precios", "productos-nuevos", "pedidos"])
  name     = each.value
}

resource "google_pubsub_topic_iam_member" "scrapers_pub" {
  for_each = toset(["precios", "productos-nuevos"])
  topic    = google_pubsub_topic.topics[each.key].name
  role     = "roles/pubsub.publisher"
  member   = "serviceAccount:${google_service_account.sa["scrapers"].email}"
}

resource "google_pubsub_topic_iam_member" "api_pub" {
  topic  = google_pubsub_topic.topics["pedidos"].name
  role   = "roles/pubsub.publisher"
  member = "serviceAccount:${google_service_account.sa["api"].email}"
}

# ---------- BigQuery: historial de precios (suscripción directa) ----------
resource "google_bigquery_dataset" "ds" {
  dataset_id = replace("${local.name}_datos", "-", "_")
  location   = var.region
}

resource "google_bigquery_table" "precios_raw" {
  dataset_id          = google_bigquery_dataset.ds.dataset_id
  table_id            = "precios_raw"
  deletion_protection = var.env == "prod"
  time_partitioning {
    type  = "DAY"
    field = "publish_time"
  }
  schema = jsonencode([
    { name = "subscription_name", type = "STRING" },
    { name = "message_id", type = "STRING" },
    { name = "publish_time", type = "TIMESTAMP" },
    { name = "data", type = "JSON" },
    { name = "attributes", type = "JSON" },
  ])
}

data "google_project" "this" {}

resource "google_bigquery_dataset_iam_member" "pubsub_writer" {
  dataset_id = google_bigquery_dataset.ds.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:service-${data.google_project.this.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

resource "google_pubsub_subscription" "precios_to_bq" {
  name  = "precios-bigquery"
  topic = google_pubsub_topic.topics["precios"].id
  bigquery_config {
    table          = "${var.project_id}.${google_bigquery_dataset.ds.dataset_id}.${google_bigquery_table.precios_raw.table_id}"
    write_metadata = true
  }
  depends_on = [google_bigquery_dataset_iam_member.pubsub_writer]
}

# ---------- Cloud Run: API, web y normalizador ----------
resource "google_cloud_run_v2_service" "api" {
  name     = "${local.name}-api"
  location = var.region
  template {
    service_account = google_service_account.sa["api"].email
    scaling {
      min_instance_count = var.env == "prod" ? 1 : 0
      max_instance_count = 10
    }
    volumes {
      name = "cloudsql"
      cloud_sql_instance { instances = [google_sql_database_instance.pg.connection_name] }
    }
    containers {
      image = "${local.registry}/api:${var.image_tag}"
      env {
        name  = "GCP_PROJECT"
        value = var.project_id
      }
      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.database_url.secret_id
            version = "latest"
          }
        }
      }
      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }
    }
  }
}

resource "google_cloud_run_v2_service" "web" {
  name     = "${local.name}-web"
  location = var.region
  template {
    service_account = google_service_account.sa["web"].email
    scaling {
      min_instance_count = var.env == "prod" ? 1 : 0
      max_instance_count = 20
    }
    containers {
      image = "${local.registry}/web:${var.image_tag}"
      env {
        name  = "API_URL"
        value = google_cloud_run_v2_service.api.uri
      }
    }
  }
}

resource "google_cloud_run_v2_service" "normalizer" {
  name     = "${local.name}-normalizer"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  template {
    service_account = google_service_account.sa["normalizer"].email
    scaling {
      min_instance_count = 0
      max_instance_count = 5 # limita el gasto en IA
    }
    volumes {
      name = "cloudsql"
      cloud_sql_instance { instances = [google_sql_database_instance.pg.connection_name] }
    }
    containers {
      image = "${local.registry}/normalizer:${var.image_tag}"
      env {
        name  = "GCP_PROJECT"
        value = var.project_id
      }
      env {
        name  = "LLM_PROVIDER"
        value = "claude"
      }
      env {
        name  = "LLM_MODEL"
        value = "claude-opus-5-5"
      }
      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.database_url.secret_id
            version = "latest"
          }
        }
      }
      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }
    }
  }
}

# Pub/Sub empuja 'productos-nuevos' al normalizador, autenticado con OIDC
resource "google_service_account" "pubsub_invoker" {
  account_id = "${local.name}-pubsub-push"
}

resource "google_cloud_run_v2_service_iam_member" "normalizer_invoker" {
  name     = google_cloud_run_v2_service.normalizer.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.pubsub_invoker.email}"
}

resource "google_pubsub_subscription" "nuevos_push" {
  name                 = "productos-nuevos-normalizer"
  topic                = google_pubsub_topic.topics["productos-nuevos"].id
  ack_deadline_seconds = 120
  push_config {
    push_endpoint = "${google_cloud_run_v2_service.normalizer.uri}/pubsub"
    oidc_token { service_account_email = google_service_account.pubsub_invoker.email }
  }
  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }
}

# ---------- Cloud Run Job: extracción + Scheduler ----------
resource "google_cloud_run_v2_job" "scrapers" {
  name     = "${local.name}-scrapers"
  location = var.region
  template {
    task_count  = var.retailer_count
    parallelism = 4
    template {
      service_account = google_service_account.sa["scrapers"].email
      timeout         = "3600s"
      max_retries     = 1
      volumes {
        name = "cloudsql"
        cloud_sql_instance { instances = [google_sql_database_instance.pg.connection_name] }
      }
      containers {
        image = "${local.registry}/scrapers:${var.image_tag}"
        env {
          name  = "GCP_PROJECT"
          value = var.project_id
        }
        env {
          name = "DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.database_url.secret_id
              version = "latest"
            }
          }
        }
        volume_mounts {
          name       = "cloudsql"
          mount_path = "/cloudsql"
        }
      }
    }
  }
}

resource "google_service_account" "scheduler" {
  account_id = "${local.name}-scheduler"
}

resource "google_cloud_run_v2_job_iam_member" "scheduler_runs_job" {
  name     = google_cloud_run_v2_job.scrapers.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.scheduler.email}"
}

resource "google_cloud_scheduler_job" "scrape_daily" {
  name      = "${local.name}-scrape"
  schedule  = "0 5,13 * * *" # 5:00 y 13:00
  time_zone = "America/Lima"
  http_target {
    http_method = "POST"
    uri         = "https://run.googleapis.com/v2/projects/${var.project_id}/locations/${var.region}/jobs/${google_cloud_run_v2_job.scrapers.name}:run"
    oauth_token { service_account_email = google_service_account.scheduler.email }
  }
}
