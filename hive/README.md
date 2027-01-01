# HIF!E Manager 0.5.0 · Beta

Lokale Weboberfläche für eine oder mehrere FRITZ!Boxen im gleichen Heimnetz. Die App startet ohne vorkonfigurierte Zugangsdaten. Der automatische Namensabgleich erfordert eine separat eingerichtete HA-Automation.

## Windows

1. ZIP lokal entpacken. Python 3.12 mit dem Windows-Launcher py installieren.
2. Demo.cmd startet zwei simulierte Boxen. Änderungen gelten bis zum Beenden. Beim ersten Start werden Python-Pakete aus dem Internet geladen.
3. Das Fenster mit Strg+C beenden. Start.cmd startet die echte Verwaltung auf http://127.0.0.1:8099/ im Browser. Nur eine Instanz gleichzeitig betreiben.
4. Über „Box hinzufügen“ jede Box mit ihrer lokalen IPv4 und einem eigenen FRITZ!Box-Benutzer anmelden. Auf jeder Box unter Heimnetz → Netzwerk → Netzwerkeinstellungen den Zugriff für Anwendungen über TR-064 erlauben. Die Schreibfunktionen benötigen das Recht zur Änderung der FRITZ!Box-Einstellungen.

Alternativ im Ordner hive eine virtuelle Python-Umgebung anlegen, requirements.txt mit pip installieren und python main.py ausführen. Für die Simulation vorher die Umgebungsvariable DEMO auf 1 setzen.

## Home Assistant OS

1. Den frisch entpackten Ordner hive einschließlich Dockerfile und config.yaml in die Samba-Freigabe local_apps kopieren. Bei älteren Installationen kann diese Freigabe addons heißen. Keine Windows-Laufzeitdaten oder .venv mitkopieren.
2. Einstellungen → Apps → App installieren → Menü → Nach Updates suchen. Unter „Lokale Apps“ HIF!E Manager installieren. Der Build benötigt Internetzugriff. Unterstützte Architekturen sind amd64 und aarch64.
3. App starten und Weboberfläche öffnen. Optional in der Seitenleiste anzeigen. Die App akzeptiert im Container nur den Supervisor als Ingress-Quelle. Keine Portweiterleitung einrichten. Die Demo läuft separat auf dem PC.
4. Über die Oberfläche anmelden. Die App benötigt keinen Home-Assistant-Token und liest keine HA-Geräteregistrierung.

## Bedienung

- FRITZ!Box-Verwaltung zeigt die erkannte Rolle pro Box. Die Mesh-Rolle stammt aus der Mesh-Liste per TR-064, zugeordnet über die eigene MAC. DHCP und Bereich stammen aus LANHostConfigManagement/GetInfo. Eine A-Antwort für fritz.box auf UDP 53 aktiviert die DNS-Prüfung. Das belegt keine DNS-Autorität und sagt nichts über den tatsächlich vom Client genutzten Resolver aus.
- Netzwerkverwaltung gruppiert nach Haupt-MAC. Bearbeiten öffnet den Vergleich. Quellnamen übernehmen, Zielboxen markieren und Vorschau prüfen. Der Auswahlkreis bestimmt die Namensquelle. Die Häkchen bestimmen die Zielboxen. Eine Texteingabe aktiviert den eigenen Namen. „Prüfen“ zeigt die IPv4-Liste und fragt bei geeigneten Namen A und PTR direkt bei den antwortenden Boxen ab.
- DHCP-Verwaltung listet static_dhcp=1 und die aktuell gemeldete Geräte-IP. Dieser Wert kann von der gespeicherten Reservierungsadresse abweichen. „+ Reservierung“ funktioniert für bekannte Geräte mit eindeutiger IPv4. Fremde Haupt-IP, gemeldete reservierte Zieladressen und PTR-Treffer sperren einen IP-Wechsel. Offline-Geräte oder statische IPs ohne DNS-Eintrag können unerkannt bleiben. Adressplan prüfen. Bei DHCP-Änderungen den nächsten Bezug am Gerät kontrollieren.
- Informationen zeigt Hinweise aus den Hauptlisten. Mehrfach-IP innerhalb eines einzelnen Profils ist in „Prüfen“ sichtbar. Ein inaktives Profil kann etwa ein ausgeschalteter Drucker sein. Nur bewusst stillgelegte Geräte löschen. Bei normalen Geräten mit Freigaben, Mesh-Zuordnungen, Reservierungen, manuell vergebenen Namen und unbekannten Schutzfeldern wird eine Löschung blockiert.

## Betrieb und Grenzen

Nur auf einem vertrauenswürdigen PC bzw. unter administrativ kontrolliertem HA im vertrauenswürdigen LAN betreiben. HTTP zur Box ist unverschlüsselt, Sitzung und Nutzdaten sind im Netz nicht gegen Mitlesen geschützt. Wer Zugriff auf die laufende App hat, kann freigeschaltete Boxen bedienen. Nach der Arbeit jede Box sperren oder Anwendung stoppen. Das Schließen des Browserfensters beendet den Server nicht.

Unter .hive bzw. /data liegen boxes.json mit Benutzername, MAC, IP und Boxnamen und journal.jsonl mit geplanten Schreibversuchen und alten Profilfeldern. Interaktiv eingegebene Kennwörter hält die App nur im Prozessspeicher. Die optionalen HA-Automationszugänge stehen dauerhaft in der App-Konfiguration. „Entfernen“ löscht die Box aus der Verwaltung, frühere Protokollzeilen bleiben erhalten. Die Dateien vertraulich behandeln.

Vor Änderungen eine vollständige FRITZ!Box-Sicherung erstellen. Das Journal ist kein Backup. Interne REST-Aufrufe und query.lua können sich je nach FRITZ!OS ändern. Ziel der Beta ist FRITZ!OS 8.55 mit V2-Anmeldung. Änderungen mehrerer Boxen laufen nacheinander. Teiländerungen sind möglich. Eine Vorschau gilt 90 Sekunden und nur einmal. PUT wird zurückgelesen, DELETE nach HTTP 200 als angenommen gemeldet. Die anschließende Listenaktualisierung ist eine Momentaufnahme. Bei unklarem Status erst neu prüfen. Kein automatischer zweiter Versuch, kein Rollback. Die App löscht keine einzelnen Leases und ändert keine Box-Rollen. Das Entfernen eines Repeaterprofils kann seine Mesh-Kopplung lösen.

## Tests und Dokumentation

Im Ordner hive führt python -m unittest -v die Offline-Tests aus. Browserfunktionen wurden mit simulierten Boxen geprüft. Installation unter HA OS und reale Schreibzugriffe müssen auf der Zielhardware geprüft werden.

- https://contributors.home-assistant.io/apps/first-app/
- https://contributors.home-assistant.io/apps/reference/configuration/
- https://fritz.support/resources/TR-064_LAN_Host_Config_Management.pdf
- https://fritz.support/resources/TR-064_First_Steps.pdf

## Update auf 0.5.0

Bei Einrichtung über GitHub in Home Assistant das angebotene Update installieren. Nach einem Neustart die Boxen erneut entsperren.

Vor dem Update die App beenden. Unter Windows die neuen Dateien in den vorhandenen Ordner hive kopieren. Das Verzeichnis .hive mit den Boxdaten bleibt erhalten. Bei Home Assistant die Dateien der lokalen App ersetzen, nach Updates suchen, aktualisieren und neu starten. Anschließend den Browser neu laden und die Boxen erneut entsperren.

- Ein Ladefenster zeigt den aktuellen Arbeitsschritt. Bis zu vier Boxen laden parallel.
- Die Mesh-Erkennung prüft Haupt-MAC, Aliasse und Schnittstellen. Die Verwaltungs-IP dient der Gegenprüfung. Wenn eine andere verbundene Box den Teilnehmer erkennt, kann sie die fehlende Rolle liefern. Die Quelle steht auf der Boxkarte. Widersprüche lassen die Rolle offen. Die DHCP-Freigabe bleibt von der Mesh-Rolle unabhängig.
- Die vier Kacheln filtern alle Geräte, aktive, inaktive oder abweichend benannte Geräte. Die Box-Auswahl beschränkt die Liste auf Geräte der ausgewählten Box. Die Vergleichsspalten bleiben sichtbar.
- Das Zahnrad schaltet die Sicherungsabfrage für diesen Browser und diese Webadresse um. Nach dem Abschalten erscheint in jeder Vorschau ein Warnhinweis. Die letzte Schaltfläche zum Ausführen und die technischen Prüfungen bleiben erhalten.
- Informationen bündelt Hinweise pro Haupt-MAC. „Prüfen“ öffnet die Details aller beteiligten Boxen und bietet für geeignete inaktive Profile die Löschvorschau an. Für inaktive Repeater gibt es eine eigene Löschvorschau.


## Inaktiven Repeater entfernen

Informationen → Gerät → Prüfen → Repeater entfernen. Alternativ über Netzwerkverwaltung → Prüfen. Kontrolliere Box, MAC-Liste und UID. Die Bestätigung entfernt nur das ausgewählte Geräteprofil einer Box. Dabei können Kopplung, manueller Name und WLAN-Zuordnungen verloren gehen. Eine spätere Wiederverwendung kann erneutes Koppeln erfordern. Aktive Profile, verwaltete Boxen, Reservierungen, Freigaben und MAC-Überschneidungen auf derselben Box bleiben geschützt. Einzelne dynamische Leases auf anderen Boxen bleiben unverändert.


## Neu in 0.4.2

- Beim Verbinden zeigen bis zu acht Schritte den Fortschritt der Abfrage. Die Oberfläche fragt den aktuellen Stand alle 180 ms ab. Kurze Schritte können übersprungen werden.
- Unter Netzwerkübersicht startet die gemeinsame Ansicht am erkannten Mesh-Master. Eine einzelne Box bildet in ihrer Ansicht die Wurzel. Die Links stammen aus den jeweiligen Mesh-Listen. HIF!E Manager fasst eindeutige MAC-Adressen und bekannte Aliasse zusammen und wählt für die Baumdarstellung einen Pfad je Gerät. Dabei bevorzugt HIF!E Manager direkte WLAN-Verbindungen und LAN-Verbindungen mit LLDP vor Sammelmeldungen an LAN-Ports. Bei gleichartigen Angaben hat die Master-Sicht Vorrang. Der Baum zeigt eine mögliche Topologie. Physische Verkabelung und tatsächliche Weiterleitung können abweichen.
- Knoten anklicken, um Quellen, zusätzliche Pfade und Geräteprofile zu sehen. Bei eindeutiger Haupt-MAC ist der Namensdialog erreichbar. Eine eigene IP oder eine ähnliche Bezeichnung reicht nicht als Identitätsnachweis. Die Namensauswahl kann in der Einzelansicht ebenfalls alle verbundenen Boxen mit gleicher Haupt-MAC anbieten.
- RX/TX sind gemeldete Verbindungsraten in Mbit/s aus Sicht der jeweiligen Linkmeldung. Sie messen keinen Nutzdatendurchsatz. Band und Empfangswert erscheinen nur bei geeigneten Angaben. Ein DNS-Badge zeigt eine erfolgreiche Testantwort. Geräte ohne gemeldeten Link stehen separat. Gestrichelte Abschnitte markieren unsichere LAN-Pfade.
- Suche und Filter zeigen passende Äste mit übergeordneten Geräten. Ohne Filter lassen sich einzelne Äste einklappen. Das Vollbild nutzt den gesamten verfügbaren Bereich der App. Escape beendet die vergrößerte Ansicht.

## Home-Assistant-Automationen ab 0.4.2

Für Einrichtung, Vorschau, Ausschlüsse und die dauerhaften Automationszugänge siehe DOCS.md. Die Automationsvorlage liegt unter blueprints/automation/hive.
