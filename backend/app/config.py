from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SentinelAI API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://sentinelai:sentinelai@localhost:5432/sentinelai"
    jwt_secret_key: str = "development-only-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    cors_origins: str = "http://localhost:3000"
    cors_origin_regex: str | None = None
    log_level: str = "INFO"
    bootstrap_admin_email: str = "admin@sentinelai.local"
    bootstrap_admin_password: str = "change-me-before-production"
    simulation_enabled: bool = True
    simulation_interval_seconds: float = 5.0
    datasets_directory: str = "/app/datasets"
    trained_models_directory: str = "/app/trained_models"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
