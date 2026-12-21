# Changelog

All changes to the JustDNS integration for Home Assistant.

## [0.3.0] - 2026-12-21 (Stable)

### General

- When the API token role is changed in JustDNS, Home Assistant now notices by itself.
  Buttons, switch and update entity appear or go away without setting the integration up
  again or reloading it.

## [0.2.0] - 2026-12-05 (Stable)

Needs JustDNS v0.56.0-rc20 or later for the cluster figures and the cluster update.
Everything else still works with v0.56.0-rc18.

### Figures

- The sensors show the whole cluster's last 24 hours, the same as the JustDNS overview,
  whichever node you added.

### Update

- **Install** starts the cluster update on the main node in a cluster: all nodes in
  order, main node last. A single node updates itself.
- The update entity shows progress while a cluster update runs.

## [0.1.0] - 2026-12-05 (Stable)

First release. Needs JustDNS v0.56.0-rc18 or later (beta) or v0.56.0 or later (stable),
Home Assistant 2025.3 and HACS 2.0.

### Setup

- Setup with address and JustDNS API token, TLS check, reauthentication, options.
- Changes are sent to the main node automatically, the address can be set.

### Sensors

- Last 24 hours: queries, blocked, blocked share, cache share, median response time,
  active devices, most blocked domain, paused until, problems.
- Binary sensors for protection and problems, and one per other cluster node.
- Sensors per device on request.

### Controls

- Protection switch, buttons to pause and resume, clear the DNS cache and update the
  block lists.
- Update entity with release notes, install on a single node.
- Services `justdns.pause`, `justdns.resume` and `justdns.allow_domain`, for Home
  Assistant administrators only.

### Privacy

- Diagnostics contain no token, no addresses and no domains.
