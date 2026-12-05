"""Update entity (admin token): installed vs. offered version, install."""

from __future__ import annotations

from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import JustDNSError
from .const import DOMAIN
from .coordinator import JustDNSConfigEntry, JustDNSCoordinator
from .entity import JustDNSEntity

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

    @property
    def supported_features(self) -> UpdateEntityFeature:
        # Install only on a single node; a cluster updates through the cluster
        # update in JustDNS (all nodes in order), which tokens may not start.
        if self.summary.get("isPrimary", True) and not self.summary.get("nodes"):
            return UpdateEntityFeature.INSTALL | UpdateEntityFeature.RELEASE_NOTES
        return UpdateEntityFeature.RELEASE_NOTES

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
        try:
            await self.coordinator.client.start_update()
        except JustDNSError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="request_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        await self.coordinator.async_request_refresh()
