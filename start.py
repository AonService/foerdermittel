"""Startet die Webseite auf diesem Computer und holt alle 3 Tage neue Daten.  python3 start.py"""
import datetime as dt, functools, http.server, json, os, threading, time
from pathlib import Path
import abruf

PORT = int(os.environ.get("PORT", 8420))
ALLE_TAGE, UHRZEIT = 3, 15        # alle 3 Tage um 15 Uhr
PAUSE_NACH_FEHLER = 3 * 3600     # nach einem Fehler frühestens in 3 Stunden wieder versuchen


def faellig(status, jetzt):
    """Fällig ab 15 Uhr am dritten Tag nach dem letzten geglückten Abruf."""
    erfolg, fehler = status.get("erfolg"), status.get("fehler")
    if erfolg:
        naechster = dt.datetime.fromisoformat(erfolg["zeit"]) + dt.timedelta(days=ALLE_TAGE)
        if jetzt < naechster.replace(hour=UHRZEIT, minute=0, second=0, microsecond=0):
            return False
    return not (fehler and (jetzt - dt.datetime.fromisoformat(fehler["zeit"])).total_seconds() < PAUSE_NACH_FEHLER)


def zeitplan():
    datei = abruf.BASIS / "web" / "daten" / "status.json"
    while True:
        try:
            status = json.loads(datei.read_text("utf-8")) if datei.exists() else {}
            if faellig(status, dt.datetime.now()):
                abruf.lauf()
        except Exception as e:
            print("Zeitplan:", e, flush=True)
        time.sleep(300)


class Seite(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    threading.Thread(target=zeitplan, daemon=True).start()
    print(f"Fördermittel-Übersicht: http://localhost:{PORT}  (Beenden mit Ctrl+C)", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Seite, directory=str(Path(abruf.BASIS) / "web"))).serve_forever()
