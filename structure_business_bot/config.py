from __future__ import annotations

from typing import Any

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = Field(alias="BOT_TOKEN")
    database_url: str = Field(alias="DATABASE_URL")

    telegram_proxy_url: str | None = Field(default=None, alias="TELEGRAM_PROXY_URL")
    telegram_timeout_sec: int = Field(default=45, alias="TELEGRAM_TIMEOUT_SEC")

    forum_chat_id: int = Field(alias="FORUM_CHAT_ID")

    city_perm_thread_id: int = Field(alias="CITY_PERM_THREAD_ID")
    city_voronezh_thread_id: int = Field(alias="CITY_VORONEZH_THREAD_ID")
    city_krasnodar_thread_id: int = Field(alias="CITY_KRASNODAR_THREAD_ID")
    city_krasnoyarsk_thread_id: int = Field(alias="CITY_KRASNOYARSK_THREAD_ID")
    city_omsk_thread_id: int = Field(alias="CITY_OMSK_THREAD_ID")
    city_chelyabinsk_thread_id: int = Field(alias="CITY_CHELYABINSK_THREAD_ID")
    city_rostov_thread_id: int = Field(alias="CITY_ROSTOV_THREAD_ID")
    city_novosib_thread_id: int = Field(alias="CITY_NOVOSIB_THREAD_ID")
    city_kazan_thread_id: int = Field(alias="CITY_KAZAN_THREAD_ID")
    city_ufa_thread_id: int = Field(alias="CITY_UFA_THREAD_ID")
    city_general_thread_id: int = Field(alias="CITY_GENERAL_THREAD_ID")

    photos_path: str = Field(default="./photos", alias="PHOTOS_PATH")
    pdf_path: str = Field(default="./pdfs", alias="PDF_PATH")

    company_requisites: str = Field(default="Реквизиты не заданы", alias="COMPANY_REQUISITES")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_file: str = Field(default="./logs/bot.log", alias="LOG_FILE")

    debug: bool = Field(default=False, alias="DEBUG")
    environment: str = Field(default="local", alias="ENVIRONMENT")

    def city_map(self) -> dict[str, dict[str, Any]]:
        return {
            "perm": {"title": "Пермь", "thread_id": self.city_perm_thread_id},
            "voronezh": {"title": "Воронеж", "thread_id": self.city_voronezh_thread_id},
            "krasnodar": {"title": "Краснодар", "thread_id": self.city_krasnodar_thread_id},
            "krasnoyarsk": {"title": "Красноярск", "thread_id": self.city_krasnoyarsk_thread_id},
            "omsk": {"title": "Омск", "thread_id": self.city_omsk_thread_id},
            "chelyabinsk": {"title": "Челябинск", "thread_id": self.city_chelyabinsk_thread_id},
            "rostov": {"title": "Ростов-на-Дону", "thread_id": self.city_rostov_thread_id},
            "novosibirsk": {"title": "Новосибирск", "thread_id": self.city_novosib_thread_id},
            "kazan": {"title": "Казань", "thread_id": self.city_kazan_thread_id},
            "ufa": {"title": "Уфа", "thread_id": self.city_ufa_thread_id},
            "general": {"title": "General", "thread_id": self.city_general_thread_id},
        }


def load_settings() -> Settings:
    # Важно: .env должен переопределять переменные окружения ОС (часто DEBUG уже задан системой).
    load_dotenv(override=True)
    return Settings()
