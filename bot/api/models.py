"""Pydantic models for X-UI API responses."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class XUIClientStat(BaseModel):
    """Traffic statistics for a single client."""
    id: int
    inbound_id: int = Field(alias="inboundId")
    enable: bool
    email: str
    up: int = 0         # bytes uploaded
    down: int = 0       # bytes downloaded
    expiry_time: int = Field(alias="expiryTime", default=0)
    total: int = 0      # total traffic limit in bytes

    class Config:
        populate_by_name = True


class XUIClient(BaseModel):
    """X-UI VPN client configuration."""
    id: str             # UUID
    flow: str = ""
    email: str
    limit_ip: int = Field(alias="limitIp", default=0)
    total_gb: int = Field(alias="totalGB", default=0)
    expiry_time: int = Field(alias="expiryTime", default=0)
    enable: bool = True
    tg_id: str = Field(alias="tgId", default="")
    sub_id: str = Field(alias="subId", default="")

    class Config:
        populate_by_name = True


class XUIInboundSettings(BaseModel):
    """Settings block inside an inbound."""
    clients: List[Dict[str, Any]] = Field(default_factory=list)


class XUIInbound(BaseModel):
    """X-UI inbound configuration."""
    id: int
    up: int = 0
    down: int = 0
    total: int = 0
    remark: str = ""
    enable: bool = True
    expiry_time: int = Field(alias="expiryTime", default=0)
    client_stats: List[XUIClientStat] = Field(alias="clientStats", default_factory=list)
    listen: str = ""
    port: int = 0
    protocol: str = ""
    settings: str = "{}"
    stream_settings: str = Field(alias="streamSettings", default="{}")
    tag: str = ""

    class Config:
        populate_by_name = True


class XUIInboundListResponse(BaseModel):
    """Response from GET /xui/API/inbounds."""
    success: bool
    msg: str = ""
    obj: List[XUIInbound] = Field(default_factory=list)


class XUIGenericResponse(BaseModel):
    """Generic X-UI API response."""
    success: bool
    msg: str = ""
    obj: Optional[Any] = None


class VlessLink(BaseModel):
    """VLESS connection link components."""
    uuid: str
    address: str
    port: int
    sni: str = ""
    remark: str = ""
    network: str = "tcp"
    security: str = "reality"
    public_key: str = ""
    short_id: str = ""
    spider_x: str = "/"
    fp: str = "chrome"

    def to_link(self) -> str:
        """Generate vless:// connection string."""
        params = (
            f"type={self.network}"
            f"&security={self.security}"
            f"&pbk={self.public_key}"
            f"&fp={self.fp}"
            f"&sni={self.sni}"
            f"&sid={self.short_id}"
            f"&spx={self.spider_x}"
        )
        return f"vless://{self.uuid}@{self.address}:{self.port}?{params}#{self.remark}"
