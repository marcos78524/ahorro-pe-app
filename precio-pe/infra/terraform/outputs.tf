output "api_url" {
  value = google_cloud_run_v2_service.api.uri
}

output "web_url" {
  value = google_cloud_run_v2_service.web.uri
}

output "registry" {
  value = local.registry
}

output "sql_connection_name" {
  value = google_sql_database_instance.pg.connection_name
}

output "database_url_secret" {
  value = google_secret_manager_secret.database_url.secret_id
}

output "typesense_key_secret" {
  value = google_secret_manager_secret.typesense_key.secret_id
}
