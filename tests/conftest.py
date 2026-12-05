"""Shared fixtures: a mocked JustDNS node."""

from __future__ import annotations

from collections.abc import Generator
import time
from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.const import CONF_TOKEN, CONF_URL
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.justdns.const import CONF_VERIFY_SSL, DOMAIN

URL = "http://192.168.1.10:8080"
TOKEN = "jdns_test"


def summary(admin: bool = True, paused: bool = False) -> dict:
    data = {
        "version": "v0.56.0-rc18",
        "nodeId": "node-a",
        "nodeName": "dns1",
        "isPrimary": True,
        "day": {
            "total": 1000,
            "blocked": 250,
            "cached": 400,
            "medianMs": 3.2,
            "activeClients": 12,
            "topBlocked": "ads.example",
        },
        "problems": 0,
    }
    if paused:
        data["pausedUntilMs"] = int(time.time() * 1000) + 600_000
    if admin:
        data["update"] = {
            "current": "v0.56.0-rc18",
            "latest": "v0.56.0",
            "available": True,
            "releaseUrl": "https://github.com/bonderaustriaAT/JustDNS/releases",
            "clusterRunning": False,
        }
        data["nodes"] = [
            {
                "nodeId": "node-b",
                "url": "http://192.168.1.11:8080",
                "version": "v0.56.0-rc18",
                "lastSyncMs": 1,
                "inSync": True,
            }
        ]
    return data


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components in every test."""
    return


@pytest.fixture
def role() -> str:
    return "admin"


@pytest.fixture
def mock_client(role: str) -> Generator[AsyncMock]:
    """Patch every API call on the client class."""
    base = "custom_components.justdns.api.JustDNSClient"
    with (
        patch(f"{base}.account", new_callable=AsyncMock) as account,
        patch(f"{base}.integration", new_callable=AsyncMock) as integration,
        patch(f"{base}.device_share", new_callable=AsyncMock) as share,
        patch(f"{base}.pause", new_callable=AsyncMock) as pause,
        patch(f"{base}.resume", new_callable=AsyncMock) as resume,
        patch(f"{base}.clear_cache", new_callable=AsyncMock) as clear_cache,
        patch(f"{base}.refresh_lists", new_callable=AsyncMock) as refresh_lists,
        patch(f"{base}.allow_domain", new_callable=AsyncMock) as allow_domain,
        patch(f"{base}.start_update", new_callable=AsyncMock) as start_update,
        patch(
            f"{base}.start_cluster_update", new_callable=AsyncMock
        ) as start_cluster_update,
    ):
        account.return_value = {"username": "admin", "role": role}
        integration.return_value = summary(admin=role == "admin")
        share.return_value = [{"target": "Laptop", "total": 50, "blocked": 5}]
        mock = AsyncMock()
        mock.account = account
        mock.integration = integration
        mock.device_share = share
        mock.pause = pause
        mock.resume = resume
        mock.clear_cache = clear_cache
        mock.refresh_lists = refresh_lists
        mock.allow_domain = allow_domain
        mock.start_update = start_update
        mock.start_cluster_update = start_cluster_update
        yield mock


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id="node-a",
        title="dns1",
        data={CONF_URL: URL, CONF_TOKEN: TOKEN, CONF_VERIFY_SSL: True},
    )
