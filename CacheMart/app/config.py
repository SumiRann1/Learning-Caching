from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql://cachemart:local_db@127.0.0.1:5432/cachemart"
    redis_url: str = "redis://127.0.0.1:6379/0"

    cache_ttl: int = Field(default=60, ge=1)
    cache_jitter: int = Field(default=15, ge=0)
    negative_ttl: int = Field(default=10, ge=1)

    cache_enabled: bool = True
    cache_namespace: str = "cachemart:v1"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


SETTINGS = Settings()
