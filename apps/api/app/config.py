from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://ahorro:ahorro@localhost:5432/ahorro"
    typesense_host: str = "localhost"
    typesense_port: int = 8108
    typesense_protocol: str = "http"
    typesense_api_key: str = "dev-typesense-key"
    gcp_project: str = "ahorro-pe-dev"
    topic_pedidos: str = "pedidos"


settings = Settings()
