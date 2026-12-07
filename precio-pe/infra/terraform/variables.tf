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
  description = "db-f1-micro es lo más barato (dev). En prod usa db-custom-1-3840 o más."
  type        = string
  default     = "db-f1-micro"
}

variable "retailer_count" {
  description = "Número de tiendas activas en retailers.yaml (una tarea del job por tienda)"
  type        = number
  default     = 1
}

variable "typesense_host" {
  description = "Host de Typesense (Typesense Cloud o una VM), sin https://"
  type        = string
}

variable "typesense_port" {
  type    = number
  default = 443
}

variable "typesense_protocol" {
  type    = string
  default = "https"
}

variable "llm_model" {
  description = "Modelo del normalizador. Elige con services/normalizer/eval/evaluate.py"
  type        = string
  default     = "claude-haiku-5-5"
}

variable "allowed_retail_hosts" {
  description = "Dominios de tiendas a los que /ir puede redirigir, separados por coma"
  type        = string
  default     = ""
}
