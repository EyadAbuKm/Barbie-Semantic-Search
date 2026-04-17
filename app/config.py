from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    supabase_url: str
    supabase_key: str
    supabase_bucket: str = "product-images"

    gemini_api_key: str
    gemini_model: str = "gemini-3-flash-preview"
    gemini_enabled: bool = True
    huggingface_api_key: str = ""

    api_key: str

    image_similarity_threshold: float = 0.25
    text_similarity_threshold: float = 0.25
    image_weight: float = 0.6
    text_weight: float = 0.4

    clip_dimension: int = 768

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
