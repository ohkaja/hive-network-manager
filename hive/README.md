# HIF!E Manager 0.15.0 · Beta

Lokale Weboberfläche für eine oder mehrere FRITZ!Boxen im gleichen Heimnetz. Die App startet ohne vorkonfigurierte Zugangsdaten. Der automatische Namensabgleich erfordert eine separat eingerichtete HA-Automation.

Für FRITZ!Box-Sicherungen unter Home Assistant siehe [Einrichtung und Aufbewahrung](DOCS.md).

## Inaktive Profile im Mesh bereinigen

Unter **Boxen → + Box / Repeater** jeden Repeater einzeln hinzufügen. Wenn eine IP-Freigabeliste eingerichtet ist, zuerst die Adressen ergänzen. Für ältere Geräte unterstützt die App auch die ältere Anmeldeabfrage. Bei reiner Kennwortanmeldung bleibt der Benutzername leer. Der Funktionsumfang hängt von den Schnittstellen der Firmware ab.

Unter **Netzwerk → Inaktiv → Gerät → Mesh bereinigen** die Vorschau pro MAC prüfen. Alle eingerichteten Boxen müssen erreichbar und genau ein Mesh-Master erkennbar sein. Nur eingebundene Geräte werden abgefragt. Die App bearbeitet WLAN-Profile zuerst und den Master zuletzt. Sie entfernt ausschließlich freigegebene Geräteprofile. Bei reduzierten Repeaterdaten verlangt sie eine eindeutige WLAN-Zuordnung. Ausgelassene Profile bleiben bestehen und können wieder gemeldet werden.

Die App prüft die Zuordnung vor jedem Löschen erneut. Bei einem Abbruch bleiben bereits ausgeführte Löschungen bestehen. Diese Funktion ersetzt keine Sicherung.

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
- Die Netzwerkverwaltung gruppiert nach Haupt-MAC. Bei Repeatern mit identischen MAC-Listen, gegenseitig enthaltenen Haupt-MACs, gleichem Namen und gleicher IP kann ein Eintrag mehrere Haupt-MACs vertreten, falls keine weiteren Profile konkurrieren. Die ursprünglichen Profile bleiben getrennt gespeichert. Ein Zeilenklick öffnet den Vergleich. Quellnamen übernehmen, Zielboxen markieren und Vorschau prüfen. Der Auswahlkreis bestimmt die Namensquelle. Die Häkchen bestimmen die Zielboxen. Eine Texteingabe aktiviert den eigenen Namen. „Prüfen“ zeigt die IPv4-Liste und fragt bei geeigneten Namen A und PTR direkt bei den antwortenden Boxen ab.
- Der Filter „DHCP-Reservierungen“ zeigt static_dhcp=1 und die aktuell gemeldete Geräte-IP. Dieser Wert kann von der gespeicherten Reservierungsadresse abweichen. „+ Reservierung“ akzeptiert auch eine manuelle MAC-Adresse. Fremde Haupt-IP, gemeldete reservierte Zieladressen und PTR-Treffer sperren einen IP-Wechsel. Offline-Geräte oder statische IPs ohne DNS-Eintrag können unerkannt bleiben. Adressplan prüfen. Bei DHCP-Änderungen den nächsten Bezug am Gerät kontrollieren.
- Die sieben Filter zählen logische Geräte im aktuellen Such- und Boxfilter. IP-Konflikte umfassen verschiedene gemeldete IPs derselben MAC und dieselbe IP bei verschiedenen Haupt-MACs. MAC-Konflikte zeigen widersprüchliche Zuordnungen zu mehreren Profilen. Reihenfolge und doppelte Adressen bleiben beim Vergleich unberücksichtigt. Unterschiedliche MAC-Listen sind Hinweise. Bei abweichenden Haupt-MACs auf verschiedenen Boxen berücksichtigt die App explizite Schnittstellen desselben Mesh-Knotens mit gleicher IP. „Prüfen“ zeigt die Befunde und Empfehlungen. Historische Nebenadressen sind erst in der Detailprüfung verfügbar.

## Betrieb und Grenzen

Nur auf einem vertrauenswürdigen PC bzw. unter administrativ kontrolliertem HA im vertrauenswürdigen LAN betreiben. HTTP zur Box ist unverschlüsselt, Sitzung und Nutzdaten sind im Netz nicht gegen Mitlesen geschützt. Wer Zugriff auf die laufende App hat, kann freigeschaltete Boxen bedienen. Nach der Arbeit jede Box sperren oder Anwendung stoppen. Das Schließen des Browserfensters beendet den Server nicht.

Boxdaten und Journal liegen unter .hive bzw. /data. Standardmäßig bleiben interaktive Kennwörter im Arbeitsspeicher. Unter „Zugang ändern“ oder bei der Anmeldung lässt sich die Speicherung aktivieren. Dann liegen die Kennwörter verschlüsselt in boxes.json. Der Schlüssel hife.key liegt im selben Datenordner. Der Schutz greift bei Weitergabe der JSON-Datei allein. Ein vollständiges Backup oder Zugriff auf beide Dateien erlaubt die Entschlüsselung.

„Sperren“ pausiert die automatische Anmeldung auch über Neustarts hinweg. „Zugang löschen“ entfernt die gespeicherte Anmeldung und sperrt die Box. Eine separate Freigabe erlaubt die Nutzung durch HA-Automationen. Separat konfigurierte HA-Zugänge haben Vorrang und bleiben von der Sperre und Löschung unberührt. Frühere Backups und Journalzeilen bleiben erhalten.

Vor Änderungen eine vollständige FRITZ!Box-Sicherung erstellen. Das Journal ist kein Backup. Interne REST-Aufrufe und query.lua können sich je nach FRITZ!OS ändern. Ziel der Beta ist FRITZ!OS 8.55 mit V2-Anmeldung. Änderungen mehrerer Boxen laufen nacheinander. Teiländerungen sind möglich. Eine Vorschau gilt 90 Sekunden und nur einmal. PUT wird zurückgelesen, DELETE nach HTTP 200 als angenommen gemeldet. Die anschließende Listenaktualisierung ist eine Momentaufnahme. Bei unklarem Status erst neu prüfen. Kein automatischer zweiter Versuch, kein Rollback. Die App löscht keine einzelnen Leases und ändert keine Box-Rollen. Das Entfernen eines Repeaterprofils kann seine Mesh-Kopplung lösen.

## Tests und Dokumentation

Im Ordner hive führt python -m unittest -v die Offline-Tests aus. Browserfunktionen wurden mit simulierten Boxen geprüft. Installation unter HA OS und reale Schreibzugriffe müssen auf der Zielhardware geprüft werden.

- https://contributors.home-assistant.io/apps/first-app/
- https://contributors.home-assistant.io/apps/reference/configuration/
- https://fritz.support/resources/TR-064_LAN_Host_Config_Management.pdf
- https://fritz.support/resources/TR-064_First_Steps.pdf

## 0.7.0

- Auf schmalen Bildschirmen zeigt die Netzwerkverwaltung Gerätekarten mit direkt erreichbarem Papierkorb.
- Bestätigte Mesh-Schnittstellen erhalten eine Erklärung zu 2,4 und 5 GHz. Widersprüchliche Zuordnungen bleiben sichtbar.
- Die Statuszeile unter Boxen öffnet den letzten Abgleich sowie die Einrichtung mit Direktimport.
- Die Blaupause unterstützt die HA-Geräteauswahl, alternative IPv4-Eingabe und ein eigenes Änderungslimit. Für neue Eingabefelder die Blaupause erneut importieren.
- Neu sind IP-Freigabeliste für Boxen, erlaubte Abgleichrichtungen und Nur-Lese-Modus.
- **Beim Update beachten** – Automatische Änderungen erfordern jetzt auch bei bestehenden Automationen die Freigabe „Automatische Änderungen erlauben“ in der App. Ohne Freigabe werden Schreibaufträge abgelehnt. Vorschauen bleiben möglich.

## Update auf 0.6.2

Bei Einrichtung über GitHub in Home Assistant das angebotene Update installieren. Nach einem Neustart die Boxen erneut entsperren.

Vor dem Update die App beenden. Unter Windows die neuen Dateien in den vorhandenen Ordner hive kopieren. Das Verzeichnis .hive mit den Boxdaten bleibt erhalten. Bei Home Assistant die Dateien der lokalen App ersetzen, nach Updates suchen, aktualisieren und neu starten. Anschließend den Browser neu laden und die Boxen ohne gespeicherten Zugang erneut entsperren.

- Ein Ladefenster zeigt den aktuellen Arbeitsschritt. Bis zu vier Boxen laden parallel.
- Die Mesh-Erkennung prüft Haupt-MAC, Aliasse und Schnittstellen. Die Verwaltungs-IP dient der Gegenprüfung. Wenn eine andere verbundene Box den Teilnehmer erkennt, kann sie die fehlende Rolle liefern. Die Quelle steht auf der Boxkarte. Widersprüche lassen die Rolle offen. Die DHCP-Freigabe bleibt von der Mesh-Rolle unabhängig.
- Die Filter Alle, Aktiv, Inaktiv, Namensabweichungen, IP-Konflikte, MAC-Konflikte und DHCP-Reservierungen lassen sich mit der Box-Auswahl und der Suche kombinieren.
- Im lokalen Windows-Betrieb schaltet das Zahnrad die Sicherungsabfrage für diesen Browser und diese Webadresse um. Nach dem Abschalten erscheint in jeder Vorschau ein Warnhinweis. Die letzte Schaltfläche zum Ausführen und die technischen Prüfungen bleiben erhalten.
- Im Reiter DHCP die Reservierung auf der angezeigten Box aufheben. Das Geräteprofil bleibt erhalten.


## Geräteprofile auf allen Boxen löschen

Netzwerkverwaltung → Papierkorb oder Geräteprüfung → Löschen. Vor dem Löschen eine Sicherung jeder betroffenen Box anlegen. Alle verwalteten Boxen müssen entsperrt sein. Die App prüft die Haupt-MAC auf allen Boxen unabhängig vom Listenfilter. Nur die in der Vorschau gezeigten Profile werden gelöscht. Verwaltete Boxen, unklare MACs, Freigaben und geschützte Profile blockieren die Aktion. Aktive Geräte können vorübergehend ausfallen und neu erscheinen. Manuelle Namen und Profilzuordnungen gehen verloren. Repeater können ihre Kopplung verlieren. Bei aktiven Repeatern ist die Mesh-Warnung separat zu bestätigen.

Unter „Netzwerkverwaltung“ öffnet eine Zeile die Reiter „Benamung“ und „DHCP“. Das orange DHCP-Symbol öffnet direkt die Reservierung. „+ Reservierung“ bietet die Geräteauswahl und die manuelle MAC-Eingabe. „Reservierung aufheben“ behält das Geräteprofil.

**Offline-Geräte ab 0.13.0.** Unter **Netzwerk → Gerät → DHCP → Reservierung erstellen** übernimmt die App die MAC auch aus einem anderen Boxprofil. Alternativ unter **+ Reservierung** die MAC und die gewünschte IPv4 eingeben. Bei mehreren DHCP-Servern zuerst das Ziel wählen. Ein vorhandenes eindeutiges Profil ohne IP kann aktualisiert werden. Fehlt es auf der DHCP-Box ganz, zeigt die Vorschau eine **experimentelle Neuanlage** über die interne FRITZ!OS-Schnittstelle. Dabei werden nur MAC, IPv4 und Reservierungsflag gesendet. Der Name wird nicht mitkopiert.

Die App prüft die Hauptadressen, bekannte MAC-Zuordnungen, gemeldete Reservierungen und Rückwärts-DNS. Bei fehlender IP berücksichtigt sie auch weitere entsperrte, freigegebene Boxen. Statisch konfigurierte Offline-Geräte können unsichtbar bleiben. Vor dem Bestätigen den Adressplan prüfen. Bei unbestätigter Neuanlage erst aktualisieren und die Zuordnung kontrollieren. Die App wiederholt den Schreibversuch nicht. Falls FRITZ!OS die Neuanlage ablehnt, das Gerät einmal per DHCP verbinden und den vorhandenen Eintrag verwenden. Eine Reservierung ändert die Netzwerkkonfiguration am Endgerät nicht.

„Löschen“ entfernt die Profile auf allen Boxen einschließlich vorhandener DHCP-Reservierungen. Die gemeinsame Vorschau führt die betroffenen Boxen und IPs auf. Bei mehrdeutiger IP oder unbekannter DHCP-Rolle wird die kombinierte Aktion gesperrt. Vor dem ersten Schreibzugriff speichert die App die geprüften Profildaten lokal in delete-*.json. Diese Dateien sind keine vollständigen Sicherungen. Die App prüft die Aufhebung und löscht reservierte Profile zuletzt. Bei einem Fehler versucht sie, die Reservierung nur am weiterhin eindeutig identifizierten ursprünglichen Profil wiederherzustellen. Bereits entfernte Profile bleiben gelöscht. Bei Verbindungsverlust oder Prozessabbruch den Zustand auf den Boxen prüfen.

Die Schreibvorgänge laufen nacheinander. Das erste Problem stoppt den Lauf. Bei Teilfehlern zeigt „Details anzeigen“ den Stand je Box. Erst nach „Verstanden“ schließt sich der Fehlerdialog. Die Löschung eines Profils setzt das physische Gerät nicht zurück.


## Neu in 0.4.2

- Beim Verbinden zeigen bis zu acht Schritte den Fortschritt der Abfrage. Die Oberfläche fragt den aktuellen Stand alle 180 ms ab. Kurze Schritte können übersprungen werden.
- Unter Netzwerkübersicht startet die gemeinsame Ansicht am erkannten Mesh-Master. Eine einzelne Box bildet in ihrer Ansicht die Wurzel. Die Links stammen aus den jeweiligen Mesh-Listen. HIF!E Manager fasst eindeutige MAC-Adressen und bekannte Aliasse zusammen und wählt für die Baumdarstellung einen Pfad je Gerät. Dabei bevorzugt HIF!E Manager direkte WLAN-Verbindungen und LAN-Verbindungen mit LLDP vor Sammelmeldungen an LAN-Ports. Bei gleichartigen Angaben hat die Master-Sicht Vorrang. Der Baum zeigt eine mögliche Topologie. Physische Verkabelung und tatsächliche Weiterleitung können abweichen.
- Knoten anklicken, um Quellen, zusätzliche Pfade und Geräteprofile zu sehen. Bei eindeutiger Haupt-MAC ist der Namensdialog erreichbar. Eine eigene IP oder eine ähnliche Bezeichnung reicht nicht als Identitätsnachweis. Die Namensauswahl kann in der Einzelansicht ebenfalls alle verbundenen Boxen mit gleicher Haupt-MAC anbieten.
- RX/TX sind gemeldete Verbindungsraten in Mbit/s aus Sicht der jeweiligen Linkmeldung. Sie messen keinen Nutzdatendurchsatz. Band und Empfangswert erscheinen nur bei geeigneten Angaben. Ein DNS-Badge zeigt eine erfolgreiche Testantwort. Geräte ohne gemeldeten Link stehen separat. Gestrichelte Abschnitte markieren unsichere LAN-Pfade.
- Suche und Filter zeigen passende Äste mit übergeordneten Geräten. Ohne Filter lassen sich einzelne Äste einklappen. Das Vollbild nutzt den gesamten verfügbaren Bereich der App. Escape beendet die vergrößerte Ansicht.

## Home-Assistant-Automationen ab 0.4.2

Für Einrichtung, Vorschau, Ausschlüsse und die dauerhaften Automationszugänge siehe DOCS.md. Die Automationsvorlage liegt unter blueprints/automation/hive.
