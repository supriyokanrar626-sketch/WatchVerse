"""Application settings for WatchVerse backend."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_DIR / ".env"), str(BACKEND_DIR.parent / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "WatchVerse"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'watchverse.db').as_posix()}"
    ollama_host: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5-coder:1.5b"
    ai_enabled: bool = True
    ollama_timeout: float = 18.0
    ollama_num_predict: int = 64
    ollama_num_ctx: int = 1024
    ollama_temperature: float = 0.35
    ollama_breaker_failures: int = 3
    ollama_breaker_cooldown: float = 45.0
    coupon_codes: str = "VERSE10,TIMELESS10"
    coupon_percent: int = 10
    free_shipping_threshold: int = 25000
    shipping_fee: int = 0

    @property
    def coupons(self) -> set[str]:
        return {c.strip().upper() for c in self.coupon_codes.split(",") if c.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
