"""Setup, entities and services."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
import pytest

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.justdns.api import JustDNSAuthError
from custom_components.justdns.const import DOMAIN, ROLE_INTERVAL

from .conftest import summary


async def setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_admin_gets_all_entities(hass: HomeAssistant, mock_client, entry) -> None:
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.dns1_queries_24_h").state == "1000"
    assert hass.states.get("sensor.dns1_blocked_share").state == "25.0"
    assert hass.states.get("sensor.dns1_cache_share").state == "40.0"
    assert hass.states.get("sensor.dns1_most_blocked_domain").state == "ads.example"
    assert hass.states.get("binary_sensor.dns1_protection").state == "on"
    assert hass.states.get("switch.dns1_protection").state == "on"
    assert hass.states.get("button.dns1_clear_dns_cache") is not None
    assert hass.states.get("update.dns1_justdns").state == "on"
    assert hass.states.get("binary_sensor.dns1_node_192_168_1_11_8080").state == "on"


@pytest.mark.parametrize("role", ["viewer"])
async def test_viewer_gets_no_controls(hass: HomeAssistant, mock_client, entry) -> None:
    await setup(hass, entry)
    assert hass.states.get("sensor.dns1_queries_24_h") is not None
    assert hass.states.get("switch.dns1_protection") is None
    assert hass.states.get("button.dns1_clear_dns_cache") is None
    assert hass.states.get("update.dns1_justdns") is None


@pytest.mark.parametrize("role", ["editor"])
async def test_editor_gets_cache_and_lists(hass: HomeAssistant, mock_client, entry) -> None:
    await setup(hass, entry)
    assert hass.states.get("button.dns1_clear_dns_cache") is not None
    assert hass.states.get("button.dns1_pause_5_min") is None


@pytest.mark.parametrize("role", ["viewer"])
async def test_upgraded_token_brings_controls(
    hass: HomeAssistant, mock_client, entry, freezer: FrozenDateTimeFactory
) -> None:
    await setup(hass, entry)
    assert hass.states.get("button.dns1_clear_dns_cache") is None

    mock_client.account.return_value = {"username": "admin", "role": "admin"}
    mock_client.integration.return_value = summary(admin=True)
    freezer.tick(ROLE_INTERVAL + timedelta(seconds=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await hass.async_block_till_done()

    assert hass.states.get("button.dns1_clear_dns_cache") is not None
    assert hass.states.get("switch.dns1_protection") is not None


@pytest.mark.parametrize("role", ["admin"])
async def test_unchanged_role_does_not_reload(
    hass: HomeAssistant, mock_client, entry, freezer: FrozenDateTimeFactory
) -> None:
    await setup(hass, entry)
    before = mock_client.account.await_count
    freezer.tick(ROLE_INTERVAL + timedelta(seconds=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert mock_client.account.await_count > before
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("button.dns1_clear_dns_cache") is not None


async def test_switch_pauses_and_resumes(hass: HomeAssistant, mock_client, entry) -> None:
    await setup(hass, entry)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.dns1_protection"}, blocking=True
    )
    mock_client.pause.assert_awaited_once_with(15 * 60)
    mock_client.integration.return_value = summary(paused=True)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.dns1_protection"}, blocking=True
    )
    mock_client.resume.assert_awaited_once()


async def test_services(hass: HomeAssistant, mock_client, entry) -> None:
    await setup(hass, entry)
    await hass.services.async_call(DOMAIN, "pause", {"minutes": 5}, blocking=True)
    mock_client.pause.assert_awaited_with(300)
    await hass.services.async_call(
        DOMAIN,
        "allow_domain",
        {"domain": "Example.COM.", "device": "192.168.1.20"},
        blocking=True,
    )
    mock_client.allow_domain.assert_awaited_with("example.com", "192.168.1.20")


async def test_revoked_token_starts_reauth(hass: HomeAssistant, mock_client, entry) -> None:
    mock_client.account.side_effect = JustDNSAuthError("401")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(flow["context"]["source"] == "reauth" for flow in flows)


async def test_unload(hass: HomeAssistant, mock_client, entry) -> None:
    await setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_device_sensors_are_disabled_by_default(
    hass: HomeAssistant, mock_client, entry
) -> None:
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"device_sensors": True})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    found = [
        e for e in er.async_entries_for_config_entry(registry, entry.entry_id)
        if "device_total" in e.unique_id
    ]
    assert found and found[0].disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_install_in_cluster_starts_cluster_update(
    hass: HomeAssistant, mock_client, entry
) -> None:
    await setup(hass, entry)
    await hass.services.async_call(
        "update", "install", {"entity_id": "update.dns1_justdns"}, blocking=True
    )
    mock_client.start_cluster_update.assert_awaited_once()
    mock_client.start_update.assert_not_awaited()


async def test_install_on_single_node_updates_locally(
    hass: HomeAssistant, mock_client, entry
) -> None:
    single = summary()
    single.pop("nodes")
    mock_client.integration.return_value = single
    await setup(hass, entry)
    await hass.services.async_call(
        "update", "install", {"entity_id": "update.dns1_justdns"}, blocking=True
    )
    mock_client.start_update.assert_awaited_once()
    mock_client.start_cluster_update.assert_not_awaited()


async def test_running_cluster_update_shows_progress(
    hass: HomeAssistant, mock_client, entry
) -> None:
    running = summary()
    running["update"]["clusterRunning"] = True
    mock_client.integration.return_value = running
    await setup(hass, entry)
    assert hass.states.get("update.dns1_justdns").attributes["in_progress"] is True
