# HIF!E Manager in Home Assistant

Die Seitenleiste öffnet die Verwaltung über Ingress. Für die interaktive Verwaltung die Boxen in HIF!E Manager hinzufügen. Optional „Zugang speichern“ aktivieren. Beim nächsten Start meldet sich die App bei der ersten Abfrage wieder an. „Sperren“ pausiert die automatische Anmeldung. „Zugang löschen“ entfernt sie. Schlüssel und verschlüsselte Zugangsdaten liegen zusammen unter /data. Vollständige Backups vertraulich behandeln.

## App-Konfiguration

Die normale Ansicht enthält zwei Abschnitte. Unter **FRITZ!Box-Konfiguration** stehen IP-Freigaben, Nur-Lese-Modus, Zugänge für den Namensabgleich, Quellbox, Abgleichrichtungen, Schreibfreigabe und Änderungslimit. Unter **Backupeinstellungen** stehen ausschließlich Sicherungskennwort, Speicherziele, Intervall, Anzahl, Aufbewahrung und maximales Alter.

Vor dem Update von 0.9.0 die bisherigen App-Optionen vertraulich sichern. Bei manueller YAML-Konfiguration die bisherigen Felder unter `fritzbox` und alle Felder mit dem Präfix `backup_` unter `backup` einrücken. Nach dem Update insbesondere Freigaben, Zugänge und Sicherungskennwort kontrollieren. Die App kann alte Optionsdateien lesen, sofern der Supervisor die bisherigen Schlüssel übermittelt.

## FRITZ!Box-Sicherungen in Home Assistant

1. Unter **Einstellungen → Apps → HIF!E Manager → Konfiguration → Backupeinstellungen** ein separates Sicherungskennwort mit mindestens 8 Zeichen setzen. Kennwort außerhalb von Home Assistant aufbewahren. Alte Dateien benötigen weiterhin das damalige Kennwort.
2. Speicherort, Intervall, Anzahl und maximales Alter einstellen, speichern und die App neu starten. Die App zeigt diese Werte nur an. Standard sind privater Speicher, 24 Stunden Intervall, zehn Dateien pro Box und 24 Stunden maximales Alter.
3. An der Box den Zugriff für Anwendungen über TR-064 erlauben. Einen Benutzer mit Konfigurationsrechten verwenden. Für die Automatik den Box-Zugang in HIF!E speichern. Die gesonderten Zugänge des Namensabgleichs werden dafür nicht verwendet.
4. Über **… → Sicherung aktivieren** den SHA-256-Fingerabdruck des TR-064-Zertifikats prüfen. Dazu im vertrauenswürdigen Heimnetz beim Aufruf von `https://BOX-IP:49443/tr64desc.xml` das Zertifikat im Browser ansehen und vergleichen. Bei Abweichungen abbrechen. Die erste erfolgreiche Sicherung aktiviert den Zeitplan. Bei einem Zertifikatswechsel unter **Sicherungen → Zertifikat prüfen** erneut vergleichen.
5. Unter **Sicherungen → Sicherungen anzeigen** die Datei am gewünschten Speicherziel herunterladen und unabhängig aufbewahren. Die Wiederherstellung erfolgt in FRITZ!OS über **System → Sicherung**. Ein Konfigurationsexport enthält kein vollständiges Abbild von NAS-Inhalten oder separaten Telefoniedaten.

**Status je Box.** „Aktuell“ setzt eine aktuelle, geprüfte Sicherung an jedem konfigurierten Ziel voraus. „Sicherungen anzeigen“ zeigt den Speicherbedarf je Ziel, je Box und insgesamt. „Zertifikat anzeigen“ liest den aktuellen SHA-256-Fingerabdruck und vergleicht ihn mit dem gespeicherten Wert. Die Anzeige allein startet keine Sicherung.

**Speicher und Aufbewahrung.** `private` verwendet `/data/backups`, `share` verwendet `/share/HIFE/Backups`. Für die zweite Option erhält die App mit diesem Update Schreibzugriff auf den HA-Freigabeordner, auch wenn der private Speicher ausgewählt ist. Den Zugriff auf Freigaben und App-Backups beschränken. Beim Wechsel bleiben Dateien am bisherigen Ort, zum Anzeigen wieder zurückwechseln. Die Aufbewahrung gilt je Box und Speicherort auch für manuelle Exporte. Vor Entfernen einer Box benötigte Dateien herunterladen.

**Automatik.** Grün bedeutet aktiv, Gelb deaktiviert oder pausiert, Rot Fehler. Gesperrte Boxen werden übersprungen. Der interne Zeitplan läuft nur bei gestarteter App. Eine manuelle Sicherung verschiebt den nächsten Lauf. Nach einem Fehler erfolgt frühestens nach einer Stunde ein neuer Versuch. „Alle sichern“ berücksichtigt auch Boxen ohne Automatik, sofern das Zertifikat bereits bestätigt wurde.

**Vor einer Änderung.** Die interaktive Vorschau prüft pro Box Dateialter und SHA-256-Prüfsumme. Gelb bedeutet, dass keine aktuelle geprüfte Datei vorliegt. Jetzt sichern oder das Risiko je Box ausdrücklich bestätigen. Dies gilt für die HA-Oberfläche. Bestehende Namensautomationen laufen unabhängig davon. Die Dateiprüfung ersetzt keinen Wiederherstellungstest.

Der Export nutzt `DeviceConfig:1` mit `X_AVM-DE_GetConfigFile` über HTTPS und Digest-Anmeldung. Die allgemeine Geräteabfrage verwendet weiterhin HTTP. Falls die Box den Export ablehnt, Rechte und zusätzliche Bestätigung prüfen. Sicherheitsfunktionen der Box aktiviert lassen. Die Funktion ist mit einem lokalen HTTPS-Testserver getestet. Die Kompatibilität mit der eigenen FRITZ!OS-Version vor dem produktiven Einsatz prüfen.

## SMB als zweites Ziel

1. Unter **Einstellungen → System → Speicher** einen [Netzwerkspeicher](https://www.home-assistant.io/common-tasks/os/#network-storage) einrichten. Protokoll CIFS, Verwendung Share und z. B. Name `NAS`. Server, Freigabe und Zugangsdaten dort hinterlegen. Ein reines HA-Backupziel ist kein Share. Eine eigene, nur für Sicherungen zugängliche Freigabe verwenden.
2. Unter **Backupeinstellungen** das erste Ziel auf `private` lassen. Bei „Zusätzliche SMB-Freigabe“ den Namen `NAS` eintragen. Kein UNC-Pfad, keine IP, kein Kennwort. Erlaubt sind 1 bis 63 Buchstaben (ASCII), Ziffern, Punkt, Unterstrich und Bindestrich, beginnend mit Buchstabe oder Ziffer. Leer lassen, um die zweite Kopie zu deaktivieren.
3. Speichern und HIF!E neu starten. **Sicherungen → Jetzt sichern** wählen und beide Ziele kontrollieren. Der Export liegt unter `/data/backups/<MAC>` und `/share/NAS/HIFE/Backups/<MAC>`. Das Entfernen einer Kopie in der App betrifft nur das ausgewählte Ziel. Bereits vorhandene Dateien werden beim Aktivieren nicht nachträglich kopiert.

Pro Sicherung wird die Box einmal abgefragt. HIF!E schreibt zuerst auf das erste Ziel und danach unabhängig davon auf SMB. Zum Schutz vor versehentlich lokalen Kopien muss im App-Container ein CIFS- oder SMB3-Mount am angegebenen Pfad sichtbar sein. Fehlt er, zeigt die App den Fehler. Bei einer Teilstörung bleibt die erfolgreiche Kopie erhalten. Wurde die Automatik aktiviert und nur die SMB-Kopie schlug fehl, läuft sie weiter. Nach erfolgreicher primärer Sicherung folgt der nächste SMB-Versuch im nächsten Sicherungsintervall oder per „Jetzt sichern“. Für die Prüfung vor Geräteänderungen zählt das erste Ziel.

Die Anzahl gilt je Box und Ziel. Standard sind 10 Dateien am ersten Ziel und 30 auf SMB. Optional begrenzen `backup_days` und `backup_smb_days` zusätzlich die Aufbewahrung in Tagen. 0 deaktiviert die Altersgrenze. Nach einer neuen geprüften Kopie entfernt HIF!E am jeweiligen Ziel ältere Exporte, sobald eines der beiden Limits erreicht bzw. überschritten wird. Die Größenangaben basieren auf dem lokalen Dateiverzeichnis der App. Außerhalb der App gelöschte Dateien können darin noch enthalten sein. Sicherungskennwort und App-Daten aufbewahren.

## Profile und DHCP

Die Boxübersicht zeigt rechts die Aktionen. Der Stift öffnet den Zugang, der Papierkorb entfernt eine Box nach Bestätigung aus der App. Das Drei-Punkte-Menü enthält verfügbare Aktionen zum Sperren und Löschen des Zugangs. Ein grauer Punkt kann auch eine gesperrte Box bedeuten. Das Info-Symbol neben dem Stift öffnet die Boxdetails. Über dem Namensabgleich steht der Status für Namensabweichungen, MAC- und IP-Konflikte. Bei unvollständigen Daten bleibt die Erfolgsmeldung aus.

Bei mehreren DHCP-Servern zuerst die Box wählen. Der Dialog zeigt die zuständige Box. Zusammengefasste Repeater behalten die Haupt-MAC und Profil-ID jeder Box. Beim Entfernen eines Repeaters gelten die Schutzprüfungen für jedes einzelne Profil.

Die sieben Filter unter Netzwerkverwaltung ersetzen Informationen. Zeile anklicken und „Prüfen“ für Hinweise öffnen. Der Papierkorb im Netzwerk entfernt das Profil auch aktiver Geräte auf allen verwalteten Boxen, auf denen es eindeutig vorhanden ist. Eine Boxauswahl im Filter schränkt die Löschung nicht ein. Alle Boxen vorher sichern und entsperren. Namen und Mesh-Kopplungen können verloren gehen. Bei Teilfehlern die Details vor „Verstanden“ lesen.

Unter „Netzwerkverwaltung“ öffnet eine Zeile die Reiter „Benamung“ und „DHCP“. Das orange DHCP-Symbol öffnet direkt die Reservierung. „+ Reservierung“ bietet die Geräteauswahl und die manuelle MAC-Eingabe. „Reservierung aufheben“ behält das Geräteprofil.

**Offline-Geräte ab 0.13.0.** Unter **Netzwerk → Gerät → DHCP → Reservierung erstellen** übernimmt die App die MAC auch aus einem anderen Boxprofil. Alternativ unter **+ Reservierung** die MAC und die gewünschte IPv4 eingeben. Bei mehreren DHCP-Servern zuerst das Ziel wählen. Ein vorhandenes eindeutiges Profil ohne IP kann aktualisiert werden. Fehlt es auf der DHCP-Box ganz, zeigt die Vorschau eine **experimentelle Neuanlage** über die interne FRITZ!OS-Schnittstelle. Dabei werden nur MAC, IPv4 und Reservierungsflag gesendet. Der Name wird nicht mitkopiert.

Die App prüft die Hauptadressen, bekannte MAC-Zuordnungen, gemeldete Reservierungen und Rückwärts-DNS. Bei fehlender IP berücksichtigt sie auch weitere entsperrte, freigegebene Boxen. Statisch konfigurierte Offline-Geräte können unsichtbar bleiben. Vor dem Bestätigen den Adressplan prüfen. Bei unbestätigter Neuanlage erst aktualisieren und die Zuordnung kontrollieren. Die App wiederholt den Schreibversuch nicht. Falls FRITZ!OS die Neuanlage ablehnt, das Gerät einmal per DHCP verbinden und den vorhandenen Eintrag verwenden. Eine Reservierung ändert die Netzwerkkonfiguration am Endgerät nicht.

„Löschen“ entfernt die Profile auf allen Boxen einschließlich vorhandener DHCP-Reservierungen. Die gemeinsame Vorschau führt die betroffenen Boxen und IPs auf. Bei mehrdeutiger IP oder unbekannter DHCP-Rolle wird die kombinierte Aktion gesperrt. Vor dem ersten Schreibzugriff speichert die App die geprüften Profildaten lokal in delete-*.json. Diese Dateien sind keine vollständigen Sicherungen. Die App prüft die Aufhebung und löscht reservierte Profile zuletzt. Bei einem Fehler versucht sie, die Reservierung nur am weiterhin eindeutig identifizierten ursprünglichen Profil wiederherzustellen. Bereits entfernte Profile bleiben gelöscht. Bei Verbindungsverlust oder Prozessabbruch den Zustand auf den Boxen prüfen.

## Namensabgleich unter Boxen

Die Statuszeile über den Boxen öffnet „Status und Protokoll“ und „Informationen und Einrichtung“. Die Auswahl der Automation gilt pro Browser und verändert weder Zeitplan noch Schaltzustand. Die automatische Zuordnung verwendet die Entitäts-ID aus dem letzten Auftrag. Dazu zuerst die App auf 0.7.3 aktualisieren, danach den Blueprint erneut importieren und die Automation einmal als Vorschau ausführen. Bei älteren Blueprints die Automation im Dialog auswählen.

- Grün bedeutet aktiviert. Das schließt Vorschauen ein. Die Schreibfreigabe wird separat angezeigt.
- Rot bedeutet deaktiviert.
- Orange bedeutet aktiviert mit Fehler beim letzten eindeutig zugeordneten Auftrag.
- Grau bedeutet unbekannt, etwa bei fehlender Zuordnung, getrennter HA-Verbindung oder wenn das eingebettete Fenster den Status nicht bereitstellt.

Die App liest den Zustand über die einbettende HA-Oberfläche alle drei Sekunden bei sichtbarer Seite. Das erfordert keine zusätzliche Core-API-Berechtigung. Sie aktualisiert das letzte Protokoll beim Öffnen und alle 30 Sekunden. Bei mehreren Automationen bleibt der zuletzt empfangene Auftrag sichtbar, auch wenn eine andere Automation für die Anzeige gewählt ist.

[Blueprint direkt in Home Assistant importieren](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fohkaja%2Fhive-network-manager%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhive%2Fhive_namen.yaml)

In Home Assistant eine Automation erstellen und aktivieren. Quelle und Ziel jeweils über die Geräteauswahl **oder** die IPv4-Adresse angeben. Die Auswahlliste stammt aus dem HA-Geräteregister. Pro Gerät wird genau eine MAC benötigt, die der Haupt-MAC einer freigegebenen Box entspricht. Wenn die Box fehlt oder eine andere Schnittstelle gemeldet wird, das Gerätefeld leeren und die IPv4-Adresse verwenden. Die App prüft die Identität erneut vor der Übernahme.

**Auch bei bestehenden Automationen** muss in der App „Automatische Änderungen erlauben“ eingeschaltet sein, bevor ein Auftrag im Schreibmodus ausgeführt wird. Zunächst die Vorschau testen. Nach einem Update den Blueprint für die neuen Felder erneut importieren. Bestehende IPv4-Eingaben bleiben unterstützt. Der Dialog zeigt den Status und das Protokoll des letzten empfangenen Auftrags. Geprüft zählt Quellprofile nach Abzug geschützter und explizit ausgeschlossener MACs. Geändert zählt bestätigte Schreibvorgänge.

### App-Konfiguration

- `allowed_boxes` enthält die erlaubten Box-Adressen, beispielsweise `192.168.10.1,192.168.10.2`. Leer erlaubt alle von der App unterstützten privaten Box-Adressen. Die Liste begrenzt die Ziele der App. Home Assistant regelt den Zugang zur Oberfläche über Ingress.
- `allowed_directions` begrenzt Automationsaufträge, auch Vorschauen. Beispiel für eine Richtung ist `192.168.10.2>192.168.10.1`. Mehrere Paare durch Komma trennen. Leer erlaubt beide Richtungen, soweit `fixed_source` dies zulässt.
- `read_only` sperrt Änderungen auf allen Boxen. Lokale App-Zugänge lassen sich weiter verwalten.
- `allow_auto_apply` ist standardmäßig aus. Der Nur-Lese-Modus hat Vorrang. Bei unterschiedlichen Änderungslimits in App und Blueprint gilt das kleinere Limit.
- Nach dem Speichern der Optionen die App neu starten.

## Schritt für Schritt

Mit fixed_source in den App-Optionen lässt sich die Quell-IP festlegen. Andere Richtungen werden vor der Anmeldung abgewiesen. Die Sperre gilt nur für Automationen.

1. Je Box beim Speichern „Auch für Automationen freigeben“ auswählen. Alternativ in der App-Konfiguration unter accounts je Box host, mac, user und password speichern und die App neu starten. Als mac dient die Haupt-MAC aus der Boxkarte in HIF!E Manager. Bei abweichender MAC stoppt der Auftrag. Die Zugangsdaten werden für jeden Lauf separat verwendet. Die Quelle benötigt Lesezugriff auf die Geräteeinstellungen und das Ziel zusätzlich Schreibzugriff.
2. Die Datei blueprints/automation/hive/hive_namen.yaml aus dem Repository unter /config/blueprints/automation/hive/ speichern. Automationen neu laden, eine Automation aus der Blaupause erstellen und die installierte App HIF!E Manager auswählen.
3. Über „Aktionen ausführen“ einmal manuell starten. Danach in HIF!E Manager unter Boxen → Namensabgleich → Status und Protokoll die Vorschau ansehen. Die Aktion sendet den Auftrag asynchron. Ein erfolgreicher HA-Aufruf bestätigt nur die Übergabe. Im Bericht auf die Uhrzeit achten.
4. Zum Schreiben zuerst die App-Freigabe aktivieren und die Betriebsart der Blaupause ändern oder in der Automation unter actions → data → input den Wert mode von preview auf apply setzen. Das äußere mode bleibt single. Der Zeitplan folgt der Home-Assistant-Zeitzone.

Beispiel für einen direkten Test unter Entwicklerwerkzeuge → Aktionen

```yaml
action: hassio.app_stdin
data:
  app: local_hive_network
  input:
    command: sync_names
    source: "192.168.10.2"
    target: "192.168.10.1"
    mode: preview
    manual_only: true
    exclude: []
```

Der lokale App-Bezeichner ist local_hive_network. Bei abweichender Installation die App in Home Assistant auswählen. Kein Kennwort in der Automation eintragen.

## Verhalten

- Nur vorhandene Zielprofile mit gleicher eindeutiger Haupt-MAC und gleicher eindeutiger IPv4 kommen infrage. Fehlende Geräte, abweichende Adressen, Mesh-Profile, MAC-Gruppen, PC-Platzhalter und Namenskonflikte werden ausgelassen. Inaktive eindeutige Profile können berücksichtigt werden.
- manual_only ist standardmäßig true. Mit false werden auch automatisch erkannte gültige Namen berücksichtigt. exclude akzeptiert eine Liste von MAC-Adressen wie ["02:00:00:00:00:42"]. Konfigurierte Boxen und ausgeschlossene Geräte bleiben außen vor.
- In apply überschreibt der Quellname auch manuell abweichende Namen am Ziel. Nur friendly_name wird geschrieben. Kein Löschen, kein Ändern der IP oder DHCP-Reservierung. Gegenläufige Automationen vermeiden.
- max_changes begrenzt den gesamten Lauf. Oberhalb des Limits wird nichts geschrieben. Bei Fehlern während der Übernahme stoppt HIF!E Manager. Bereits bestätigte Änderungen bleiben bestehen. Bei „Status offen“ das Gerät kontrollieren.
- Die letzte Auswertung liegt in /data/sync.json, das Schreibjournal in /data/journal.jsonl. Zugänge aus den App-Optionen haben Vorrang und funktionieren unabhängig von der Webanmeldung. Automationen mit freigegebenen Webzugängen pausieren beim Sperren oder Entfernen dieser Zugänge. Zum Abschalten die Automation deaktivieren und bei Bedarf die Zugangsdaten aus der App-Konfiguration entfernen.
- Die HA-Optionen enthalten dauerhafte Kennwörter. Zugriff auf HA, App-Daten und Backups beschränken. Die FRITZ!Box-Verbindung verwendet HTTP im vertrauenswürdigen LAN. Vor dem ersten Schreiblauf die Zielbox sichern.
