# HIVE Network Manager

Unabhängige Home-Assistant-App zur Verwaltung mehrerer FRITZ!Boxen im gleichen Heimnetz. HIVE zeigt Mesh-Verbindungen, vergleicht Geräteprofile und kann manuell vergebene Gerätenamen von einer Quellbox auf eine Zielbox übertragen. Die Beta verwendet TR-064 und interne, versionsabhängige Schnittstellen von FRITZ!OS. Kein offizielles Produkt von FRITZ! oder Home Assistant.

## Installation

- Bei privatem Repository die Quellen herunterladen und nur den Ordner `hive` in die Samba-Freigabe `local_apps` kopieren. Einstellungen → Apps → App installieren → Menü → Nach Updates suchen. Unter „Lokale Apps“ HIVE installieren. Für Updates den Ordner ersetzen und erneut nach Updates suchen.
- Wenn der Supervisor die Git-URL lesen kann, unter Einstellungen → Apps → App installieren → Menü → Repositories die Repository-URL hinzufügen. Anschließend die App auswählen und installieren. Keine Zugangsdaten in Git-URLs eintragen.
- Über die App-Oberfläche die eigenen Boxen verbinden. In der [Anleitung](hive/DOCS.md) stehen Details zur Einrichtung. Für einen Test ohne Box ist die [Windows-Demo](hive/README.md) enthalten.

## Automatisierung

Die [Blaupause](blueprints/automation/hive/hive_namen.yaml) in den gleichnamigen Unterordner von /config kopieren und die Automationen neu laden. In der Blaupause die installierte HIVE-App auswählen. Bei der Auswahl von Quelle und Ziel die IPv4-Adressen der Boxen angeben. Zuerst eine Vorschau ausführen und das Ergebnis prüfen. Die Option fixed_source kann die Richtung festlegen.

## Betrieb und Datenschutz

Nur in vertrauenswürdigen Netzen verwenden. Die Kommunikation mit den Routern nutzt HTTP. Für die Automatisierung werden die Zugangsdaten in den App-Optionen gespeichert. Vor Änderungen eine vollständige Sicherung der Zielbox erstellen. Keine Supportdaten, Zugangsdaten oder privaten Gerätelisten in Git oder Issues hochladen.

## Tests

Im Ordner hive unter Python 3.12 in einer virtuellen Umgebung ausführen.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
```

Der Docker-Build installiert die in requirements.txt aufgeführten externen Pakete. Die jeweiligen Lizenzbedingungen der Abhängigkeiten gelten unabhängig von diesem Projekt.
