"""Configuration for X-UI Panel Bot."""
from __future__ import annotations

from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Telegram
    bot_token: str = Field(..., description="Telegram Bot API token")
    admin_ids: List[int] = Field(default_factory=list)

    # X-UI Panel
    xui_base_url: str = Field(..., description="X-UI panel base URL (e.g. http://1.2.3.4:54321)")
    xui_username: str = Field(default="admin", description="X-UI admin username")
    xui_password: str = Field(..., description="X-UI admin password")
    xui_inbound_id: int = Field(default=1, description="Default inbound ID for new clients")

    # Session
    session_timeout: int = Field(default=3600, description="X-UI session timeout in seconds")

    # Traffic limits
    default_traffic_gb: float = Field(default=50.0, description="Default traffic limit in GB")
    default_expiry_days: int = Field(default=30, description="Default expiry in days")

    class Config:
        env_file = ".env"

    def parse_admin_ids(cls, v):
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return v


settings = Settings()
