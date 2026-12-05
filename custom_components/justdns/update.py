"""Update entity (admin token): installed vs. offered version, install.

Single node: local update. Cluster: cluster update on the main node.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import JustDNSError
from .coordinator import JustDNSConfigEntry, JustDNSCoordinator
from .entity import JustDNSEntity
from .services import run_write

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JustDNSConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if coordinator.can("admin"):
        async_add_entities([JustDNSUpdate(coordinator)])


class JustDNSUpdate(JustDNSEntity, UpdateEntity):
    """JustDNS on this node."""

    _attr_translation_key = "firmware"

    def __init__(self, coordinator: JustDNSCoordinator) -> None:
        super().__init__(coordinator, "update")

    @property
    def _update(self) -> dict[str, Any]:
        return self.summary.get("update") or {}

    _attr_supported_features = (
        UpdateEntityFeature.INSTALL
        | UpdateEntityFeature.PROGRESS
        | UpdateEntityFeature.RELEASE_NOTES
    )

    @property
    def _cluster(self) -> bool:
        return bool(self.summary.get("nodes")) or not self.summary.get("isPrimary", True)

    @property
    def in_progress(self) -> bool:
        return bool(self._update.get("clusterRunning"))

    @property
    def installed_version(self) -> str | None:
        return self._update.get("current") or self.summary.get("version")

    @property
    def latest_version(self) -> str | None:
        if self._update.get("available"):
            return self._update.get("latest")
        return self.installed_version

    @property
    def release_url(self) -> str | None:
        return self._update.get("releaseUrl")

    async def async_release_notes(self) -> str | None:
        try:
            info = await self.coordinator.client.update_info()
        except JustDNSError:
            return None
        return info.get("releaseNotes")

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        if self._cluster:
            # All nodes in order, driven by the main node.
            await run_write(self.coordinator, lambda c: c.start_cluster_update())
        else:
            await run_write(self.coordinator, lambda c: c.start_update())
