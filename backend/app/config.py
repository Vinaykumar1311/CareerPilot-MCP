from __future__ import annotations

import json
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "CareerPilot MCP"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    tavily_api_key: str = ""
    rapidapi_key: str = ""
    mcp_servers_json: str = ""
    database_url: str = "sqlite:///./data/careerpilot.db"
    cors_origins: str = "http://localhost:5175,http://127.0.0.1:5175"
    jsearch_country: str = "in"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def mcp_servers(self) -> dict:
        raw = self.mcp_servers_json.strip()
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return {}
        return data if isinstance(data, dict) else {}


@lru_cache
def get_settings() -> Settings:
    return Settings()
