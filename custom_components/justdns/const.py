"""Constants for JustDNS."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "justdns"

CONF_VERIFY_SSL = "verify_ssl"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_DEVICE_SENSORS = "device_sensors"
CONF_PAUSE_MINUTES = "pause_minutes"
CONF_PRIMARY_URL = "primary_url"

DEFAULT_SCAN_INTERVAL = 30
MIN_SCAN_INTERVAL = 10
DEFAULT_PAUSE_MINUTES = 15
MAX_PAUSE_MINUTES = 24 * 60

# Device share is a heavier read: refreshed at most this often.
DEVICE_SHARE_INTERVAL = timedelta(minutes=5)

# Token role is re-read at most this often: a change reloads the entry.
ROLE_INTERVAL = timedelta(minutes=5)

ROLE_RANK = {"portal": 0, "viewer": 1, "editor": 2, "admin": 3}

ATTR_DOMAIN = "domain"
ATTR_DEVICE = "device"
ATTR_MINUTES = "minutes"
ATTR_CONFIG_ENTRY = "config_entry_id"

SERVICE_PAUSE = "pause"
SERVICE_RESUME = "resume"
SERVICE_ALLOW_DOMAIN = "allow_domain"
