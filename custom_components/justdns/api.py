"""Small async client for the JustDNS REST API."""

from __future__ import annotations

import asyncio
import json
from typing import Any
from urllib.parse import urlparse

import aiohttp

TIMEOUT = aiohttp.ClientTimeout(total=15)
# List refresh downloads every feed before it answers.
SLOW_TIMEOUT = aiohttp.ClientTimeout(total=180)
# Largest answer read; JustDNS answers are a few KB.
MAX_BODY = 1_048_576
# Server text kept in errors.
MAX_ERROR_TEXT = 300


class JustDNSError(Exception):
    """Base error."""


class JustDNSConnectionError(JustDNSError):
    """Node not reachable or answered garbage."""


class JustDNSAuthError(JustDNSError):
    """Token wrong or revoked (401)."""


class JustDNSForbiddenError(JustDNSError):
    """Role too low, follower write or token not allowed here (403)."""


class JustDNSRateLimitError(JustDNSError):
    """Too many wrong tokens from this address (429)."""


class JustDNSClient:
    """One node, one token."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        url: str,
        token: str,
        verify_ssl: bool = True,
    ) -> None:
        self._session = session
        self.url = url.rstrip("/")
        self._token = token
        self._verify_ssl = verify_ssl

    @property
    def verify_ssl(self) -> bool:
        return self._verify_ssl

    def safe_origin(self, other: str) -> str | None:
        """Origin of `other` if the token may go there: http(s), no userinfo,
        no downgrade from https, no unchecked certificate on a new host."""
        mine, theirs = urlparse(self.url), urlparse(other)
        if theirs.scheme not in ("http", "https") or not theirs.hostname:
            return None
        if theirs.username or theirs.password:
            return None
        if mine.scheme == "https" and theirs.scheme != "https":
            return None
        if not self._verify_ssl and theirs.hostname != mine.hostname:
            return None
        return f"{theirs.scheme}://{theirs.netloc}"

    def for_url(self, url: str) -> JustDNSClient:
        """Same token against another node (the main node for writes)."""
        return JustDNSClient(self._session, url, self._token, self._verify_ssl)

    async def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        timeout: aiohttp.ClientTimeout = TIMEOUT,
    ) -> Any:
        headers = {"Authorization": f"Bearer {self._token}"}
        try:
            async with self._session.request(
                method,
                f"{self.url}{path}",
                json=body,
                headers=headers,
                ssl=None if self._verify_ssl else False,
                timeout=timeout,
                allow_redirects=False,
            ) as resp:
                raw = await resp.content.read(MAX_BODY)
                text = raw.decode("utf-8", "replace").strip()
                short = text[:MAX_ERROR_TEXT]
                if resp.status == 401:
                    raise JustDNSAuthError(short or "unauthorized")
                if resp.status == 403:
                    raise JustDNSForbiddenError(short or "forbidden")
                if resp.status == 429:
                    raise JustDNSRateLimitError(short or "too many requests")
                if resp.status >= 300:
                    raise JustDNSError(f"{method} {path}: {resp.status} {short}".strip())
                if resp.status == 204 or not text:
                    return None
                try:
                    return json.loads(text)
                except ValueError as err:
                    raise JustDNSConnectionError(f"no JSON from {path}") from err
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise JustDNSConnectionError(str(err) or type(err).__name__) from err

    async def _object(self, path: str) -> dict[str, Any]:
        data = await self._request("GET", path)
        if not isinstance(data, dict):
            raise JustDNSConnectionError(f"unexpected answer from {path}")
        return data

    async def account(self) -> dict[str, Any]:
        """Username and effective role of the token."""
        return await self._object("/api/account")

    async def integration(self) -> dict[str, Any]:
        """All dashboard figures in one call."""
        return await self._object("/api/integration")

    async def device_share(self) -> list[dict[str, Any]]:
        """Lookups and blocks per device over 24 h."""
        data = await self._object("/api/clients/share")
        devices = data.get("devices")
        return [d for d in devices if isinstance(d, dict)] if isinstance(devices, list) else []

    async def update_info(self) -> dict[str, Any]:
        """Update view (admin)."""
        return await self._object("/api/update")

    async def pause(self, seconds: int) -> None:
        """Pause blocking (admin)."""
        await self._request("POST", "/api/blocking/pause", {"seconds": seconds})

    async def resume(self) -> None:
        """End a pause (admin)."""
        await self._request("POST", "/api/blocking/resume")

    async def clear_cache(self) -> None:
        """Clear the DNS cache (editor)."""
        await self._request("POST", "/api/cache/clear")

    async def refresh_lists(self) -> None:
        """Update block lists now (editor)."""
        await self._request("POST", "/api/lists/refresh", timeout=SLOW_TIMEOUT)

    async def allow_domain(self, domain: str, device: str | None = None) -> None:
        """Allow a domain globally or for one device (editor)."""
        if device:
            await self._request(
                "POST", "/api/clients/allow", {"client": device, "domain": domain}
            )
        else:
            await self._request("POST", "/api/lists/allow", {"domain": domain})

    async def start_cluster_update(self) -> None:
        """Update every node in order, main node last (admin, main node only)."""
        await self._request("POST", "/api/ha/cluster-update", {})

    async def start_update(self) -> None:
        """Install the offered update with the default safety backup (admin)."""
        info = await self.update_info()
        await self._request(
            "POST", "/api/update", {"backupPath": info.get("defaultBackupPath", "")}
        )
