from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    app_name: str = "trend-backtester"
    app_env: str = "dev"
    log_level: str = "INFO"

    api_prefix: str = "/api/v1"

    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str = "trend"
    postgres_user: str = "trend"
    postgres_password: str = "trendpwd"

    # Scheduler / Cron
    cron_tz: str = "UTC"
    daily_indicators_cron: str = "0 30 * * *"
    health_check_interval_min: int = 30

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()


