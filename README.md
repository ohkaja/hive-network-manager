# HIF!E Manager

Unabhängige Home-Assistant-App zur Verwaltung mehrerer FRITZ!Boxen im gleichen Heimnetz. HIF!E Manager zeigt Mesh-Verbindungen, vergleicht Geräteprofile und kann manuell vergebene Gerätenamen von einer Quellbox auf eine Zielbox übertragen. Die Beta verwendet TR-064 und interne, versionsabhängige Schnittstellen von FRITZ!OS. Kein offizielles Produkt von FRITZ! oder Home Assistant.

## Installation unter Home Assistant OS

[![Repository in Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fohkaja%2Fhive-network-manager)

1. Über den Button das Repository hinzufügen. Alternativ unter **Einstellungen → Apps → App installieren → ⋮ → Repositories** die URL `https://github.com/ohkaja/hive-network-manager` eintragen.
2. **HIF!E Manager** suchen, installieren und starten. Der erste Build benötigt Internetzugriff. Unterstützt werden amd64 und aarch64.
3. **Weboberfläche öffnen** und die Boxen einzeln hinzufügen. Für die manuelle Verwaltung können die Automationszugänge leer bleiben.
4. Vor dem ersten Schreibzugriff die betroffene Box sichern und die Vorschau prüfen.

Siehe [Anleitung](hive/DOCS.md) und [lokale Installation oder Windows-Demo](hive/README.md). Bei Installation über das Repository in Automationen die tatsächlich installierte App auswählen. Die Beispiel-ID `local_hive_network` gilt nur für die lokale Installation.

## Automatisierung

Die [Blaupause](blueprints/automation/hive/hive_namen.yaml) in den gleichnamigen Unterordner von /config kopieren und die Automationen neu laden. In der Blaupause die installierte App HIF!E Manager auswählen. Bei der Auswahl von Quelle und Ziel die IPv4-Adressen der Boxen angeben. Zuerst eine Vorschau ausführen und das Ergebnis prüfen. Die Option fixed_source kann die Richtung festlegen.

## Betrieb und Datenschutz

Nur in vertrauenswürdigen Netzen verwenden. Die Kommunikation mit den Routern nutzt HTTP. Für die Automatisierung werden die Zugangsdaten in den App-Optionen gespeichert. Vor Änderungen eine vollständige Sicherung der Zielbox erstellen. Keine Supportdaten, Zugangsdaten oder privaten Gerätelisten in Git oder Issues hochladen.

## Tests

Im Ordner hive unter Python 3.12 in einer virtuellen Umgebung ausführen.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
```

Der Docker-Build installiert die in requirements.txt aufgeführten externen Pakete. Die jeweiligen Lizenzbedingungen der Abhängigkeiten gelten unabhängig von diesem Projekt.

## Risiken und Haftung

Diese Beta kann aktive Geräteprofile, DHCP-Reservierungen und Mesh-Verbindungen ändern oder entfernen. Dabei können Einstellungen verloren gehen und Geräte unerreichbar werden. Nach einem FRITZ!OS-Update zuerst lesend prüfen, ob die angezeigten Daten stimmen. Für die Wiederherstellung eine aktuelle Sicherung bereithalten.

Die Software wird ohne Gewähr bereitgestellt. Die Haftungsbeschränkung der [MIT-Lizenz](LICENSE) gilt im gesetzlich zulässigen Umfang. Zwingende gesetzliche Ansprüche bleiben unberührt.

## Marken und Lizenz

FRITZ!, FRITZ!Box, FRITZ!OS und Home Assistant sind Marken der jeweiligen Rechteinhaber. Die Namen beschreiben die Kompatibilität. HIF!E Manager ist ein unabhängiges Projekt und wird von den Markeninhabern weder herausgegeben noch unterstützt.

Der eigene Projektcode steht unter der [MIT-Lizenz](LICENSE). Bei Weitergabe den Urheberrechts- und Lizenzhinweis beibehalten.
