# Fördermittel-Übersicht

Webseite auf dem eigenen Computer mit Förderprogrammen für Unternehmen, Gründer und Privatpersonen.
Quelle: XML-Export der Förderdatenbank des Bundes (BMWE, CC BY 4.0). Braucht nur Python 3, keine weiteren Pakete.

| Befehl | Zweck |
|---|---|
| `python3 start.py` | Webseite unter http://localhost:8420 starten. Holt alle 3 Tage um 15 Uhr neue Daten und beim Start, falls ein Abruf fehlt |
| `python3 abruf.py` | Sofort neue Daten holen |
| `python3 tests/test_abruf.py` | Tests |

- Lokal läuft der Abruf nur, solange `start.py` läuft.
- Bei einem Fehler oder auffällig wenigen Programmen bleibt der letzte gute Stand online, die Webseite zeigt eine Warnung. Neuer Versuch nach 3 Stunden.
- `daten/foerder.db` enthält den Verlauf (neu, geändert, entfernt). Nicht löschen. Vom Export bleiben die letzten 14 Dateien in `daten/exporte`.
- Zielgruppen ändern: Tabelle `ZIELGRUPPEN` in `abruf.py`. Danach `daten/foerder.db` neu anlegen lassen, sonst gelten die weggefallenen Programme als „entfernt“.

## Online-Betrieb

`.github/workflows/abruf.yml` läuft alle 3 Tage (am 1., 4., 7. … jedes Monats) um 15 Uhr auf GitHub, auch wenn der eigene Computer aus ist: Export laden, vergleichen,
Webseite auf GitHub Pages veröffentlichen. Der Verlauf liegt komprimiert im Zweig `stand`. Schlägt der Abruf fehl, bleibt der
letzte gute Stand online und der Lauf wird als fehlgeschlagen markiert.

## Wer stellt den Antrag?

Die Förderdatenbank hat dafür kein Feld. `antragswege()` in `abruf.py` erkennt den Weg über feste Textregeln (selbst, Hausbank,
Kammer/Leitstelle, Projektkoordinator) und speichert den Originalsatz als Beleg. Ohne klaren Satz steht dort „nicht angegeben“.

## Likes

`likes/` enthält den gemeinsamen Speicher (Cloudflare Worker mit D1-Datenbank). Gespeichert werden nur Programm-Kennung und eine
zufällige Kennung des Browsers. Die Adresse steht in `web/likes.js` (`URL_ONLINE`) und muss auch in der Zeile
`Content-Security-Policy` in `web/index.html` stehen. Lokal testen: `cd likes && npx wrangler dev --local --port 8787`.
