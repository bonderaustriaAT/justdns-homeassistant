"""Buttons: pause presets, resume (admin), cache and lists (editor)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import JustDNSClient
from .coordinator import JustDNSConfigEntry, JustDNSCoordinator
from .entity import JustDNSEntity
from .services import run_write

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class JustDNSButtonDescription(ButtonEntityDescription):
    """Action and the role it needs."""

    role: str
    press: Callable[[JustDNSClient], Awaitable[None]]


BUTTONS: tuple[JustDNSButtonDescription, ...] = (
    JustDNSButtonDescription(
        key="pause_5",
        translation_key="pause_5",
        role="admin",
        press=lambda c: c.pause(5 * 60),
    ),
    JustDNSButtonDescription(
        key="pause_15",
        translation_key="pause_15",
        role="admin",
        press=lambda c: c.pause(15 * 60),
    ),
    JustDNSButtonDescription(
        key="pause_60",
        translation_key="pause_60",
        role="admin",
        press=lambda c: c.pause(60 * 60),
    ),
    JustDNSButtonDescription(
        key="resume",
        translation_key="resume",
        role="admin",
        press=lambda c: c.resume(),
    ),
    JustDNSButtonDescription(
        key="refresh_lists",
        translation_key="refresh_lists",
        role="editor",
        press=lambda c: c.refresh_lists(),
    ),
    JustDNSButtonDescription(
        key="clear_cache",
        translation_key="clear_cache",
        role="editor",
        press=lambda c: c.clear_cache(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JustDNSConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        JustDNSButton(coordinator, d) for d in BUTTONS if coordinator.can(d.role)
    )


class JustDNSButton(JustDNSEntity, ButtonEntity):
    """One action."""

    entity_description: JustDNSButtonDescription

    def __init__(
        self, coordinator: JustDNSCoordinator, description: JustDNSButtonDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        await run_write(self.coordinator, self.entity_description.press)
