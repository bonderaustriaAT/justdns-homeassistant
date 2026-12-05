"""JustDNS integration."""

from __future__ import annotations

from homeassistant.const import CONF_TOKEN, CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import JustDNSAuthError, JustDNSClient, JustDNSError
from .const import CONF_VERIFY_SSL, DOMAIN
from .coordinator import JustDNSConfigEntry, JustDNSCoordinator
from .services import async_setup_services

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.UPDATE,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the services once."""
    async_setup_services(hass)
    return True


def build_client(hass: HomeAssistant, data: dict) -> JustDNSClient:
    verify = bool(data.get(CONF_VERIFY_SSL, True))
    return JustDNSClient(
        async_get_clientsession(hass, verify_ssl=verify),
        data[CONF_URL],
        data[CONF_TOKEN],
        verify,
    )


async def async_setup_entry(hass: HomeAssistant, entry: JustDNSConfigEntry) -> bool:
    """Set up one node."""
    client = build_client(hass, dict(entry.data))
    try:
        account = await client.account()
    except JustDNSAuthError as err:
        raise ConfigEntryAuthFailed(str(err)) from err
    except JustDNSError as err:
        raise ConfigEntryNotReady(str(err)) from err

    coordinator = JustDNSCoordinator(hass, entry, client, account.get("role", "viewer"))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    options = dict(entry.options)

    async def _reload_on_options(hass: HomeAssistant, entry: JustDNSConfigEntry) -> None:
        # Data changes (reauth) reload through the flow already.
        if dict(entry.options) != options:
            await hass.config_entries.async_reload(entry.entry_id)

    entry.async_on_unload(entry.add_update_listener(_reload_on_options))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: JustDNSConfigEntry) -> bool:
    """Unload one node."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
