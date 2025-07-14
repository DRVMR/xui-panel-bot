"""Async X-UI API client."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
import structlog

from bot.api.models import (
    XUIClient,
    XUIGenericResponse,
    XUIInbound,
    XUIInboundListResponse,
)
from bot.config import settings

logger = structlog.get_logger(__name__)


class XUIClient_:
    """Async client for X-UI REST API."""

    def __init__(
        self,
        base_url: str = settings.xui_base_url,
        username: str = settings.xui_username,
        password: str = settings.xui_password,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.timeout = timeout
        self._session_cookie: Optional[str] = None
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                follow_redirects=True,
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def login(self) -> bool:
        """Authenticate with the X-UI panel. Returns True on success."""
        client = await self._get_client()
        try:
            response = await client.post(
                "/login",
                data={"username": self.username, "password": self.password},
            )
            response.raise_for_status()
            data = response.json()

            if data.get("success"):
                # Store session cookie
                cookies = dict(response.cookies)
                self._session_cookie = cookies.get("3x-ui") or cookies.get("session")
                logger.info("X-UI login successful")
                return True

            logger.warning("X-UI login failed", msg=data.get("msg"))
            return False

        except httpx.HTTPError as e:
            logger.error("X-UI login HTTP error", error=str(e))
            return False

    async def _ensure_auth(self) -> None:
        """Ensure we have a valid session."""
        if not self._session_cookie:
            success = await self.login()
            if not success:
                raise RuntimeError("Failed to authenticate with X-UI panel")

    def _auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        headers = {}
        if self._session_cookie:
            headers["Cookie"] = f"3x-ui={self._session_cookie}"
        return headers

    async def get_inbounds(self) -> List[XUIInbound]:
        """Fetch all inbounds from the panel."""
        await self._ensure_auth()
        client = await self._get_client()

        response = await client.get(
            "/xui/API/inbounds",
            headers=self._auth_headers(),
        )
        response.raise_for_status()

        parsed = XUIInboundListResponse.model_validate(response.json())
        if not parsed.success:
            raise RuntimeError(f"X-UI API error: {parsed.msg}")

        logger.debug("Fetched inbounds", count=len(parsed.obj))
        return parsed.obj

    async def get_inbound(self, inbound_id: int) -> XUIInbound:
        """Get a specific inbound by ID."""
        await self._ensure_auth()
        client = await self._get_client()

        response = await client.get(
            f"/xui/API/inbounds/get/{inbound_id}",
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        data = response.json()
        if not data.get("success"):
            raise RuntimeError(f"Failed to get inbound {inbound_id}: {data.get('msg')}")

        return XUIInbound.model_validate(data["obj"])

    async def add_client(
        self,
        inbound_id: int,
        email: str,
        traffic_gb: float = settings.default_traffic_gb,
        expiry_days: int = settings.default_expiry_days,
        limit_ip: int = 0,
        tg_id: str = "",
    ) -> XUIClient:
        """Add a new client to an inbound."""
        await self._ensure_auth()
        client = await self._get_client()

        client_id = str(uuid.uuid4())
        expiry_time = int(
            (datetime.utcnow() + timedelta(days=expiry_days)).timestamp() * 1000
        )
        total_gb_bytes = int(traffic_gb * 1024 ** 3)

        payload = {
            "id": inbound_id,
            "settings": json.dumps({
                "clients": [{
                    "id": client_id,
                    "flow": "xtls-rprx-vision",
                    "email": email,
                    "limitIp": limit_ip,
                    "totalGB": total_gb_bytes,
                    "expiryTime": expiry_time,
                    "enable": True,
                    "tgId": tg_id,
                    "subId": str(uuid.uuid4())[:8],
                }]
            }),
        }

        response = await client.post(
            "/xui/API/inbounds/addClient",
            json=payload,
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        data = response.json()

        if not data.get("success"):
            raise RuntimeError(f"Failed to add client: {data.get('msg')}")

        logger.info("Client added", email=email, inbound_id=inbound_id, expiry_days=expiry_days)
        return XUIClient(
            id=client_id,
            email=email,
            totalGB=total_gb_bytes,
            expiryTime=expiry_time,
            enable=True,
        )

    async def delete_client(self, inbound_id: int, client_id: str) -> bool:
        """Delete a client from an inbound."""
        await self._ensure_auth()
        client = await self._get_client()

        response = await client.post(
            f"/xui/API/inbounds/{inbound_id}/delClient/{client_id}",
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        data = response.json()
        success = data.get("success", False)

        if success:
            logger.info("Client deleted", client_id=client_id, inbound_id=inbound_id)
        else:
            logger.warning("Failed to delete client", msg=data.get("msg"))
        return success

    async def get_client_stats(self, email: str) -> Optional[Any]:
        """Get traffic stats for a client by email."""
        await self._ensure_auth()
        client = await self._get_client()

        response = await client.get(
            f"/xui/API/inbounds/getClientTraffics/{email}",
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        data = response.json()
        if data.get("success") and data.get("obj"):
            return data["obj"]
        return None

    async def reset_client_traffic(self, inbound_id: int, email: str) -> bool:
        """Reset traffic counters for a client."""
        await self._ensure_auth()
        client = await self._get_client()

        response = await client.post(
            f"/xui/API/inbounds/{inbound_id}/resetClientTraffic/{email}",
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        return response.json().get("success", False)

    async def update_client_expiry(
        self,
        inbound_id: int,
        client_id: str,
        email: str,
        extra_days: int,
    ) -> bool:
        """Extend a client's expiry date."""
        await self._ensure_auth()
        client = await self._get_client()

        # Get current client info
        stats = await self.get_client_stats(email)
        if not stats:
            raise RuntimeError(f"Client {email} not found")

        current_expiry = stats.get("expiryTime", 0)
        new_expiry = current_expiry + int(extra_days * 86400 * 1000)

        payload = {
            "id": inbound_id,
            "settings": json.dumps({
                "clients": [{
                    "id": client_id,
                    "email": email,
                    "expiryTime": new_expiry,
                    "enable": True,
                }]
            }),
        }

        response = await client.post(
            f"/xui/API/inbounds/updateClient/{client_id}",
            json=payload,
            headers=self._auth_headers(),
        )
        response.raise_for_status()
        return response.json().get("success", False)
