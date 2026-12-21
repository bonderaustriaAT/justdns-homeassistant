# JustDNS für Home Assistant

[![Validate](https://github.com/bonderaustriaAT/justdns-homeassistant/actions/workflows/validate.yml/badge.svg)](https://github.com/bonderaustriaAT/justdns-homeassistant/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)

[JustDNS](https://github.com/bonderaustriaAT/JustDNS) in Home Assistant sehen und steuern:
Anfragen und Blocks der letzten 24 Stunden, Schutz an oder aus, Pause, Cache, Blocklisten,
Updates und der Zustand jeder Node im Cluster. Alles bleibt in deinem Netz: Die Integration
spricht nur mit deiner JustDNS-Node, über einen API-Token, den du jederzeit widerrufen kannst.

English: [README.md](README.md)

## Voraussetzungen

| | Mindestens |
|---|---|
| **JustDNS** | **v0.56.0-rc18** oder neuer (Beta-Kanal) oder **v0.56.0** oder neuer (Stable-Kanal) |
| Home Assistant | 2025.3 |
| HACS | 2.0 |

Ältere JustDNS-Versionen kennen keine API-Tokens, die Einrichtung scheitert dann mit "Der
API-Token ist falsch oder wurde widerrufen." Zuerst JustDNS aktualisieren: in JustDNS
**System & Diagnose**, Karte **Update**; bis v0.56.0 erscheint, dort den **Update-Kanal**
auf **Beta** stellen, auf jeder Node.

## Installation

### Mit HACS / Marketplace (empfohlen)

1. In Home Assistant **HACS** (neuere Versionen: **Marketplace**) öffnen, oben rechts die drei Punkte, **Benutzerdefinierte
   Repositories**.
2. Repository `https://github.com/bonderaustriaAT/justdns-homeassistant`, Typ
   **Integration**, **Hinzufügen**.
3. In HACS oder Marketplace nach **JustDNS** suchen, **Herunterladen**, danach Home Assistant neu starten.

### Von Hand

`custom_components/justdns` aus dem neuesten
[Release](https://github.com/bonderaustriaAT/justdns-homeassistant/releases) in den Ordner
`custom_components` deiner Home-Assistant-Konfiguration kopieren und neu starten.

## Einrichtung

### 1. API-Token in JustDNS erstellen

Im JustDNS-Dashboard **Konto > API-Tokens** öffnen. Im Cluster den Token auf der
Hauptnode erstellen; nach dem nächsten Abgleich gilt er auf allen Nodes.

1. Einen Namen vergeben, zum Beispiel *Home Assistant*.
2. Die Rolle wählen. Sie bestimmt, welche Entitäten Home Assistant bekommt:

   | Rolle | Du bekommst |
   |---|---|
   | Betrachter | Alle Sensoren und Binärsensoren außer denen der Cluster-Nodes (nur lesen) |
   | Bearbeiter | dazu die Buttons *DNS-Cache leeren* und *Blocklisten aktualisieren* und den Dienst `allow_domain` |
   | Administrator | dazu den Schalter *Schutz*, die Pause-Buttons, die Dienste `pause` und `resume`, die Update-Entität und je anderer Cluster-Node einen Binärsensor |

   Nimm die niedrigste Rolle, die reicht. Ein Token darf nie mehr als dein eigenes Konto.

   Wird die Rolle des Tokens in JustDNS später geändert, merkt Home Assistant das von
   selbst: die Rolle wird alle fünf Minuten neu gelesen, danach kommen die passenden
   Entitäten dazu oder fallen weg. Neu laden oder neu einrichten ist nicht nötig.
3. Mit deinem Passwort bestätigen (und dem Zwei-Faktor-Code, falls aktiv).
4. **Token erstellen** klicken und den Token sofort kopieren. Er beginnt mit `jdns_` und
   wird nur einmal angezeigt.

### 2. Integration hinzufügen

**Einstellungen > Geräte & Dienste > Integration hinzufügen > JustDNS**, dann eintragen:

- **Adresse**: die Adresse des JustDNS-Dashboards, zum Beispiel
  `http://192.168.1.10:8080`.
- **API-Token**: der Token aus Schritt 1.
- **TLS-Zertifikat prüfen**: anlassen, nur bei einem selbst signierten Zertifikat unter
  `https://` ausschalten.

Die Node erscheint als ein Gerät. Bei mehreren JustDNS-Nodes jede Node als eigenen
Eintrag mit demselben Token hinzufügen. Änderungen (Pause, Cache, Listen, Freigabe) gehen
automatisch an die Hauptnode, weil die anderen Nodes nur Lesezugriffe annehmen. Home
Assistant nimmt dafür die Adresse der Hauptnode aus den Cluster-Einstellungen von JustDNS;
erreicht Home Assistant sie dort nicht, in den Optionen **Adresse der Hauptnode**
eintragen. Der Token geht an die Hauptnode nur über eine gleich sichere oder sicherere
Verbindung (kein `https` zu `http`), bei abgeschalteter Zertifikatsprüfung nur an
denselben Host.

### Optionen

**Einstellungen > Geräte & Dienste > JustDNS > Konfigurieren**:

- **Abfrageintervall**: wie oft die Zahlen gelesen werden (Standard 30 s).
- **Pausendauer für den Schalter**: wie lange der Schutz-Schalter pausiert, wenn du ihn
  ausschaltest (Standard 15 Min).
- **Sensoren je Gerät**: legt für jedes Gerät der letzten 24 Stunden Sensoren *Anfragen*
  und *geblockt* an (alle Nodes zusammen, alle 5 Minuten aktualisiert, höchstens die 50
  aktivsten). Sie sind deaktiviert; schalte die gewünschten ein.
- **Adresse der Hauptnode**: nur im Cluster. Die Adresse der Hauptnode, wie Home
  Assistant sie erreicht, zum Beispiel `http://192.168.1.10:8080`. Leer nimmt die
  Adresse, die JustDNS meldet.

## Entitäten

| Entität | Art | Rolle |
|---|---|---|
| Anfragen 24 h, Geblockt 24 h | Sensor | Betrachter |
| Anteil geblockt, Anteil aus dem Cache | Sensor (%) | Betrachter |
| Antwortzeit Median | Sensor (ms) | Betrachter |
| Aktive Geräte | Sensor | Betrachter |
| Meistgeblockte Domain | Sensor | Betrachter |
| Pausiert bis | Sensor (Zeitpunkt) | Betrachter |
| Aktuelle Probleme | Sensor (Diagnose) | Betrachter |
| Schutz | Binärsensor, an solange geblockt wird | Betrachter |
| Probleme | Binärsensor (Problem) | Betrachter |
| DNS-Cache leeren, Blocklisten aktualisieren (kann bis zu 3 Minuten dauern) | Button | Bearbeiter |
| Schutz | Schalter, aus pausiert für die eingestellte Zeit | Administrator |
| 5 / 15 / 60 Min pausieren, Schutz fortsetzen | Button | Administrator |
| JustDNS | Update mit Installieren-Button, siehe unten | Administrator |
| Node *Adresse* | Binärsensor (Verbindung, an solange synchron) je anderer Cluster-Node | Administrator |
| *Gerät* Anfragen / geblockt | Sensor je Gerät, optional | Betrachter |

Die Zahlen gelten für den ganzen Cluster und die letzten 24 Stunden, wie in der Übersicht
von JustDNS, egal welche Node du einträgst (JustDNS v0.56.0-rc20 oder neuer; ältere
Versionen melden nur die eingetragene Node).

**Update:** *Installieren* aktualisiert JustDNS mit der üblichen Sicherung. Im Cluster
startet es das Cluster-Update auf der Hauptnode: Alle Nodes werden nacheinander
aktualisiert, die Hauptnode zuletzt, und die Update-Entität zeigt den Fortschritt, bis es
fertig ist. Das Cluster-Update aus Home Assistant braucht JustDNS v0.56.0-rc20 oder neuer.

**Wer in Home Assistant was darf:** Die Dienste `pause`, `resume` und `allow_domain`
dürfen nur Home-Assistant-Administratoren aufrufen. Schalter und Buttons folgen den
normalen Regeln von Home Assistant: Jeder Home-Assistant-Benutzer, der sie auf einem
Dashboard sieht, kann sie drücken. Halte sie von Dashboards fern, die Kinder oder Gäste
nutzen.

## Dienste

| Dienst | Felder | JustDNS-Rolle |
|---|---|---|
| `justdns.pause` | `minutes` (1 bis 1440) | Administrator |
| `justdns.resume` | | Administrator |
| `justdns.allow_domain` | `domain`, optional `device` (IP-Adresse) | Bearbeiter |

Bei mehreren JustDNS-Einträgen mit `config_entry_id` die Node wählen.

Beispiel: Schutz für 10 Minuten pausieren, als Aktion in einer Automation oder einem
Skript:

```yaml
action: justdns.pause
data:
  minutes: 10
```

Dasselbe als Dashboard-Button (klappt nur für Home-Assistant-Administratoren):

```yaml
tap_action:
  action: perform-action
  perform_action: justdns.pause
  data:
    minutes: 10
```

Beispiel: eine Domain nur für ein Gerät freigeben:

```yaml
action: justdns.allow_domain
data:
  domain: example.com
  device: 192.168.1.20
```

## Fehlersuche

| Meldung | Was tun |
|---|---|
| JustDNS ist unter dieser Adresse nicht erreichbar. | Adresse und Port prüfen. |
| Der API-Token ist falsch oder wurde widerrufen. | Neuen Token erstellen; Home Assistant fragt von selbst danach (erneute Anmeldung). Auch prüfen, ob JustDNS mindestens die Version oben hat. |
| Zu viele falsche Tokens von dieser Adresse. | Ein alter Token fragt von diesem Host noch an. Fünf Minuten warten. |
| JustDNS hat die Änderung abgelehnt | Die Rolle des Tokens reicht für die Aktion nicht. |
| JustDNS-Anfrage fehlgeschlagen | Home Assistant erreicht die Hauptnode nicht. In den Optionen **Adresse der Hauptnode** eintragen, die Home Assistant erreicht. |
| Die Adresse der Hauptnode ... wurde nicht verwendet | Die Hauptnode läuft auf `http`, dieser Eintrag auf `https`, oder die Zertifikatsprüfung ist aus. In den Optionen **Adresse der Hauptnode** eintragen. |

**Einstellungen > Geräte & Dienste > JustDNS**, drei Punkte am Eintrag,
**Diagnosedaten herunterladen** liefert eine Datei für einen Fehlerbericht. Token,
Adressen, Node-Name und ID und die meistgeblockte Domain sind darin entfernt.

## Datenschutz

Die Integration spricht nur mit der JustDNS-Adresse, die du einträgst (und im Cluster mit
der Hauptnode). Keine Cloud, keine Telemetrie. Im Audit-Log von JustDNS steht bei
Änderungen über den Token das Konto; bei Listen und Freigaben zusätzlich der Name des
Tokens.

## Lizenz

[AGPL-3.0-or-later](LICENSE), wie JustDNS.
