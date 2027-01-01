# HIF!E Manager

Unabhängige Home-Assistant-App zur Verwaltung mehrerer FRITZ!Boxen im gleichen Heimnetz. HIF!E Manager zeigt Mesh-Verbindungen, vergleicht Geräteprofile und kann manuell vergebene Gerätenamen von einer Quellbox auf eine Zielbox übertragen. Die Beta verwendet TR-064 und interne, versionsabhängige Schnittstellen von FRITZ!OS. Kein offizielles Produkt von FRITZ! oder Home Assistant.

## Installation unter Home Assistant OS

[![Repository in Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fohkaja%2Fhive-network-manager)

1. Über den Button das Repository hinzufügen. Alternativ unter **Einstellungen → Apps → App installieren → ⋮ → Repositories** die URL `https://github.com/ohkaja/hive-network-manager` eintragen.
2. **HIF!E Manager** suchen, installieren und starten. Der erste Build benötigt Internetzugriff. Unterstützt werden amd64 und aarch64.
3. **Weboberfläche öffnen** und die Boxen einzeln hinzufügen. Für die manuelle Verwaltung können die Automationszugänge leer bleiben.
4. Vor dem ersten Schreibzugriff die betroffene Box sichern und die Vorschau prüfen.

Siehe [Anleitung](hive/DOCS.md) und [lokale Installation oder Windows-Demo](hive/README.md). Bei Installation über das Repository in Automationen die tatsächlich installierte App auswählen. Die Beispiel-ID `local_hive_network` gilt nur für die lokale Installation.

## Namensabgleich ab 0.7.0

[Blueprint direkt in Home Assistant importieren](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fohkaja%2Fhive-network-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhive%2Fhive_namen.yaml)

In Home Assistant eine Automation erstellen und aktivieren. Quelle und Ziel jeweils über die Geräteauswahl **oder** die IPv4-Adresse angeben. Die Auswahlliste stammt aus dem HA-Geräteregister. Pro Gerät wird genau eine MAC benötigt, die der Haupt-MAC einer freigegebenen Box entspricht. Wenn die Box fehlt oder eine andere Schnittstelle gemeldet wird, das Gerätefeld leeren und die IPv4-Adresse verwenden. Die App prüft die Identität erneut vor der Übernahme.

**Auch bei bestehenden Automationen** muss in der App „Automatische Änderungen erlauben“ eingeschaltet sein, bevor ein Auftrag im Schreibmodus ausgeführt wird. Zunächst die Vorschau testen. Nach einem Update den Blueprint für die neuen Felder erneut importieren. Bestehende IPv4-Eingaben bleiben unterstützt. Der Statusbereich zeigt den letzten empfangenen Auftrag, keine Live-Abfrage der HA-Automation. Die Seite nach dem Lauf aktualisieren. Geprüft zählt Quellprofile nach Abzug geschützter und explizit ausgeschlossener MACs. Geändert zählt bestätigte Schreibvorgänge.

### App-Konfiguration

- `allowed_boxes` enthält die erlaubten Box-Adressen, beispielsweise `192.168.10.1,192.168.10.2`. Leer erlaubt alle von der App unterstützten privaten Box-Adressen. Die Liste begrenzt die Ziele der App. Home Assistant regelt den Zugang zur Oberfläche über Ingress.
- `allowed_directions` begrenzt Automationsaufträge, auch Vorschauen. Beispiel für eine Richtung ist `192.168.10.2>192.168.10.1`. Mehrere Paare durch Komma trennen. Leer erlaubt beide Richtungen, soweit `fixed_source` dies zulässt.
- `read_only` sperrt Änderungen auf allen Boxen. Lokale App-Zugänge lassen sich weiter verwalten.
- `allow_auto_apply` ist standardmäßig aus. Der Nur-Lese-Modus hat Vorrang. Bei unterschiedlichen Änderungslimits in App und Blueprint gilt das kleinere Limit.
- Nach dem Speichern der Optionen die App neu starten.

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
