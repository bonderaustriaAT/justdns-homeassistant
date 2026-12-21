"""Polling coordinator: one /api/integration call per interval."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    JustDNSAuthError,
    JustDNSClient,
    JustDNSError,
)
from .const import (
    CONF_DEVICE_SENSORS,
    CONF_PRIMARY_URL,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DEVICE_SHARE_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
    ROLE_INTERVAL,
    ROLE_RANK,
)

_LOGGER = logging.getLogger(__name__)

# Most devices with their own sensors (largest first).
MAX_DEVICES = 50
MAX_TARGET_CHARS = 64


class JustDNSPrimaryError(JustDNSError):
    """Follower without a main node address the token may be sent to."""


@dataclass
class JustDNSData:
    """What the platforms read."""

    summary: dict[str, Any]
    devices: dict[str, dict[str, Any]] = field(default_factory=dict)


type JustDNSConfigEntry = ConfigEntry[JustDNSCoordinator]


class JustDNSCoordinator(DataUpdateCoordinator[JustDNSData]):
    """Polls one node."""

    config_entry: JustDNSConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: JustDNSConfigEntry,
        client: JustDNSClient,
        role: str,
    ) -> None:
        seconds = max(
            MIN_SCAN_INTERVAL,
            int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
        )
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=seconds),
        )
        self.client = client
        self.role = role
        self._devices: dict[str, dict[str, Any]] = {}
        self._devices_at = None
        self._role_at = dt_util.utcnow()

    def can(self, role: str) -> bool:
        """Whether the token's role reaches `role`."""
        return ROLE_RANK.get(self.role, 0) >= ROLE_RANK[role]

    @property
    def device_sensors(self) -> bool:
        return bool(self.config_entry.options.get(CONF_DEVICE_SENSORS, False))

    def writer(self) -> JustDNSClient:
        """Client for changes: the main node when this one is a follower."""
        summary = self.data.summary if self.data else {}
        if summary.get("isPrimary", True):
            return self.client
        # Own setting first: the cluster's peer address may not be reachable from HA.
        primary = self.config_entry.options.get(CONF_PRIMARY_URL) or summary.get("primaryUrl")
        origin = self.client.safe_origin(str(primary)) if primary else None
        if origin is None:
            raise JustDNSPrimaryError(str(primary or ""))
        return self.client.for_url(origin)

    async def _refresh_role(self) -> None:
        """Re-read the token role; a change reloads the entry."""
        now = dt_util.utcnow()
        if now - self._role_at < ROLE_INTERVAL:
            return
        self._role_at = now
        account = await self.client.account()
        role = str(account.get("role", "viewer"))
        if role == self.role:
            return
        _LOGGER.debug("Role of the token changed: %s -> %s", self.role, role)
        self.role = role
        self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)

    async def _async_update_data(self) -> JustDNSData:
        try:
            await self._refresh_role()
            summary = await self.client.integration()
            if self.device_sensors:
                now = dt_util.utcnow()
                if self._devices_at is None or now - self._devices_at >= DEVICE_SHARE_INTERVAL:
                    share = await self.client.device_share()
                    share.sort(key=lambda d: d.get("total") or 0, reverse=True)
                    self._devices = {
                        str(d["target"])[:MAX_TARGET_CHARS]: d
                        for d in share[:MAX_DEVICES]
                        if d.get("target")
                    }
                    self._devices_at = now
        except JustDNSAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except JustDNSError as err:
            raise UpdateFailed(str(err)) from err
        self._sync_version(summary.get("version"))
        return JustDNSData(summary=summary, devices=dict(self._devices))

    def _sync_version(self, version: str | None) -> None:
        """Device firmware follows JustDNS updates."""
        if not version or self.data is None or self.data.summary.get("version") == version:
            return
        node_id = self.config_entry.unique_id or self.config_entry.entry_id
        registry = dr.async_get(self.hass)
        device = registry.async_get_device(identifiers={(DOMAIN, node_id)})
        if device is not None:
            registry.async_update_device(device.id, sw_version=version)
