"""Config flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.justdns.api import JustDNSAuthError, JustDNSConnectionError
from custom_components.justdns.const import DOMAIN

from .conftest import TOKEN


async def test_user_flow_creates_entry(hass: HomeAssistant, mock_client) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: "192.168.1.10:8080/", CONF_TOKEN: f" {TOKEN} "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "dns1"
    assert result["data"][CONF_URL] == "http://192.168.1.10:8080"
    assert result["data"][CONF_TOKEN] == TOKEN
    assert result["result"].unique_id == "node-a"


async def test_user_flow_errors(hass: HomeAssistant, mock_client) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    mock_client.account.side_effect = JustDNSAuthError("401")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: "http://dns1:8080", CONF_TOKEN: "jdns_x"}
    )
    assert result["errors"] == {"base": "invalid_auth"}

    mock_client.account.side_effect = JustDNSConnectionError("down")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: "http://dns1:8080", CONF_TOKEN: "jdns_x"}
    )
    assert result["errors"] == {"base": "cannot_connect"}

    mock_client.account.side_effect = None
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: "http://dns1:8080", CONF_TOKEN: "jdns_x"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_duplicate_node_aborts(hass: HomeAssistant, mock_client, entry) -> None:
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: "http://dns1:8080", CONF_TOKEN: TOKEN}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_replaces_token(hass: HomeAssistant, mock_client, entry) -> None:
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_TOKEN: "jdns_new"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_TOKEN] == "jdns_new"
