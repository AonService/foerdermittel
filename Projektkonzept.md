# Projektkonzept: Fördermittel-Übersicht

Stand: 29.12.2026

## 1. Ziel

Eine Webseite, die über einen einzigen Link alle öffentlichen Fördermittel in Deutschland zeigt: Bund, alle 16 Länder und EU-Programme. Das System prüft die Quellen jeden Tag selbst und zeigt, was neu ist, was sich geändert hat, was bald endet und was geplant ist.

**Zielgruppen:** nur Unternehmen, Gründer und Privatpersonen. Programme ausschließlich für andere Gruppen (zum Beispiel Vereine, Kommunen oder Hochschulen) werden nicht aufgenommen.

Die Seite soll vier Fragen schnell beantworten:

1. Welche Förderung passt zu mir?
2. Wie viel Geld gibt es, und in welcher Form (Zuschuss, Darlehen, Bürgschaft)?
3. Bis wann muss ich den Antrag stellen?
4. Was ist neu, und was kommt bald?

## 2. Datenquellen

### 2.1 Hauptquelle: Förderdatenbank des Bundes

Die Förderdatenbank des Wirtschaftsministeriums (BMWE) enthält rund 2.500 Programme von Bund, Ländern und EU. Sie bietet den ganzen Bestand als offiziellen XML-Export an.

| Punkt | Stand |
|---|---|
| Adresse | `https://www.foerderdatenbank.de/FDB/WS/export` |
| Format | ZIP mit einer XML-Datei pro Programm |
| Erreichbar | Ja, am 29.12.2026 geprüft (nur Kopfdaten, Inhalt noch nicht geöffnet) |
| Nutzung | Laut offizieller FAQ auch kommerziell erlaubt, mit Namensnennung |
| Lizenz | CC BY 4.0 laut einem Drittprojekt, das sich auf eine Bestätigung der Redaktion beruft |

Zwei Regeln folgen daraus:

- **Nur den Export nutzen, nicht die Webseite auslesen.** Die Webseite hat einen Bot-Schutz und fällt nicht unter die Lizenz.
- **Jeden Tag eine eigene Kopie speichern.** Der Export zeigt nur den aktuellen Stand. Gelöschte Programme verschwinden einfach. Neues, Änderungen und beendete Programme erkennt man nur durch den Vergleich mit gestern.

### 2.2 Die 16 Länder

Viele Landesprogramme stehen schon im Export. Die Förderbanken der Länder melden Neuigkeiten aber oft auf ihren eigenen Seiten. Deshalb werden sie zusätzlich beobachtet.

| Land | Förderinstitut |
|---|---|
| Baden-Württemberg | L-Bank |
| Bayern | LfA Förderbank Bayern, BayernLabo |
| Berlin | Investitionsbank Berlin (IBB) |
| Brandenburg | Investitionsbank des Landes Brandenburg (ILB) |
| Bremen | Bremer Aufbau-Bank (BAB) |
| Hamburg | IFB Hamburg |
| Hessen | WIBank |
| Mecklenburg-Vorpommern | Landesförderinstitut (LFI) |
| Niedersachsen | NBank |
| Nordrhein-Westfalen | NRW.BANK |
| Rheinland-Pfalz | Investitions- und Strukturbank (ISB) |
| Saarland | SIKB |
| Sachsen | Sächsische Aufbaubank (SAB) |
| Sachsen-Anhalt | Investitionsbank Sachsen-Anhalt |
| Schleswig-Holstein | IB.SH |
| Thüringen | Thüringer Aufbaubank |

Für jede Seite ist vor dem Start zu klären: Gibt es RSS oder Newsletter? Was erlauben `robots.txt` und Nutzungsbedingungen? Seiten, die automatische Abrufe verbieten, werden nicht ausgelesen, sondern nur verlinkt.

### 2.3 Weitere Quellen

- **Bund:** KfW, BAFA, Förderbekanntmachungen des Forschungsministeriums (BMFTR), Bundesanzeiger
- **EU:** Funding & Tenders Portal. Es zeigt auch angekündigte Aufrufe. Eine öffentliche Schnittstelle wird mehrfach beschrieben, die offizielle Dokumentation muss noch geprüft werden.
- **Vereine und Ehrenamt:** Datenbank der Deutschen Stiftung für Engagement und Ehrenamt (nur falls diese Zielgruppe wichtig ist)

### 2.4 Zukünftige Fördermittel

Dafür gibt es keine fertige Datenbank. Eine KI-Recherche sucht deshalb in Pressemitteilungen der Ministerien, Haushaltsplänen, Entwürfen von Richtlinien und EU-Vorankündigungen. Jeder Fund bekommt eine von drei Stufen:

| Stufe | Bedeutung |
|---|---|
| **Bestätigt** | Richtlinie veröffentlicht, Startdatum bekannt |
| **Angekündigt** | Offizielle Stelle hat das Programm genannt, Details fehlen |
| **Möglich** | Nur in Plänen, Entwürfen oder Haushaltsdebatten |

Kein Eintrag ohne Link zur Originalquelle und Datum. Geplante Programme stehen immer getrennt von den aktiven.

## 3. Täglicher Ablauf

Jeden Morgen, zum Beispiel um 5 Uhr:

1. **Laden:** Export holen und als Tageskopie speichern.
2. **Vergleichen:** neu, geändert, unverändert oder entfernt.
3. **Länder und Bund prüfen:** RSS und erlaubte Neuigkeiten-Seiten auf Änderungen prüfen.
4. **Recherchieren:** KI sucht nach angekündigten Programmen.
5. **Auswerten:** KI liest nur neue und geänderte Texte und füllt die Felder aus Abschnitt 4.
6. **Doppelte zusammenführen:** gleiches Programm aus mehreren Quellen wird ein Eintrag.
7. **Kontrollieren:** Fehlt eine Quelle oder verschwinden plötzlich sehr viele Programme, bleibt der alte Stand online und eine Warnung geht raus.
8. **Veröffentlichen:** Webseite aktualisieren, auf Wunsch E-Mail mit Neuigkeiten senden.

## 4. Daten pro Förderprogramm

| Gruppe | Felder |
|---|---|
| Basis | Name, Kurzbeschreibung in einfacher Sprache, Fördergeber |
| Gebiet | Bund, Bundesland oder EU |
| Wer | Unternehmen, Gründer, Vereine, Kommunen, Privatpersonen, Forschung |
| Thema | Digitalisierung, Energie, Bau, Personal, Innovation, Kultur usw. |
| Geld | Förderart, Mindest- und Höchstbetrag, Förderquote |
| Zeit | Start, Frist, laufend oder einmalig |
| Antrag | Voraussetzungen, Antrag vor Projektbeginn nötig (ja/nein), Kontakt, Link |
| Kontrolle | Quelle, zuletzt geprüft, zuletzt geändert, Änderungsverlauf |

**Schwierigster Punkt:** Beträge, Quoten und Fristen stehen in den Quellen oft nur im Fließtext. Die KI liest sie heraus und speichert den Originalsatz dazu. Findet sie nichts, steht dort „nicht angegeben“. Sie darf nie schätzen.

## 5. Weboberfläche

**Startseite**
- Zahlen oben: aktive Programme, neu diese Woche, Fristen in 30 Tagen, angekündigt
- Listen: „Neu“, „Endet bald“, „Kommt demnächst“
- Datum der letzten erfolgreichen Prüfung

**Alle Förderungen**
- Suchfeld und Filter: Bundesland, Zielgruppe, Thema, Förderart, Frist
- Bei der Wahl eines Bundeslands erscheinen bundesweite Programme automatisch mit
- Sortierung nach Frist, Neuheit oder Betrag

**Deutschlandkarte:** Klick auf ein Land zeigt dessen Programme

**Detailseite:** alle Felder aus Abschnitt 4, Originalsatz zu Betrag und Frist, Link zur offiziellen Seite

**Merkliste:** interessante Programme speichern, mit Status (interessant, Antrag läuft, erledigt)

**Quellen-Status:** pro Quelle, wann sie zuletzt geprüft wurde und ob es Fehler gab

Alles auf Deutsch und gut nutzbar auf Handy und Computer.

## 6. Technik

Empfehlung: klein anfangen. Bei etwa 2.500 Programmen braucht es keinen eigenen Server.

| Teil | Empfehlung | Grund |
|---|---|---|
| Tägliche Prüfung | Python-Skript | Gut für XML, Vergleiche und Textverarbeitung |
| Zeitplan | GitHub Actions | Kein Server nötig, läuft auch bei ausgeschaltetem Computer |
| Speicher | SQLite plus tägliche Kopien | Einfach und leicht zu sichern |
| Webseite | Statische Seite mit JSON-Daten | Schnell, günstig, wenig Angriffsfläche |
| Hosting | Cloudflare Pages oder ähnlich | Fester Link, auf Wunsch mit Zugangsschutz |
| KI | Claude API | Texte auswerten und recherchieren |

Die Merkliste liegt zuerst nur im eigenen Browser. Benutzerkonten und ein gemeinsamer Stand für ein Team brauchen später eine Datenbank auf einem Server.

## 7. Kosten

Schätzung mit den Claude-Preisen vom 29.12.2026. Annahme: etwa 5.000 Token Eingabe und 800 Token Ausgabe pro Programm. Die echte Textlänge muss noch gemessen werden.

| Posten | Kosten |
|---|---|
| Erste Auswertung aller 2.500 Programme | einmalig ca. 23 $ (Sonnet 5.6, Batch) oder ca. 1 $ (Haiku 5.5, Batch) |
| Auswertung täglicher Änderungen | wahrscheinlich wenige Dollar im Monat |
| KI-Recherche für Bund und 16 Länder, täglich | ca. 70 $ im Monat |
| Dieselbe Recherche, einmal pro Woche | ca. 10 $ im Monat |
| Hosting und Zeitplan | bei dieser Größe voraussichtlich in kostenlosen Tarifen |
| Eigene Domain (optional) | je nach Endung, meist ein kleiner Jahresbetrag |

Rechnung für die Recherche: 17 Gebiete mit je 3 Suchen, 40.000 Token Eingabe und 2.000 Token Ausgabe mit Sonnet 5.6 ergeben rund 2,25 $ pro Lauf.

**Empfehlung:** Export und Neuigkeiten-Seiten täglich prüfen, die KI-Recherche nach Ankündigungen zuerst wöchentlich. Zusätzlich ein festes Monatslimit bei der API einstellen.

## 8. Recht

- **Quellenangabe:** „Förderdatenbank des Bundes, BMWE“ mit Lizenz und Hinweis auf eigene Bearbeitung
- **Kein amtlicher Eindruck:** keine Bundesadler oder Logos der Ministerien
- **Haftungshinweis:** Verbindlich sind nur die offiziellen Richtlinien, die Seite ersetzt keine Beratung
- **Impressum und Datenschutzerklärung:** nötig, wenn die Seite öffentlich ist
- **Datenschutz:** ohne Konten und Tracking bleibt der Aufwand gering. Eine E-Mail-Funktion braucht Einwilligung und Abmeldelink
- Bei öffentlichem oder kommerziellem Angebot sollte ein Anwalt kurz prüfen

## 9. Risiken

| Risiko | Lösung |
|---|---|
| KI liest Betrag oder Frist falsch | Originalsatz anzeigen, Stichproben prüfen, „nicht angegeben“ statt Schätzung |
| Quelle fällt aus oder ändert ihr Format | Alten Stand behalten, Warnung senden |
| Landesseite verbietet automatische Abrufe | Export, RSS oder Newsletter nutzen, sonst nur verlinken |
| Programm ist aktiv, aber das Geld ist aufgebraucht | Hinweis „vor Antrag Verfügbarkeit prüfen“ und Kontakt zeigen |
| Ankündigung wird nie umgesetzt | Drei Stufen, Datum und Quelle, alte Einträge regelmäßig neu prüfen |

Eine Garantie auf „wirklich alle“ Fördermittel ist nicht möglich. Kommunale Programme und Stiftungen sind am Anfang nicht enthalten.

## 10. Umsetzung in Phasen

| Phase | Inhalt | Fertig, wenn |
|---|---|---|
| 1. Grundversion | Export laden, speichern, Webseite mit Suche, Filtern und Details | Alle Programme aus dem Export sind über einen Link auffindbar |
| 2. Automatik | Täglicher Lauf, Vergleich, „Neu“ und „Geändert“, Warnungen | 7 Tage ohne Eingriff gelaufen |
| 3. KI-Auswertung | Betrag, Quote, Frist, einfache Zusammenfassung | 50 Programme von Hand geprüft, Fehlerquote bekannt |
| 4. Länder und Zukunft | Landesquellen, EU, Ankündigungen in drei Stufen | Alle 16 Länder im Quellen-Status sichtbar |
| 5. Komfort | Merkliste, Karte, E-Mail, Zugangsschutz | Nach Bedarf |

Phase 1 ist allein schon nützlich und braucht weder API-Schlüssel noch laufende Kosten.

## 11. Was ich von dir brauche

**Für Phase 1**
- Erlaubnis, die Exportdatei herunterzuladen
- Für wen ist die Seite: nur für dich, für dein Team oder öffentlich?
- Welche Zielgruppe ist am wichtigsten: Unternehmen, Gründer, Vereine, Privatpersonen?

**Ab Phase 2**
- GitHub-Konto und Hosting-Konto

**Ab Phase 3**
- Claude-API-Konto mit Monatslimit. Den Schlüssel trägst du selbst ein, bitte nie in den Chat schreiben

## 12. Quellen

- [FAQ der Förderdatenbank zum Export](https://www.foerderdatenbank.de/FDB/Content/DE/FAQ/05-export-foerderdatenbank.html)
- [Datenportal des BMWE](https://daten.bundeswirtschaftsministerium.de/)
- [foerderdatenbank-mcp, offenes Drittprojekt mit Lizenzhinweisen](https://github.com/New-Life-Digital/foerderdatenbank-mcp)
- [Civic Data Lab: Föderierte Förderdaten](https://civic-data.de/blog/foederierte-foerderdaten-das-civic-data-lab-foerdert-open-data/)
- [Förderinstitute der Länder (SAB)](https://www.sab.sachsen.de/förderinstitute-anderer-bundesländer1) und [VÖB-Grafiken 2026](https://www.voeb.de/fileadmin/Dateien/Presse/Grafiken/Grafiken_Foerderbanken_2026.pdf)
- [EU-Portal: Beschreibung der Schnittstelle (Drittquelle)](https://www.emdesk.com/horizon-2020-horizon-europe-basics-guide/eu-funding-tenders-portal-api-guide)
- [Claude-API-Preise](https://platform.claude.com/docs/en/about-claude/pricing)

Die FAQ und die Seiten der Förderinstitute wurden über Suchergebnisse ausgewertet, nicht direkt geöffnet.
