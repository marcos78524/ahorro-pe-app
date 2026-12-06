variable "project_id" {
  type = string
}

variable "region" {
  type    = string
  default = "southamerica-west1" # Santiago, la región GCP más cercana a Lima
}

variable "env" {
  type    = string
  default = "dev"
}

variable "image_tag" {
  type    = string
  default = "latest"
}

variable "db_tier" {
  type    = string
  default = "db-custom-1-3840"
}

variable "retailer_count" {
  description = "Número de tiendas activas en retailers.yaml (una tarea del job por tienda)"
  type        = number
  default     = 1
}
