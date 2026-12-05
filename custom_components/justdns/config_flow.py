"""Config flow: address + API token, reauth, options."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    JustDNSAuthError,
    JustDNSConnectionError,
    JustDNSError,
    JustDNSForbiddenError,
    JustDNSRateLimitError,
)
from .const import (
    CONF_DEVICE_SENSORS,
    CONF_PAUSE_MINUTES,
    CONF_PRIMARY_URL,
    CONF_SCAN_INTERVAL,
    CONF_VERIFY_SSL,
    DEFAULT_PAUSE_MINUTES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_PAUSE_MINUTES,
    MIN_SCAN_INTERVAL,
)

TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def normalize_url(raw: str) -> str | None:
    """Origin only (scheme://host[:port]); http when no scheme is given."""
    url = raw.strip()
    if "://" not in url:
        url = f"http://{url}"
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    if parts.username or parts.password or parts.query or parts.fragment:
        return None
    if parts.path not in ("", "/"):
        return None
    return f"{parts.scheme}://{parts.netloc}"


async def validate(hass, data: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """Summary and role, or raise."""
    from . import build_client  # noqa: PLC0415

    client = build_client(hass, data)
    account = await client.account()
    summary = await client.integration()
    return summary, str(account.get("role", "viewer"))


def error_key(err: Exception) -> str:
    if isinstance(err, JustDNSAuthError):
        return "invalid_auth"
    if isinstance(err, JustDNSRateLimitError):
        return "rate_limited"
    if isinstance(err, JustDNSForbiddenError):
        return "forbidden"
    if isinstance(err, JustDNSConnectionError):
        return "cannot_connect"
    return "unknown"


class JustDNSConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a JustDNS node."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {
                CONF_URL: normalize_url(user_input[CONF_URL]),
                CONF_TOKEN: user_input[CONF_TOKEN].strip(),
                CONF_VERIFY_SSL: user_input.get(CONF_VERIFY_SSL, True),
            }
            if data[CONF_URL] is None:
                errors[CONF_URL] = "invalid_url"
            else:
                try:
                    summary, _role = await validate(self.hass, data)
                except JustDNSError as err:
                    errors["base"] = error_key(err)
                else:
                    await self.async_set_unique_id(summary.get("nodeId") or data[CONF_URL])
                    self._abort_if_unique_id_configured(updates=data)
                    title = summary.get("nodeName") or urlparse(data[CONF_URL]).hostname
                    return self.async_create_entry(title=title, data=data)

        defaults = user_input or {}
        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default=defaults.get(CONF_URL, "")): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.URL)
                ),
                vol.Required(CONF_TOKEN): TOKEN_SELECTOR,
                vol.Optional(
                    CONF_VERIFY_SSL, default=defaults.get(CONF_VERIFY_SSL, True)
                ): BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**entry.data, CONF_TOKEN: user_input[CONF_TOKEN].strip()}
            try:
                summary, _role = await validate(self.hass, data)
            except JustDNSError as err:
                errors["base"] = error_key(err)
            else:
                await self.async_set_unique_id(summary.get("nodeId") or entry.unique_id)
                self._abort_if_unique_id_mismatch(reason="wrong_node")
                return self.async_update_reload_and_abort(entry, data=data)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): TOKEN_SELECTOR}),
            description_placeholders={"url": entry.data[CONF_URL]},
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return JustDNSOptionsFlow()


class JustDNSOptionsFlow(OptionsFlow):
    """Interval, device sensors, pause length."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            primary = (user_input.get(CONF_PRIMARY_URL) or "").strip()
            primary_url = normalize_url(primary) if primary else ""
            if primary_url is None:
                errors[CONF_PRIMARY_URL] = "invalid_url"
            else:
                return self.async_create_entry(
                    data={
                        CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                        CONF_DEVICE_SENSORS: bool(user_input[CONF_DEVICE_SENSORS]),
                        CONF_PAUSE_MINUTES: int(user_input[CONF_PAUSE_MINUTES]),
                        CONF_PRIMARY_URL: primary_url,
                    }
                )
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL,
                        max=3600,
                        step=5,
                        unit_of_measurement="s",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_PAUSE_MINUTES,
                    default=options.get(CONF_PAUSE_MINUTES, DEFAULT_PAUSE_MINUTES),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=1,
                        max=MAX_PAUSE_MINUTES,
                        step=1,
                        unit_of_measurement="min",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_DEVICE_SENSORS,
                    default=options.get(CONF_DEVICE_SENSORS, False),
                ): BooleanSelector(),
                vol.Optional(
                    CONF_PRIMARY_URL,
                    description={"suggested_value": options.get(CONF_PRIMARY_URL, "")},
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
