from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://report_jw:report_jw_pass@localhost:5432/report_jw"
    REDIS_URL: str = "redis://localhost:6379/0"
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    LLM_LIGHT_URL: str = ""
    LLM_LIGHT_API_KEY: str = ""
    LLM_LIGHT_MODEL: str = ""

    LLM_HEAVY_URL: str = ""
    LLM_HEAVY_API_KEY: str = ""
    LLM_HEAVY_MODEL: str = ""

    PARSE_BATCH_SIZE: int = 15
    PARSE_MAX_CONCURRENCY: int = 5
    LLM_MAX_RETRIES: int = 3
    LLM_RETRY_DELAY: float = 2.0

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
