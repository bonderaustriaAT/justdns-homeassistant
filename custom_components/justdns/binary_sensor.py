"""Binary sensors: protection, problems, cluster nodes (admin)."""

from __future__ import annotations

import time
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import JustDNSConfigEntry, JustDNSCoordinator
from .entity import JustDNSEntity

PARALLEL_UPDATES = 0


def protection_active(summary: dict[str, Any]) -> bool:
    """Not paused, or the pause already ran out."""
    until = summary.get("pausedUntilMs")
    return not until or until <= time.time() * 1000


def node_key(node: dict[str, Any]) -> str:
    return str(node.get("nodeId") or node.get("url") or "")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JustDNSConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([ProtectionSensor(coordinator), ProblemsSensor(coordinator)])

    known: set[str] = set()

    @callback
    def add_nodes() -> None:
        entities = []
        for node in coordinator.data.summary.get("nodes") or []:
            key = node_key(node)
            if key and key not in known:
                known.add(key)
                entities.append(NodeSensor(coordinator, key, node))
        if entities:
            async_add_entities(entities)

    add_nodes()
    entry.async_on_unload(coordinator.async_add_listener(add_nodes))


class ProtectionSensor(JustDNSEntity, BinarySensorEntity):
    """On while blocking is active."""

    _attr_translation_key = "protection"

    def __init__(self, coordinator: JustDNSCoordinator) -> None:
        super().__init__(coordinator, "protection_active")

    @property
    def is_on(self) -> bool:
        return protection_active(self.summary)


class ProblemsSensor(JustDNSEntity, BinarySensorEntity):
    """On while the node reports current problems."""

    _attr_translation_key = "problems"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: JustDNSCoordinator) -> None:
        super().__init__(coordinator, "has_problems")

    @property
    def is_on(self) -> bool:
        return bool(self.summary.get("problems"))


class NodeSensor(JustDNSEntity, BinarySensorEntity):
    """One other cluster node: in sync or not."""

    _attr_translation_key = "node"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: JustDNSCoordinator, key: str, node: dict[str, Any]
    ) -> None:
        super().__init__(coordinator, f"node_{key}")
        self._key = key
        self._attr_translation_placeholders = {"node": _label(node)}

    def _node(self) -> dict[str, Any] | None:
        for node in self.summary.get("nodes") or []:
            if node_key(node) == self._key:
                return node
        return None

    @property
    def available(self) -> bool:
        return super().available and self._node() is not None

    @property
    def is_on(self) -> bool:
        node = self._node()
        return bool(node and node.get("inSync"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        node = self._node() or {}
        return {
            "url": node.get("url"),
            "version": node.get("version"),
            "last_sync_ms": node.get("lastSyncMs"),
        }


def _label(node: dict[str, Any]) -> str:
    url = str(node.get("url") or "")
    host = url.split("://", 1)[-1].split("/", 1)[0]
    return host or str(node.get("nodeId") or "node")
