# HIF!E Manager

HIF!E Manager verwaltet eine oder mehrere FRITZ!Boxen im selben Heimnetz über Home Assistant. Die App vergleicht Gerätenamen, zeigt Mesh-Verbindungen und verwaltet DHCP-Reservierungen. Mesh-Master, DHCP-Server und DNS-Dienst können auf unterschiedlichen Boxen laufen.

**Beta · Stand 0.15.0** · [Releases](https://github.com/ohkaja/hive-network-manager/releases) · [Änderungsverlauf](hive/CHANGELOG.md) · [Technische Anleitung](hive/DOCS.md)

Die App ist auf FRITZ!OS 8.55 mit V2-Anmeldung ausgelegt. Sie nutzt TR-064 sowie interne, versionsabhängige Schnittstellen von FRITZ!OS (`query.lua` und REST).

## Geräte und lokale Repeaterprofile

Die Netzwerkliste bevorzugt den Namen des Mesh-Masters und die IP des DHCP-Servers. Fehlt die IP in den maßgeblichen Profilen, zeigt sie eine eindeutige Mesh-IP. Eine verbundene WLAN-Strecke, ein verbundener Link laut Master oder ein aktives Hauptprofil zählen als Aktivität. Ein lokaler LAN-Eintrag auf einem Repeater reicht allein nicht aus.

Reduzierte Profile und lokale Profile von Mesh-Mitgliedern im IP-Client- oder Bridge-Betrieb ohne bestätigten DHCP-Server dienen der Diagnose. VPN-Profile und Reservierungen bleiben berücksichtigt. Die Diagnoseprofile liefern keine Bearbeitungsziele für Namen und lösen keine Namens-, IP- oder MAC-Konflikte aus. **Prüfen** zeigt die lokalen Daten samt Mesh-IP und erkannten Verbindungen. **Nur Repeater** findet Geräte ohne Hauptprofil, auch wenn keine Verbindung bestätigt ist. Eine fehlende IP ist kein Löschgrund.

Die Löschvorschau berücksichtigt weiterhin die Originalprofile aller verwalteten Boxen. Der automatische Namensabgleich folgt weiter der in Home Assistant konfigurierten Richtung.

## DHCP-Erkennung

Die App berücksichtigt den Betriebsmodus zusätzlich zur DHCP-Einstellung aus TR-064. Auch ein Mesh-Mitglied kann als Router DHCP bereitstellen. IP-Clients und Bridges stehen für Reservierungen nicht zur Auswahl. Bei aktivierter DHCP-Einstellung und unbekannter Betriebsart bleibt die Rolle unklar und die App sperrt DHCP-Änderungen. Die Boxdetails zeigen die erkannte Betriebsart.

## Inaktive Profile im Mesh bereinigen

Unter **Boxen → + Box / Repeater** jeden Repeater einzeln hinzufügen. Wenn eine IP-Freigabeliste eingerichtet ist, zuerst die Adressen ergänzen. Für ältere Geräte unterstützt die App auch die ältere Anmeldeabfrage. Bei reiner Kennwortanmeldung bleibt der Benutzername leer. Der Funktionsumfang hängt von den Schnittstellen der Firmware ab.

Unter **Netzwerk → Inaktiv → Gerät → Mesh bereinigen** die Vorschau pro MAC prüfen. Alle eingerichteten Boxen müssen erreichbar und genau ein Mesh-Master erkennbar sein. Nur eingebundene Geräte werden abgefragt. Die App bearbeitet WLAN-Profile zuerst und den Master zuletzt. Sie entfernt ausschließlich freigegebene Geräteprofile. Bei reduzierten Repeaterdaten verlangt sie eine eindeutige WLAN-Zuordnung. Ausgelassene Profile bleiben bestehen und können wieder gemeldet werden.

Die App prüft die Zuordnung vor jedem Löschen erneut. Bei einem Abbruch bleiben bereits ausgeführte Löschungen bestehen. Diese Funktion ersetzt keine Sicherung.

## Löschkontrolle

Der Papierkorb und **Löschen** im Gerätedialog prüfen alle eingebundenen Boxen. Reduzierte Repeaterprofile bleiben bei dieser Aktion erhalten und werden in der Vorschau als ausgelassen gekennzeichnet. Bei ausschließlich reduzierten Profilen führt der Papierkorb für geeignete inaktive Geräte zur Mesh-Bereinigung.

Nach jedem Löschen prüft die App auf der jeweiligen Box, ob die bisherige Profil-ID verschwunden ist. Bei unveränderter ID oder fehlender Bestätigung stoppt sie weitere Löschungen. Bleibt die Ansicht offen, folgen nach etwa 15 und 60 Sekunden weitere Leseabfragen. Ein erneuter Fund löst keine weitere Löschung aus.

Die App merkt sich bestätigte Löschungen bis zu 24 Stunden im Arbeitsspeicher (höchstens 256 Einträge, bis zum Neustart). Bei jeder Live-Aktualisierung prüft sie pro Box die Haupt-MAC und MAC-Listen. **Wieder erkannt** kennzeichnet aktuelle Treffer. **Prüfen** zeigt alte und aktuelle Profil-ID sowie WLAN- und Mesh-Verweise. Ein WLAN-Verweis allein belegt weder eine aktive Verbindung noch die Ursache einer erneuten Erkennung. Die App löscht keine separaten WLAN-Profile.

## Oberfläche

Die feste Leiste am unteren Rand führt zu **Boxen → Netzwerk → Sicherungen → Mesh**. Außerhalb von Home Assistant entfällt der Bereich Sicherungen.

Unter **Boxen** öffnet **Probleme gefunden** die alphabetische Netzwerkliste mit allen betroffenen Geräten. **Alle** hebt den Filter auf. Die Zeile **Namensabgleich** öffnet das Protokoll. Im Netzwerk öffnen sich per Klick auf eine Zeile die Gerätedetails. Das orange DHCP-Symbol führt direkt zur Reservierung. Bei FRITZ!-Geräten steht das gemeldete Modell in Klammern hinter dem Namen. Die Suche findet auch Modellnummern. Bei fehlenden oder widersprüchlichen Modellangaben entfällt der Zusatz. Die Symbole neben Geräten orientieren sich am Namen und haben keinen Einfluss auf die Zuordnung.

Die Darstellung folgt automatisch dem Hell- oder Dunkelmodus von Home Assistant, sofern dieser erreichbar ist. Andernfalls gilt der Systemmodus. Am oberen Seitenrand nach unten ziehen und loslassen, um zu aktualisieren. Am Desktop auf den Zeitstempel im Fußbereich klicken. Die Sicherungsseite summiert die Dateigrößen der gelisteten Exporte je Box, je Ziel und insgesamt.

Symbole aus Material Design Icons 7.4.47 von [Pictogrammers](https://pictogrammers.com/) sind lokal eingebunden. [Lizenzhinweise](MDI-LICENSE.txt)

## Installation unter Home Assistant OS

[![Repository in Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fohkaja%2Fhive-network-manager)

1. Über den Button das Repository hinzufügen. Alternativ unter **Einstellungen → Apps → App installieren → ⋮ → Repositories** die URL `https://github.com/ohkaja/hive-network-manager` eintragen.
2. **HIF!E Manager** suchen, installieren und starten. Der erste Build benötigt Internetzugriff. Unterstützt werden amd64 und aarch64.
3. **Weboberfläche öffnen** und die Boxen einzeln hinzufügen. Für die manuelle Verwaltung können die Automationszugänge leer bleiben.
4. Vor dem ersten Schreibzugriff die betroffene Box sichern und die Vorschau prüfen.

Siehe [Anleitung](hive/DOCS.md) und [lokale Installation oder Windows-Demo](hive/README.md). Bei Installation über das Repository in Automationen die tatsächlich installierte App auswählen. Die Beispiel-ID `local_hive_network` gilt nur für die lokale Installation.

## Bedienung

Nach dem Start öffnet **HIF!E** in der Home-Assistant-Seitenleiste die App. Beim ersten Anzeigen können zwischengespeicherte Daten erscheinen. Vor Änderungen die Ansicht aktualisieren und die Vorschau prüfen.

| Bereich | Funktionen |
| --- | --- |
| FRITZ!Box-Verwaltung | Boxen hinzufügen, Zugänge bearbeiten oder sperren. Der Punkt zeigt die Erreichbarkeit an. Die Boxkarte nennt Mesh-Rolle, DHCP (orange), DNS (lila), IP, MAC, Modell und Firmware. |
| Netzwerkverwaltung | Geräte suchen und nach Aktivität, Namensabweichungen, IP- oder MAC-Konflikten und DHCP-Reservierungen filtern. Eine Zeile öffnet **Benamung** und **DHCP**. |
| Sicherungen (HA) | Pro Box automatische oder manuelle Konfigurationsexporte erstellen, herunterladen und löschen. |
| Netzwerkübersicht | Die von der FRITZ!Box gemeldete Mesh-Topologie und die Verbindungen der Geräte ansehen. |

Die App ermittelt die Mesh-Rolle anhand der eigenen MAC in der TR-064-Mesh-Liste. DHCP-Status und Adressbereich stammen aus `LANHostConfigManagement/GetInfo`. Eine A-Antwort für `fritz.box` auf UDP-Port 53 zeigt, dass die Box auf die DNS-Anfrage antwortet. Welchen DNS-Server ein Endgerät verwendet, lässt sich daraus nicht ableiten.

### Namen und Geräteprofile prüfen

Unter **Benamung** einen Namen auswählen oder eingeben und die Zielboxen festlegen. **Prüfen** zeigt je Box die Profil-ID, bekannte IP- und MAC-Adressen sowie, falls verfügbar, die DNS-Auflösung in beide Richtungen (A und PTR).

- Die Haupt-MAC dient dem Vergleich. Bei Repeatern können die Boxen unterschiedliche Funkschnittstellen desselben Geräts melden. Die App fasst eindeutige Zuordnungen in der Ansicht zusammen. Dabei bleiben die Profile auf den Boxen erhalten.
- Die türkise Markierung **VPN** kennzeichnet von FRITZ!OS gemeldete VPN-Profile. Über die Suche nach `VPN` lassen sie sich prüfen. Bearbeitung und Löschung erfolgen in FRITZ!OS.

### DHCP und Löschen

Die orange **DHCP**-Markierung öffnet die Reservierung direkt. **+ Reservierung** bietet die Geräteauswahl und die manuelle MAC-Eingabe. Im Reiter **DHCP** lässt sich die Adresse ändern oder die Reservierung aufheben. Das Geräteprofil bleibt dabei erhalten. Die angezeigte aktuelle IP kann von der reservierten Adresse abweichen. Nach dem nächsten DHCP-Bezug die Adresse am Gerät kontrollieren.

**Offline-Geräte ab 0.13.0.** Unter **Netzwerk → Gerät → DHCP → Reservierung erstellen** übernimmt die App die MAC auch aus einem anderen Boxprofil. Alternativ unter **+ Reservierung** die MAC und die gewünschte IPv4 eingeben. Bei mehreren DHCP-Servern zuerst das Ziel wählen. Ein vorhandenes eindeutiges Profil ohne IP kann aktualisiert werden. Fehlt es auf der DHCP-Box ganz, zeigt die Vorschau eine **experimentelle Neuanlage** über die interne FRITZ!OS-Schnittstelle. Dabei werden nur MAC, IPv4 und Reservierungsflag gesendet. Der Name wird nicht mitkopiert.

Die App prüft die Hauptadressen, bekannte MAC-Zuordnungen, gemeldete Reservierungen und Rückwärts-DNS. Bei fehlender IP berücksichtigt sie auch weitere entsperrte, freigegebene Boxen. Statisch konfigurierte Offline-Geräte können unsichtbar bleiben. Vor dem Bestätigen den Adressplan prüfen. Bei unbestätigter Neuanlage erst aktualisieren und die Zuordnung kontrollieren. Die App wiederholt den Schreibversuch nicht. Falls FRITZ!OS die Neuanlage ablehnt, das Gerät einmal per DHCP verbinden und den vorhandenen Eintrag verwenden. Eine Reservierung ändert die Netzwerkkonfiguration am Endgerät nicht.

> **Löschen wirkt auf alle verwalteten Boxen**, auch bei aktivem Listenfilter. Alle Boxen müssen entsperrt sein. Die gemeinsame Vorschau umfasst auch vorhandene DHCP-Reservierungen. Vorher jede betroffene Box sichern.

Die App prüft die Zuordnung erneut und verarbeitet die Boxen nacheinander. Bei einem Fehler stoppt sie und versucht, eine aufgehobene Reservierung am noch eindeutig erkennbaren ursprünglichen Profil wiederherzustellen. Bereits gelöschte Profile bleiben gelöscht. HTTP 200 bestätigt die Annahme der Löschung. Aktive Geräte können erneut erscheinen und Repeater ihre Mesh-Kopplung verlieren.

## Sicherungen unter Home Assistant

Unter **Backupeinstellungen** ein separates Kennwort mit mindestens acht Zeichen setzen, die App neu starten und je Box über **… → Sicherung aktivieren** das Zertifikat prüfen. Standardmäßig bleiben zehn Exporte pro Box im privaten Speicher. Der Zeitplan benötigt keinen Blueprint. Die interaktive Vorschau zeigt je Box, ob eine aktuelle Sicherung vorliegt.

Für eine **zusätzliche SMB-Kopie** unter Einstellungen → System → Speicher einen CIFS-Netzwerkspeicher als Share einbinden. Erstes Ziel auf `private` lassen und in den Backupeinstellungen unter „Zusätzliche SMB-Freigabe“ nur den HA-Namen des Speichers eintragen. Das Feld ist standardmäßig leer. [Anleitung mit Beispiel](hive/DOCS.md#smb-als-zweites-ziel)

Für den optionalen Speicherort `/share/HIFE/Backups` erhält die App Schreibzugriff auf den HA-Freigabeordner. Die allgemeine Geräteabfrage nutzt weiterhin HTTP, der Export HTTPS. [Einrichtung, Aufbewahrung und Grenzen](hive/DOCS.md)

## Automatischer Namensabgleich

[Blueprint direkt in Home Assistant importieren](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fohkaja%2Fhive-network-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhive%2Fhive_namen.yaml)

1. Für beide Boxen **Auch für Automationen freigeben** aktivieren oder separate Zugänge unter `accounts` eintragen. Die Quelle benötigt Leserechte, das Ziel für Änderungen zusätzlich Schreibrechte.
2. Aus dem Blueprint eine Automation erstellen. Quelle und Ziel jeweils als HA-Gerät oder per IPv4-Adresse wählen. Die Geräteauswahl erwartet genau eine MAC, die zur Haupt-MAC der Box passt. Bei abweichender Schnittstelle das Gerätefeld leeren und die IPv4-Adresse eintragen.
3. Die Automation aktivieren und zuerst im Modus **Vorschau** ausführen. Die App startet von sich aus keinen regelmäßigen Abgleich.
4. Das Ergebnis über **Boxen → Namensabgleich** prüfen. Erst danach in der App **Automatische Änderungen erlauben** aktivieren und die Automation auf Übernahme umstellen.

### Status und Protokoll

Der Punkt zeigt den Zustand der ausgewählten HA-Automation, soweit Home Assistant ihn bereitstellt. **Grün** bedeutet aktiv, **Rot** deaktiviert und **Grau** unbekannt. **Orange** weist bei aktiver Automation auf einen Fehler im letzten zugeordneten Auftrag hin. Die Auswahl im Dialog steuert die Anzeige. Quelle und Ziel werden in der Automation festgelegt.

Das Protokoll zeigt den letzten Auftrag mit Richtung, Zeit und Ergebnis. Seit 0.8.5 enthalten neue Protokolle bei übersprungenen Profilen den Grund und, soweit vorhanden, Quellname, IP und MAC. Ein fehlendes Zielprofil wird von mehreren möglichen Treffern unterschieden.

- Standardmäßig werden nur manuell vergebene Quellnamen berücksichtigt (`manual_only`). VPN-Profile, geschützte und ausgeschlossene Geräte bleiben außen vor.
- Eindeutig zusammengehörige Repeater-Schnittstellen mit gleichem Namen zählen als identisch. Der automatische Abgleich benennt Repeater nicht um.
- Nach einem Update den Blueprint für neue Felder erneut importieren und einmal ausführen. Bei älteren Blueprints die Automation im Statusdialog manuell auswählen.

### App-Konfiguration

Die folgenden Optionen stehen unter **FRITZ!Box-Konfiguration**. Vor dem Update von 0.9.0 die bisherigen Optionen sichern und nach dem Update beide Abschnitte prüfen. [Hinweise zur Umstellung](hive/DOCS.md)

- `allowed_boxes` enthält die erlaubten Box-Adressen, beispielsweise `192.168.10.1,192.168.10.2`. Leer erlaubt alle von der App unterstützten privaten Box-Adressen. Die Liste begrenzt die Ziele der App. Home Assistant regelt den Zugang zur Oberfläche über Ingress.
- `allowed_directions` begrenzt Automationsaufträge, auch Vorschauen. Beispiel für eine Richtung ist `192.168.10.2>192.168.10.1`. Mehrere Paare durch Komma trennen. Leer erlaubt beide Richtungen, soweit `fixed_source` dies zulässt.
- `fixed_source` legt für Automationen eine feste Quell-IP fest. `max_changes` begrenzt die Änderungen pro Lauf (Standard 10).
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
