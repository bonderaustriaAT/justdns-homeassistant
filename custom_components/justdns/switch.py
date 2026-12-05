"""Protection switch (admin token): off pauses for the configured time."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .binary_sensor import protection_active
from .const import CONF_PAUSE_MINUTES, DEFAULT_PAUSE_MINUTES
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
        async_add_entities([ProtectionSwitch(coordinator)])


class ProtectionSwitch(JustDNSEntity, SwitchEntity):
    """On = blocking active."""

    _attr_translation_key = "protection"

    def __init__(self, coordinator: JustDNSCoordinator) -> None:
        super().__init__(coordinator, "protection")

    @property
    def is_on(self) -> bool:
        return protection_active(self.summary)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await run_write(self.coordinator, lambda c: c.resume())

    async def async_turn_off(self, **kwargs: Any) -> None:
        minutes = int(
            self.coordinator.config_entry.options.get(
                CONF_PAUSE_MINUTES, DEFAULT_PAUSE_MINUTES
            )
        )
        await run_write(self.coordinator, lambda c: c.pause(minutes * 60))
