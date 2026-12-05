"""Sensors: figures of the last 24 h, pause, problems, optional per device."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import JustDNSConfigEntry, JustDNSCoordinator
from .entity import JustDNSEntity

PARALLEL_UPDATES = 0


def _ratio(part: Any, total: Any) -> float | None:
    if not total:
        return None
    return round(100.0 * float(part or 0) / float(total), 1)


def _paused_until(summary: dict[str, Any]) -> datetime | None:
    ms = summary.get("pausedUntilMs")
    if not ms:
        return None
    until = dt_util.utc_from_timestamp(ms / 1000)
    return until if until > dt_util.utcnow() else None


@dataclass(frozen=True, kw_only=True)
class JustDNSSensorDescription(SensorEntityDescription):
    """How to read one value from the summary."""

    value: Callable[[dict[str, Any]], Any]


def _day(key: str) -> Callable[[dict[str, Any]], Any]:
    return lambda s: (s.get("day") or {}).get(key)


SENSORS: tuple[JustDNSSensorDescription, ...] = (
    JustDNSSensorDescription(
        key="queries",
        translation_key="queries",
        state_class=SensorStateClass.MEASUREMENT,
        value=_day("total"),
    ),
    JustDNSSensorDescription(
        key="blocked",
        translation_key="blocked",
        state_class=SensorStateClass.MEASUREMENT,
        value=_day("blocked"),
    ),
    JustDNSSensorDescription(
        key="blocked_ratio",
        translation_key="blocked_ratio",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=lambda s: _ratio(_day("blocked")(s), _day("total")(s)),
    ),
    JustDNSSensorDescription(
        key="cache_ratio",
        translation_key="cache_ratio",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=lambda s: _ratio(_day("cached")(s), _day("total")(s)),
    ),
    JustDNSSensorDescription(
        key="median_response",
        translation_key="median_response",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=_day("medianMs"),
    ),
    JustDNSSensorDescription(
        key="active_devices",
        translation_key="active_devices",
        state_class=SensorStateClass.MEASUREMENT,
        value=_day("activeClients"),
    ),
    JustDNSSensorDescription(
        key="top_blocked",
        translation_key="top_blocked",
        value=_day("topBlocked"),
    ),
    JustDNSSensorDescription(
        key="paused_until",
        translation_key="paused_until",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=_paused_until,
    ),
    JustDNSSensorDescription(
        key="problems",
        translation_key="problems",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda s: s.get("problems"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JustDNSConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(JustDNSSensor(coordinator, d) for d in SENSORS)

    if not coordinator.device_sensors:
        return
    known: set[str] = set()

    @callback
    def add_devices() -> None:
        new = [t for t in coordinator.data.devices if t not in known]
        known.update(new)
        entities: list[SensorEntity] = []
        for target in new:
            entities.append(DeviceSensor(coordinator, target, "total"))
            entities.append(DeviceSensor(coordinator, target, "blocked"))
        if entities:
            async_add_entities(entities)

    add_devices()
    entry.async_on_unload(coordinator.async_add_listener(add_devices))


class JustDNSSensor(JustDNSEntity, SensorEntity):
    """One figure."""

    entity_description: JustDNSSensorDescription

    def __init__(
        self, coordinator: JustDNSCoordinator, description: JustDNSSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self.summary)


class DeviceSensor(JustDNSEntity, SensorEntity):
    """Lookups or blocks of one device over 24 h (off by default)."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: JustDNSCoordinator, target: str, field: str) -> None:
        super().__init__(coordinator, f"device_{field}_{target}")
        self._target = target
        self._field = field
        self._attr_translation_key = f"device_{field}"
        self._attr_translation_placeholders = {"device": target}

    @property
    def available(self) -> bool:
        return super().available and self._target in self.coordinator.data.devices

    @property
    def native_value(self) -> Any:
        device = self.coordinator.data.devices.get(self._target) or {}
        return device.get(self._field)
