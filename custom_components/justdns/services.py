"""Services: pause, resume, allow a domain."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
import ipaddress

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service

from .api import JustDNSClient, JustDNSError, JustDNSForbiddenError
from .const import (
    ATTR_CONFIG_ENTRY,
    ATTR_DEVICE,
    ATTR_DOMAIN,
    ATTR_MINUTES,
    DOMAIN,
    MAX_PAUSE_MINUTES,
    SERVICE_ALLOW_DOMAIN,
    SERVICE_PAUSE,
    SERVICE_RESUME,
)
from .coordinator import JustDNSCoordinator, JustDNSPrimaryError

ENTRY = vol.Optional(ATTR_CONFIG_ENTRY)


def _ip(value: str) -> str:
    """Device address (JustDNS resolves it to the named device)."""
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError as err:
        raise vol.Invalid("not an IP address") from err

PAUSE_SCHEMA = vol.Schema(
    {
        ENTRY: cv.string,
        vol.Required(ATTR_MINUTES): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=MAX_PAUSE_MINUTES)
        ),
    }
)
RESUME_SCHEMA = vol.Schema({ENTRY: cv.string})
ALLOW_SCHEMA = vol.Schema(
    {
        ENTRY: cv.string,
        vol.Required(ATTR_DOMAIN): vol.All(cv.string, vol.Length(min=1, max=253)),
        vol.Optional(ATTR_DEVICE): vol.Any(None, "", vol.All(cv.string, _ip)),
    }
)


def _coordinator(hass: HomeAssistant, call: ServiceCall) -> JustDNSCoordinator:
    """The entry named in the call, or the only loaded one."""
    loaded = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]
    wanted = call.data.get(ATTR_CONFIG_ENTRY)
    if wanted:
        loaded = [entry for entry in loaded if entry.entry_id == wanted]
        if not loaded:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="entry_not_found"
            )
    if len(loaded) != 1:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="entry_ambiguous"
        )
    return loaded[0].runtime_data


async def run_write(
    coordinator: JustDNSCoordinator,
    action: Callable[[JustDNSClient], Awaitable[None]],
) -> None:
    """Send a change to the main node, then refresh."""
    try:
        await action(coordinator.writer())
    except JustDNSPrimaryError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="primary_url_rejected",
            translation_placeholders={"url": str(err) or "-"},
        ) from err
    except JustDNSForbiddenError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="forbidden",
            translation_placeholders={"error": str(err)},
        ) from err
    except JustDNSError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="request_failed",
            translation_placeholders={"error": str(err)},
        ) from err
    await coordinator.async_request_refresh()


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the services."""

    async def pause(call: ServiceCall) -> None:
        seconds = int(call.data[ATTR_MINUTES]) * 60
        await run_write(_coordinator(hass, call), lambda c: c.pause(seconds))

    async def resume(call: ServiceCall) -> None:
        await run_write(_coordinator(hass, call), lambda c: c.resume())

    async def allow_domain(call: ServiceCall) -> None:
        domain = call.data[ATTR_DOMAIN].strip().lower().rstrip(".")
        device = (call.data.get(ATTR_DEVICE) or "").strip() or None
        await run_write(
            _coordinator(hass, call), lambda c: c.allow_domain(domain, device)
        )

    # Admin users only: these change filtering for the whole network.
    async_register_admin_service(hass, DOMAIN, SERVICE_PAUSE, pause, PAUSE_SCHEMA)
    async_register_admin_service(hass, DOMAIN, SERVICE_RESUME, resume, RESUME_SCHEMA)
    async_register_admin_service(
        hass, DOMAIN, SERVICE_ALLOW_DOMAIN, allow_domain, ALLOW_SCHEMA
    )
