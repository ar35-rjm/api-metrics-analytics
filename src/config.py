from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    APP_NAME: str = "API Metrics Analytics"
    DEBUG: bool = True

    # Métricas: o middleware escreve o log, o ETL lê o log e gera o CSV
    METRICS_LOG_PATH: str = "data/metrics.log"
    KPIS_CSV_PATH: str = "data/kpis.csv"

    # Configurações do PostgreSQL
    DB_USER: str = "ares"
    DB_PASSWORD: str = "postgresql"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "api_metrics_analytics"

    @property
    def DATABASE_URL(self) -> URL:
        # Driver explícito: no SQLAlchemy 2.1, "postgresql://" passou a significar psycopg (v3).
        # URL.create também escapa caracteres especiais na password (@, /, :)
        return URL.create(
            "postgresql+psycopg2",
            username=self.DB_USER,
            password=self.DB_PASSWORD,
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
        )

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
