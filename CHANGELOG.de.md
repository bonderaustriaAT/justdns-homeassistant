# Changelog

Alle Aenderungen an der JustDNS-Integration fuer Home Assistant.

## [0.3.0] - 2026-12-21 (Stable)

### Allgemein

- Wird die Rolle des API-Tokens in JustDNS geaendert, merkt Home Assistant das jetzt von
  selbst. Buttons, Schalter und Update-Entitaet kommen dazu oder fallen weg, ohne die
  Integration neu einzurichten oder neu zu laden.

## [0.2.0] - 2026-12-05 (Stable)

Braucht JustDNS v0.56.0-rc20 oder neuer fuer die Cluster-Zahlen und das Cluster-Update.
Fuer alles andere reicht weiter v0.56.0-rc18.

### Zahlen

- Die Sensoren zeigen die letzten 24 Stunden des ganzen Clusters, genau wie die JustDNS
  Uebersicht, egal welche Node eingetragen ist.

### Update

- **Installieren** startet im Cluster das Cluster-Update ueber die Hauptnode: alle Nodes
  nacheinander, die Hauptnode zuletzt. Eine einzelne Node aktualisiert sich selbst.
- Die Update-Entitaet zeigt den Fortschritt, solange ein Cluster-Update laeuft.

## [0.1.0] - 2026-12-05 (Stable)

Erste Ausgabe. Braucht JustDNS v0.56.0-rc18 oder neuer (Beta) beziehungsweise v0.56.0
oder neuer (Stable), Home Assistant 2025.3 und HACS 2.0.

### Einrichtung

- Einrichtung mit Adresse und JustDNS API-Token, TLS-Pruefung, erneute Anmeldung,
  Optionen.
- Aenderungen gehen von selbst an die Hauptnode, die Adresse ist einstellbar.

### Sensoren

- Letzte 24 Stunden: Anfragen, geblockt, Anteil geblockt, Anteil aus dem Cache,
  Antwortzeit Median, aktive Geraete, meistgeblockte Domain, pausiert bis, Probleme.
- Binaersensoren fuer Schutz und Probleme sowie je anderer Cluster-Node einer.
- Sensoren je Geraet auf Wunsch.

### Steuerung

- Schalter Schutz, Buttons zum Pausieren und Fortsetzen, DNS-Cache leeren und
  Blocklisten aktualisieren.
- Update-Entitaet mit Release-Notizen, Installieren auf einer einzelnen Node.
- Dienste `justdns.pause`, `justdns.resume` und `justdns.allow_domain`, nur fuer
  Home Assistant Administratoren.

### Datenschutz

- Die Diagnosedaten enthalten weder Token noch Adressen oder Domains.
