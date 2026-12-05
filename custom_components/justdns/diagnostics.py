"""Diagnostics download: summary and settings, token removed."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant

from .coordinator import JustDNSConfigEntry

# Token, addresses and what the household browses.
REDACT = {CONF_TOKEN, CONF_URL, "primaryUrl", "url", "nodeName", "nodeId", "topBlocked"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: JustDNSConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(dict(entry.data), REDACT),
        "options": dict(entry.options),
        "role": coordinator.role,
        "summary": (
            async_redact_data(coordinator.data.summary, REDACT) if coordinator.data else None
        ),
        "devices": len(coordinator.data.devices) if coordinator.data else 0,
    }
