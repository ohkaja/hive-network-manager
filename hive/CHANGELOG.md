## 0.15.1

- Bei reduziertem Profil entfallen die DHCP- und DNS-Anzeigen auf der Boxkarte. Die Erkennung und die Boxdetails bleiben unverändert.

## 0.15.0

- Netzwerkliste und Mesh-Übersicht unterscheiden Hauptprofile und lokale Repeatermeldungen. Für den Namen hat der Mesh-Master Vorrang, für die IP der DHCP-Server.
- Reine Diagnoseprofile erzeugen keine Namens-, IP- oder MAC-Konflikte. Der Filter „Nur Repeater“ hält Geräte ohne Hauptprofil auffindbar.
- „Prüfen“ zeigt lokale IP, Mesh-IP und Verbindungen getrennt. Ein lokaler LAN-Eintrag am Repeater zählt allein nicht als aktive Verbindung.
- Keine automatische Löschung. Die Schutzprüfungen lesen weiterhin die Originaldaten.

## 0.14.2

- Papierkorb und Löschen im Dialog sind wieder verfügbar, wenn ein Gerät zusätzlich auf einem Repeater mit reduziertem Profil auftaucht.
- Die normale Löschung prüft alle Boxen und kennzeichnet reduzierte Profile in der Vorschau als ausgelassen. Für inaktive Profile bleibt „Mesh bereinigen“ verfügbar.

## 0.14.1

- IP-Clients und Bridges werden auch bei gesetzter DHCP-Option nicht als DHCP-Server angeboten. Die Mesh-Rolle bleibt unabhängig.
- Die Boxdetails zeigen die Betriebsart. Vor Änderungen an Reservierungen wird sie erneut geprüft.

## 0.14.0

- Repeater mit reduziertem Geräteprofil und älterer Anmeldung einbinden, soweit die Firmware die nötigen Daten liefert.
- „Mesh bereinigen“ für eine inaktive MAC mit Vorschau je Box, erneuter Prüfung und Mesh-Master zuletzt.

- Nach dem Löschen prüft die App die Profil-ID je Box. Weitere Kontrollen nach 15 und 60 Sekunden bei geöffneter Ansicht.
- „Wieder erkannt“ kennzeichnet erneut gemeldete MAC-Adressen. Die Geräteprüfung zeigt Profil-IDs und WLAN-Verweise.
- Keine automatische Wiederholung der Löschung.

## 0.13.4

- In der Netzwerkliste stehen IP und MAC nebeneinander, getrennt durch „•“. Fehlt eine Adresse, entfällt der Trenner.

## 0.13.3

- Die Netzwerkliste zeigt das FRITZ!-Modell klein und grau hinter dem Namen und berücksichtigt es bei der Suche.
- Die Anzeige nutzt die Angaben aller verbundenen Boxen. Bei fehlenden oder widersprüchlichen Modellen bleibt der Zusatz aus.

## 0.13.2

- „Probleme gefunden“ öffnet direkt die betroffenen Geräte im Netzwerk. „Alle“ hebt den Filter auf.
- Die Liste sortiert alphabetisch nach Anzeigename und berücksichtigt Zahlen im Namen.
- „Sicherung deaktivieren“ ist auf der Sicherungsseite und im Boxmenü hellorange hervorgehoben.

## 0.13.1

- Der Sicherungsstatus steht neben dem Boxnamen und dem Sicherungssymbol. „Aktuell“ gilt für alle konfigurierten Ziele zusammen.
- „Sicherungen anzeigen“ bündelt Dateien und Speicherbedarf je Ziel, je Box und insgesamt.
- Vier Schaltflächen je Box. „Zertifikat anzeigen“ steht zuletzt und zeigt den Fingerabdruck ohne Sicherungsvorgang.

## 0.13.0

- DHCP-Reservierungen auch für Offline-Geräte ohne aktuelle IP, über die Gerätedetails oder per manueller MAC-Eingabe.
- Fehlt das Geräteprofil auf dem DHCP-Server, kann die App die Anlage experimentell versuchen. Die Vorschau kennzeichnet diesen Fall.
- Erneute Konfliktprüfung vor dem Schreiben und Rücklesen von MAC, IPv4 und Reservierungsstatus bei neuen oder bisher adresslosen Profilen.

## 0.12.0

- Die Boxübersicht zeigt Namensabweichungen, MAC- und IP-Konflikte als gemeinsamen Status über dem Namensabgleich.
- Das Info-Symbol neben dem Stift öffnet die Boxdetails.
- „Sicherungen anzeigen“ öffnet pro Box eine nach Datum sortierte Tabelle mit Download und Löschbestätigung je Datei und Speicherziel.

## 0.11.1

- Die Navigation bleibt unten sichtbar. In Home Assistant lautet die Reihenfolge Boxen, Netzwerk, Sicherungen und Mesh.
- Der untere Abstand berücksichtigt den Home-Indikator. Beim Bereichswechsel beginnt die Ansicht oben.

## 0.11.0

- Die zusätzliche Kopfzeile entfällt. Unter Boxen öffnet die Zeile mit Sync-Symbol, Statuspunkt und Text den Namensabgleich.
- Hell und Dunkel folgen Home Assistant, ersatzweise dem System. Zum Aktualisieren oben herunterziehen oder den Zeitstempel unten anklicken.
- Optional eine zweite Kopie auf einem als Share eingebundenen HA-Netzwerkspeicher (CIFS/SMB). Das erste Ziel bleibt voreingestellt. Nur den HA-Freigabenamen in den Backupeinstellungen hinterlegen.
- Getrennte Aufbewahrung nach Anzahl und Tagen, Dateilisten, Größen, Download, Löschung und Status je Ziel.

## 0.10.0

- Neue Oberfläche im Home-Assistant-Stil mit Boxen, Netzwerk, Mesh und Sicherungen. Die Startseite zeigt den Netzwerkstatus mit direkten Links.
- Helle und dunkle Darstellung. Automatik folgt dem HA-Modus, wenn verfügbar, sonst dem System. Manuelle Auswahl gilt pro Browser.
- Kompakte Geräteliste mit Symbolen und VPN-Filter. Konfliktfilter erscheinen bei Treffern. Geräteaktionen bleiben in der Detailansicht verfügbar.
- Dialoge öffnen sich auf dem Smartphone von unten. Die Mesh-Ansicht ordnet Verbindungen auf schmalen Bildschirmen untereinander an.
- Speicherbedarf der gelisteten Exporte je Box und insgesamt am ausgewählten Sicherungsziel.

## 0.9.3

- Der Export verwendet den von der FRITZ!Box gemeldeten separaten Downloadport. Ziel-IP, HTTPS und die Prüfung des TR-064-Zertifikats bleiben verbindlich.
- Der Fehlerdialog auf der Sicherungsseite zeigt „Sicherungen“ statt „undefined“.

## 0.9.2

- Der TR-064-Export unterstützt auch relative Pfade, lokale Boxnamen und Adressen ohne Port. Der Download bleibt an die ausgewählte Box, HTTPS und das bestätigte Zertifikat gebunden.
- Bei abgelehnten Exportadressen nennt die App den Grund, ohne den Downloadlink oder die Sitzungskennung anzuzeigen.

## 0.9.1

Die App-Konfiguration enthält die beiden Abschnitte „FRITZ!Box-Konfiguration“ und „Backupeinstellungen“. Vor dem Update die bisherigen Optionen sichern und anschließend beide Abschnitte kontrollieren.

- Für neue Sicherungen genügen acht Zeichen im Sicherungskennwort. Vorhandene Dateien behalten ihr ursprüngliches Kennwort.
- Auf der Sicherungsseite liegen 16 Pixel zwischen der letzten Boxkarte und der App-Konfiguration.

## 0.9.0

- Neuer Bereich „Sicherungen“ in Home Assistant mit manuellen und zeitgesteuerten FRITZ!Box-Konfigurationsexporten.
- Kennwort, Speicherort, Intervall, Aufbewahrung und maximales Alter in der App-Konfiguration. Der optionale gemeinsame Speicher erfordert Schreibzugriff auf /share.
- Automatik je Box über das Drei-Punkte-Menü oder nach dem Hinzufügen. Der erste Export erfordert einen Zertifikatsvergleich.
- Die interaktive Vorschau prüft Alter und Dateiintegrität. Ohne aktuelle Sicherung ist eine ausdrückliche Bestätigung je Box erforderlich.
- Beta mit lokalem TR-064-Testserver getestet. Keine automatische Wiederherstellung.

## 0.8.5

- Neue Abgleichprotokolle zeigen für übersprungene Profile den Quellnamen, die IP, die MAC-Adresse und den Grund.
- Erkannte VPN-Profile sind vom Abgleich ausgenommen.
- Eindeutig zusammengehörige Repeater-Schnittstellen mit gleichem Namen zählen als identisch. Der Abgleich schreibt weiterhin keine Repeater-Namen.

## 0.8.4

- VPN-Profile tragen in der Netzwerkverwaltung eine türkise VPN-Markierung und sind über die Suche nach „VPN“ auffindbar. Die FRITZ!Box-Kennung entscheidet über die Zuordnung.
- Ein Klick öffnet die Geräteprüfung. Die VPN-Verwaltung bleibt in FRITZ!OS.

## 0.8.3

- Nur Löschbuttons in Dialogen sind rot gefüllt. Die Papierkörbe der Geräteliste und Boxübersicht sowie das Boxmenü haben wieder ihren bisherigen Stil.
- Der Titel für die Home-Assistant-Seitenleiste lautet „HIF!E“. Der App-Name bleibt „HIF!E Manager“.

## 0.8.2

- Die Boxübersicht zeigt aktive DHCP-Server in Orange und bestätigte DNS-Dienste in Lila.
- Löschaktionen haben rote Schaltflächen mit weißer Schrift oder weißem Symbol.
- Dialoge lassen sich oben rechts über ein X schließen. Fehlermeldungen erfordern weiterhin „Verstanden“.
- Der Namensabgleich öffnet „Status und Protokoll“ und lässt „Informationen und Einrichtung“ eingeklappt.

## 0.8.1

- Die orange DHCP-Markierung steht direkt neben dem Gerätenamen. Am Desktop erscheint sie in der Spalte der zuständigen Box.

## 0.8.0

- DHCP ist in der Netzwerkverwaltung integriert. Das orange DHCP-Symbol öffnet den Reiter direkt. Der neue Filter zählt auch inaktive Geräte mit Reservierung.
- Die Geräteansicht trennt Benamung und DHCP. „Prüfen“ und „Löschen“ stehen unten.
- Die normale Löschbestätigung umfasst auch die Reservierung. Bei einem Fehler versucht die App, sie am eindeutig identifizierten ursprünglichen Profil wiederherzustellen. Bereits gelöschte Profile bleiben gelöscht.

## 0.7.3

- Der Namensabgleich ist jetzt über das Symbol mit zwei Pfeilen in der Kopfzeile erreichbar. Der Dialog bündelt Status, letztes Protokoll, Hinweise und Blueprint-Import.
- Grün steht für eine aktive Automation, Rot für deaktiviert und Grau für unbekannt. Orange zeigt einen Fehler beim letzten zugeordneten Auftrag einer aktiven Automation.
- Die Automation lässt sich im Dialog auswählen. Für die automatische Zuordnung zuerst die App aktualisieren, anschließend den neuen Blueprint importieren und einmal ausführen. Alte Blueprints funktionieren mit manueller Auswahl weiter.

## 0.7.2

- Build-Fehler aus 0.7.1 behoben. Die Datei icon.png ist jetzt im Docker-Build-Kontext enthalten. Ein Test prüft die Freigabeliste für alle COPY-Quellen.

## 0.7.1

- Neues Rettungsring-Icon für Home Assistant und die Kopfzeile.
- Die Boxübersicht zeigt Verbindungsstatus, Aktionen, Rollen und Systemdaten. Unter „Details“ stehen die weiteren Angaben. Sperren und Zugang löschen sind im Drei-Punkte-Menü.
- Die Netzwerkliste fasst Repeater mit übereinstimmendem Namen, gleicher IP und identischen, gegenseitigen MAC-Listen ohne konkurrierende Profile auch bei fehlender Mesh-Topologie zusammen. Die Geräteprüfung zeigt die Haupt-MAC je Box.
- Auf dem Smartphone bleiben Gerätename, MAC, Status und verfügbare Aktionen sichtbar. DHCP zeigt zusätzlich die IP. Die Box steht im Dialog. Bei mehreren DHCP-Servern wird beim Anlegen zuerst die Box gewählt.

## 0.7.0

- Auf schmalen Bildschirmen zeigen Netzwerk und DHCP Gerätekarten mit direkt erreichbarem Papierkorb.
- Bestätigte Mesh-Schnittstellen erhalten eine Erklärung zu 2,4 und 5 GHz. Widersprüchliche Zuordnungen bleiben sichtbar.
- Die Startseite zeigt den letzten Abgleich mit Richtung, Zeit, Ergebnis und Protokoll. Das Info-Symbol öffnet die Einrichtung mit Direktimport.
- Die Blaupause unterstützt die HA-Geräteauswahl, alternative IPv4-Eingabe und ein eigenes Änderungslimit. Für neue Eingabefelder die Blaupause erneut importieren.
- Neu sind IP-Freigabeliste für Boxen, erlaubte Abgleichrichtungen und Nur-Lese-Modus.
- **Beim Update beachten** – Automatische Änderungen erfordern jetzt auch bei bestehenden Automationen die Freigabe „Automatische Änderungen erlauben“ in der App. Ohne Freigabe werden Schreibaufträge abgelehnt. Vorschauen bleiben möglich.

## 0.6.2

- Mehrere MAC-Adressen eines Profils lösen allein keinen Konflikt mehr aus. Listen werden unabhängig von Reihenfolge, Schreibweise und Duplikaten verglichen.
- Die Geräteprüfung zeigt abweichende Aliasse als Hinweise. Bei Konflikten nennt sie die gemeinsame MAC und beide Profile samt Box, IP und Profil-ID.
- Die bisherigen Schutzprüfungen für Schreibzugriffe und Löschungen bleiben aktiv.

## 0.6.1

- Bei Erfolg erscheint ein grüner Haken im hellgrünen Kreis. Bei Fehlern und Teilerfolgen erscheint ein rotes X im hellroten Kreis.
- Erfolgsdialoge schließen nach 1,9 Sekunden. Fehler bleiben bis zur Bestätigung mit „Verstanden“ sichtbar.

## 0.6.0

- Netzwerkverwaltung mit sechs Filteransichten, Zählern und Befunden in der Geräteprüfung. Der separate Reiter Informationen entfällt.
- Geräteprofile auch im Betrieb per Papierkorb oder in der Detailansicht löschen. Die Vorschau umfasst alle verwalteten Boxen, unabhängig vom Filter. Aktive Repeater erfordern eine zusätzliche Bestätigung. Vorher alle betroffenen Boxen sichern.
- DHCP-Reservierung direkt im Bearbeitungsdialog aufheben.
- Ergebnis direkt im Dialog. [OK] schließt automatisch. [X] zeigt Details und erfordert „Verstanden“, auch bei Teilerfolgen.
- Optionale verschlüsselte Zugangsspeicherung mit automatischer Anmeldung und separater Freigabe für Automationen. Schlüssel und Kennwörter liegen im selben App-Datenbereich. Backups schützen.

## 0.5.0
- Neuer Name **HIF!E Manager**. App-ID und Repository-Adresse bleiben gleich.
- Mesh-Rolle, DHCP und DNS direkt am Boxnamen. Mesh-Client bezeichnet die Mesh-Mitgliedschaft, unabhängig vom Internetzugang. DNS zeigt eine erfolgreiche Antwort auf die Testabfrage.
- Startseite aus dem Arbeitsspeicher. Ab 30 Sekunden wird im Hintergrund aktualisiert, ab fünf Minuten direkt neu geladen. „Aktualisieren“ liest immer live.
- Farbige, anklickbare Zeilen in Netzwerk, DHCP und Informationen. Grün bedeutet aktiv, Grau inaktiv. Die Mülltonne öffnet die Vorschau zum Aufheben einer Reservierung.
- Geräteprüfung mit getrennten Boxen, DNS-Ergebnis und ausklappbaren Details. Beim Zurückwechseln bleibt die Eingabe erhalten.

## 0.4.2
- Repository-Struktur für Home Assistant und App-Auswahl in der Automationsblaupause.
- Neutrale Beispieladressen und Anleitung für die lokale Installation aus einem privaten Repository.

## 0.4.1
- Optionale Festlegung der Quellbox für den automatischen Namensabgleich.
