"""Base entity."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import JustDNSCoordinator


class JustDNSEntity(CoordinatorEntity[JustDNSCoordinator]):
    """Entity on the node's device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: JustDNSCoordinator, key: str) -> None:
        super().__init__(coordinator)
        node_id = coordinator.config_entry.unique_id or coordinator.config_entry.entry_id
        self._attr_unique_id = f"{node_id}_{key}"
        summary = coordinator.data.summary
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, node_id)},
            name=summary.get("nodeName") or "JustDNS",
            manufacturer="JustDNS",
            model="DNS filter",
            sw_version=summary.get("version"),
            configuration_url=coordinator.client.url,
        )

    @property
    def summary(self) -> dict[str, Any]:
        return self.coordinator.data.summary

    @property
    def day(self) -> dict[str, Any]:
        return self.summary.get("day") or {}
