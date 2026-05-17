from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    LLM_LIGHT_URL: str = ""
    LLM_LIGHT_API_KEY: str = ""
    LLM_LIGHT_MODEL: str = ""

    LLM_HEAVY_URL: str = ""
    LLM_HEAVY_API_KEY: str = ""
    LLM_HEAVY_MODEL: str = ""

    DATABASE_URL: str = "mysql+aiomysql://root:root@localhost:3306/demo_v3"

    PARSE_BATCH_SIZE: int = 15
    PARSE_MAX_CONCURRENCY: int = 5
    LLM_MAX_RETRIES: int = 3
    LLM_RETRY_DELAY: float = 2.0
    LLM_LABEL_CONCURRENCY: int = 10
    LLM_LABEL_BATCH_SIZE: int = 10

    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8001

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
