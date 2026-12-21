# JustDNS for Home Assistant

[![Validate](https://github.com/bonderaustriaAT/justdns-homeassistant/actions/workflows/validate.yml/badge.svg)](https://github.com/bonderaustriaAT/justdns-homeassistant/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)

See and control [JustDNS](https://github.com/bonderaustriaAT/JustDNS) from Home Assistant:
queries and blocks of the last 24 hours, protection on or off, pause, cache, block lists,
updates and the state of every cluster node. Everything stays in your network: the
integration talks only to your JustDNS node, with an API token you can revoke at any time.

Deutsch: [README.de.md](README.de.md)

## Requirements

| | Minimum |
|---|---|
| **JustDNS** | **v0.56.0-rc18** or later (beta channel), or **v0.56.0** or later (stable channel) |
| Home Assistant | 2025.3 |
| HACS | 2.0 |

Older JustDNS versions have no API tokens, so setup fails with "The API token is wrong or
was revoked." Update JustDNS first: in JustDNS open **System & diagnostics**, card
**Update**; until v0.56.0 is out, set **Update channel** to **Beta** there, on every node.

## Installation

### With HACS / Marketplace (recommended)

1. In Home Assistant open **HACS** (newer versions: **Marketplace**), the three dots top right, **Custom repositories**.
2. Repository `https://github.com/bonderaustriaAT/justdns-homeassistant`, type
   **Integration**, **Add**.
3. Search for **JustDNS** in HACS or Marketplace, **Download**, then restart Home Assistant.

### Manually

Copy `custom_components/justdns` from the latest
[release](https://github.com/bonderaustriaAT/justdns-homeassistant/releases) into the
`custom_components` folder of your Home Assistant configuration and restart.

## Setup

### 1. Create an API token in JustDNS

In the JustDNS dashboard open **Account > API tokens**. In a cluster, create the token on
the main node; it works on every node after the next sync.

1. Name it, for example *Home Assistant*.
2. Pick the role. It decides which entities Home Assistant gets:

   | Role | You get |
   |---|---|
   | Viewer | All sensors and binary sensors except the cluster node sensors (read only) |
   | Editor | plus the buttons *Clear DNS cache* and *Update block lists*, and the service `allow_domain` |
   | Administrator | plus the *Protection* switch, the pause buttons, the services `pause` and `resume`, the update entity and one binary sensor per other cluster node |

   Pick the lowest role that covers what you want. A token can never do more than
   your own account.

   If the token role is changed in JustDNS later, Home Assistant notices by itself: the
   role is re-read every five minutes, and the matching entities then appear or go away.
   No reload and no new setup needed.
3. Confirm with your password (and your two-factor code, if you use one).
4. Click **Create token** and copy the token right away. It starts with `jdns_` and is
   shown only once.

### 2. Add the integration

**Settings > Devices & services > Add integration > JustDNS**, then enter:

- **Address**: the address of the JustDNS dashboard, for example
  `http://192.168.1.10:8080`.
- **API token**: the token from step 1.
- **Verify TLS certificate**: leave it on; turn it off only for a self-signed
  certificate on `https://`.

The node shows up as one device. With several JustDNS nodes, add each node as its own
entry with the same token. Changes (pause, cache, lists, allow) are sent to the main node
automatically, because the other nodes only accept reads. Home Assistant uses the main
node address from the JustDNS cluster settings; if Home Assistant cannot reach it there,
set **Main node address** in the options. The token is only sent to the main node over
the same or a safer connection (no `https` to `http`), and with certificate checks off
only to the same host.

### Options

**Settings > Devices & services > JustDNS > Configure**:

- **Update interval**: how often the figures are read (default 30 s).
- **Pause length for the switch**: how long the protection switch pauses when you turn
  it off (default 15 min).
- **Sensors per device**: adds *queries* and *blocked* sensors for every device seen in
  the last 24 hours (all nodes together, refreshed every 5 minutes, at most the 50
  busiest). They are created disabled; enable the ones you need.
- **Main node address**: only for a cluster. The main node's address as Home Assistant
  reaches it, for example `http://192.168.1.10:8080`. Empty uses the address JustDNS
  reports.

## Entities

| Entity | Type | Role |
|---|---|---|
| Queries 24 h, Blocked 24 h | Sensor | Viewer |
| Blocked share, Cache share | Sensor (%) | Viewer |
| Median response time | Sensor (ms) | Viewer |
| Active devices | Sensor | Viewer |
| Most blocked domain | Sensor | Viewer |
| Paused until | Sensor (timestamp) | Viewer |
| Current problems | Sensor (diagnostic) | Viewer |
| Protection | Binary sensor, on while blocking is active | Viewer |
| Problems | Binary sensor (problem) | Viewer |
| Clear DNS cache, Update block lists (can take up to 3 minutes) | Button | Editor |
| Protection | Switch, off pauses for the configured time | Administrator |
| Pause 5 / 15 / 60 min, Resume protection | Button | Administrator |
| JustDNS | Update with install button, see below | Administrator |
| Node *address* | Binary sensor (connectivity, on while in sync) per other cluster node | Administrator |
| *Device* queries / blocked | Sensor per device, optional | Viewer |

The figures are those of the whole cluster for the last 24 hours, the same as on the
JustDNS overview, whichever node you added (JustDNS v0.56.0-rc20 or later; older versions
report only the node you added).

**Update:** *Install* updates JustDNS with the usual safety backup. In a cluster it starts
the cluster update on the main node: all nodes update one after another, the main node
last, and the update entity shows the progress until it is done. The cluster update from
Home Assistant needs JustDNS v0.56.0-rc20 or later.

**Who may use what in Home Assistant:** the services `pause`, `resume` and
`allow_domain` are for Home Assistant administrators only. Switches and buttons follow
Home Assistant's normal rules: every Home Assistant user who sees them on a dashboard can
press them. Keep them off dashboards that children or guests use.

## Services

| Service | Fields | JustDNS role |
|---|---|---|
| `justdns.pause` | `minutes` (1 to 1440) | Administrator |
| `justdns.resume` | | Administrator |
| `justdns.allow_domain` | `domain`, optional `device` (IP address) | Editor |

With more than one JustDNS entry, add `config_entry_id` to pick the node.

Example: pause protection for 10 minutes as an action in an automation or script:

```yaml
action: justdns.pause
data:
  minutes: 10
```

The same from a dashboard button (only works for Home Assistant administrators):

```yaml
tap_action:
  action: perform-action
  perform_action: justdns.pause
  data:
    minutes: 10
```

Example: let a domain through for one device only:

```yaml
action: justdns.allow_domain
data:
  domain: example.com
  device: 192.168.1.20
```

## Troubleshooting

| Message | What to do |
|---|---|
| Cannot reach JustDNS at this address. | Check the address and port. |
| The API token is wrong or was revoked. | Create a new token; Home Assistant asks for it by itself (reauthentication). Also check that JustDNS is at least the minimum version above. |
| Too many wrong tokens from this address. | An old token is still polling from this host. Wait five minutes. |
| JustDNS refused the change | The token role is too low for this action. |
| JustDNS request failed | Home Assistant cannot reach the main node. Set **Main node address** in the options to an address Home Assistant reaches. |
| The main node address ... was not used | The main node is on `http` while this entry uses `https`, or certificate checks are off. Set **Main node address** in the options. |

**Settings > Devices & services > JustDNS**, three dots on the entry, **Download
diagnostics** gives a file for a bug report. Token, addresses, node name and ID and the
most blocked domain are removed from it.

## Privacy

The integration only talks to the JustDNS address you enter (and, in a cluster, to the
main node). No cloud, no telemetry. In JustDNS the audit log names the account for
changes made with the token; for list changes and allow rules it also shows the token's
name.

## License

[AGPL-3.0-or-later](LICENSE), like JustDNS.
