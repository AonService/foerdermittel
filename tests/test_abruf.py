import contextlib, datetime as dt, io, json, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest import mock
from xml.sax.saxutils import escape
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import abruf, start

K = "target:/BMWI/SiteGlobals/Categories/FDB/"
def programm(name, titel, ziel="unternehmen", text="<p>Text</p>", kopf=""):
    def feld(n, t): return f'<property name="gsb:{n}"><text>{escape("<![CDATA[<div>" + t + "</div>]]>")}</text></property>'
    return (f'<document xmlns:xlink="http://www.w3.org/1999/xlink" name="{name}" path="/BMWI/FDB/Content/DE/Foerderprogramm/Bund/X" type="gsb:ServiceOffer">'
            + feld("title", titel) + feld("summary", text) + feld("header", kopf)
            + f'<property name="gsb:cl2Processes"><link xlink:href="{K}Foerderberechtigte/{ziel}"/></property></document>')

class Test(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.b = Path(t.name)
        m = mock.patch.object(abruf, "MIN_PROGRAMME", 5); m.start(); self.addCleanup(m.stop)
        self.basis = {f"p{i}": programm(f"p{i}", f"Titel {i}") for i in range(20)}
    def lauf(self, docs, tag):
        z = self.b / "e.zip"
        with zipfile.ZipFile(z, "w") as f:
            for n, x in docs.items(): f.writestr(f"{n}.xml", x)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return abruf.lauf(self.b, z, tag)
    def lies(self, n): return json.loads((self.b / "web/daten" / n).read_text())
    def test_vergleich(self):
        self.assertTrue(self.lauf(self.basis, "2027-01-01")); self.assertEqual(self.lies("aenderungen.json"), [])
        self.assertTrue(self.lauf(self.basis, "2027-01-02")); self.assertEqual(self.lies("aenderungen.json"), [])
        d = dict(self.basis); del d["p0"]; d["p1"] = programm("p1", "Titel 1", text="<p>Anders</p>"); d["neu"] = programm("neu", "Ganz neu")
        self.assertTrue(self.lauf(d, "2027-01-03"))
        self.assertEqual({(a["titel"], a["art"], a["felder"]) for a in self.lies("aenderungen.json")},
                         {("Titel 0", "entfernt", ""), ("Titel 1", "geändert", "Beschreibung"), ("Ganz neu", "neu", "")})
        self.assertEqual([p["titel"] for p in self.lies("liste.json") if p.get("entfernt")], ["Titel 0"])
        d["p0"] = self.basis["p0"]; self.assertTrue(self.lauf(d, "2027-01-04"))
        self.assertEqual(self.lies("aenderungen.json")[0]["felder"], "wieder im Export")
        self.assertFalse([p for p in self.lies("liste.json") if p.get("entfernt")])
    def test_ausfall_behaelt_alten_stand(self):
        self.lauf(self.basis, "2027-01-01"); alt = (self.b / "web/daten/liste.json").read_bytes()
        self.assertFalse(self.lauf(dict(list(self.basis.items())[:10]), "2027-01-02"))
        (self.b / "k.zip").write_text("<html>Captcha</html>")
        with contextlib.redirect_stderr(io.StringIO()): self.assertFalse(abruf.lauf(self.b, self.b / "k.zip", "2027-01-02"))
        self.assertEqual((self.b / "web/daten/liste.json").read_bytes(), alt)
        s = self.lies("status.json"); self.assertTrue(s["erfolg"]); self.assertIn("ZIP", s["fehler"]["meldung"])
        for x in (self.b / "web/daten").rglob("*.json"): x.unlink()          # frischer Online-Rechner
        self.assertFalse(self.lauf({}, "2027-01-02")); self.assertEqual(len(self.lies("liste.json")), 20)
        self.assertTrue(self.lauf(self.basis, "2027-01-03")); self.assertIsNone(self.lies("status.json")["fehler"])
    def test_download_ausfall(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("kein Netz")), contextlib.redirect_stderr(io.StringIO()):
            self.assertFalse(abruf.lauf(self.b))
        self.assertIn("kein Netz", self.lies("status.json")["fehler"]["meldung"])
    def test_nur_gewuenschte_zielgruppen(self):
        d = dict(self.basis); d["k"] = programm("k", "Nur Kommune", "kommune"); d["v"] = programm("v", "Nur Verein", "verband_vereinigung"); d["pp"] = programm("pp", "Privat", "privatperson")
        self.lauf(d, "2027-01-01"); t = [p["titel"] for p in self.lies("liste.json")]
        self.assertNotIn("Nur Kommune", t); self.assertNotIn("Nur Verein", t); self.assertIn("Privat", t)
    def test_phasen(self):
        U, G, P = "unternehmen", "existenzgruenderin", abruf.phasen
        self.assertEqual(P({G}, set()), {"vor": 2, "neu": 2})
        self.assertEqual(P({U}, {"nicht_relevant"}), {"neu": 1, "jung": 1, "alt": 1})
        self.assertEqual(P({U}, set()), {"neu": 0, "jung": 0, "alt": 0})
        self.assertEqual(P({U, G}, {"nicht_relevant"}), {"vor": 2, "neu": 2, "jung": 1, "alt": 1})
        self.assertEqual(P({U, G}, {"03", "04"}), {"alt": 2})
        self.assertEqual(P({U}, {"kleiner_als_eins", "01"}), {"neu": 2, "jung": 2})
        self.assertEqual(P({"privatperson"}, set()), {})
    def test_html_ist_harmlos(self):
        h = abruf.sauberes_html('<p onclick="x()">A<script>alert(1)</script><img src=x onerror=y><a href="javascript:z">B</a><a href="https://a.de/?x=1&y">C</a>&lt;b&gt;</p>', {})
        for boese in ("script", "onclick", "onerror", "javascript", "<img", "alert", "<b>"): self.assertNotIn(boese, h)
        self.assertIn('href="https://a.de/?x=1&amp;y"', h)
    def test_reparieren(self):
        for a, b in {"fu?r Gru?nder": "für Gründer", "2021?2027": "2021–2027", "Bank ? Neubau": "Bank – Neubau", "Thema ?Neue Wege? im": "Thema „Neue Wege“ im",
                     "Wer wird gefördert?": "Wer wird gefördert?", "https://a.de/x?id=u?b": "https://a.de/x?id=u?b", "Was? Wie? Wo?": "Was? Wie? Wo?"}.items():
            self.assertEqual(abruf.reparieren(a), b)
    def test_status_und_daten(self):
        s = abruf.status_aus
        self.assertEqual([s(""), s("Förderprogramm aktiv, Antragstellung nicht mehr möglich"), s("aktiv, Antragstellung derzeit nicht möglich"), s("ausschließlich Anträge auf Verlängerung möglich")], ["ohne", "zu", "pause", "eingeschraenkt"])
        self.assertEqual(abruf.daten_im_text("bis 31. März 2027 oder 1.12.2026, 31.02.2027"), ["2026-12-01", "2027-03-31"])
    def test_kurztext_beginnt_mit_inhalt(self):
        inhalt = "Gefördert wird der Austausch alter Heizungen in Wohngebäuden."
        self.assertEqual(abruf.kern(f"<h4>Rechtsgrundlage</h4><p>BAnz AT</p><h4>Ziel und Gegenstand</h4><p>{inhalt}</p>"), inhalt)
    def test_antragswege(self):
        def W(satz, richtlinie=""): return set(abruf.antragswege({"procMethod": "", "procInfluence": "", "summary": f"<p>{satz}</p>", "regulatoryFWork": "", "bodyText": richtlinie}))
        self.assertEqual(W("Richten Sie Ihren Antrag bitte vor Beginn an Ihre Hausbank oder ein anderes Kreditinstitut Ihrer Wahl."), {"hausbank"})
        self.assertEqual(W("Richten Sie Ihren Antrag bitte an die NRW.BANK."), {"selbst"})
        self.assertEqual(W("Anträge sind über die Hausbank einzureichen oder direkt zu richten an die MBG."), {"hausbank", "selbst"})
        self.assertEqual(W("Ihren Antrag stellen Sie über ein Finanzierungsinstitut an die IFB Hamburg."), {"hausbank"})
        self.assertEqual(W("Ihren Antrag richten Sie an die Handwerkskammer Berlin."), {"kammer"})
        self.assertEqual(W("Stellen Sie Ihren Antrag bei der Landwirtschaftskammer Niedersachsen."), {"selbst"})
        self.assertEqual(W("Der Verbundkoordinator reicht die Projektskizze elektronisch ein."), {"koordinator"})
        self.assertEqual(W("Die Verpflichtungen der Bürgschaftsbank werden auf Grundlage des Gesetzes durch die Hausbank wahrgenommen."), set())
        self.assertEqual(W("Gefördert werden Maschinen.", "<p>Der Antrag ist bei der Bewilligungsbehörde einzureichen.</p>"), {"selbst"})
    def test_kommt_bald(self):
        d = json.loads((Path(abruf.__file__).parent / "redaktion/kommt-bald.json").read_text("utf-8")); L = d["eintraege"]
        self.assertEqual(len({b["id"] for b in L}), len(L))
        gebiete = set(abruf.GEBIETE.values()) | {"EU"}; dt.date.fromisoformat(d["stand"])
        for b in L:
            with self.subTest(b["titel"]):
                self.assertRegex(b["id"], r"^[0-9a-f]{12}$"); self.assertIn(b["stufe"], {"bestaetigt", "angekuendigt", "moeglich"})
                self.assertIn(b["gebiet"], gebiete); self.assertTrue(b["fuer"] and set(b["fuer"]) <= set(abruf.PHASEN) | {"privat"})
                self.assertEqual(b["termine"], sorted(dt.date.fromisoformat(t).isoformat() for t in b["termine"]))
                self.assertTrue(all(b[k] for k in ("titel", "wann", "kurz", "achtung")) and b["quellen"])
                self.assertTrue(all(abruf.sichere_url(q["url"]) for q in b["quellen"]))
    def test_berater(self):
        def B(text, richtlinie=""): return abruf.berater({"title": "", "summary": text, "procMethod": "", "regulatoryFWork": "", "bodyText": richtlinie})
        x = B("<p>Das Land unterstützt Sie bei der Inanspruchnahme externer Beratungsleistungen.</p>"); self.assertEqual((x["kosten"], x["zulassung"]), ("ja", ""))
        self.assertIn("externer Beratungsleistungen", x["kostensatz"])
        x = B("<p>Nicht gefördert werden:</p><ul><li>Personalkosten</li><li>Ausgaben für Unternehmensberatungen</li></ul>"); self.assertEqual(x["kosten"], "nein")
        self.assertEqual(B("<p>Gefördert werden:</p><ul><li>externe Beratungsleistungen</li></ul><p>Nicht förderfähig sind Beratungen, die</p><ul><li>Rechtsfragen betreffen</li></ul>")["kosten"], "teils")
        self.assertEqual(B("<p>Bitte vereinbaren Sie vor Antragstellung ein kostenloses Beratungsgespräch zur Förderung.</p>")["kosten"], "")
        self.assertEqual(B("<p>Die Beratung darf ausschließlich durch vom BAFA gelistete Beratungsunternehmen durchgeführt werden.</p>")["zulassung"], "ja")
        self.assertEqual(B("<p>Die erforderliche Qualifikation des Beraters ist nachzuweisen.</p>")["zulassung"], "quali")
        self.assertEqual(B("<p>Die Kosten müssen durch eine Steuerberaterin bestätigt werden, die zugelassen ist.</p>")["zulassung"], "")
        for k, v in abruf.BERATER_GEPRUEFT.items():
            self.assertRegex(k, r"^[0-9a-f]{12}$"); self.assertTrue(abruf.sichere_url(v["quelle"]["url"]))
    def test_zeitplan(self):
        E, f = {"erfolg": {"zeit": "2027-01-04T15:03:00"}}, start.faellig
        self.assertTrue(f({}, dt.datetime(2027, 1, 5, 9)))
        self.assertFalse(f(E, dt.datetime(2027, 1, 6, 16)))
        self.assertFalse(f(E, dt.datetime(2027, 1, 7, 14, 59)))
        self.assertTrue(f(E, dt.datetime(2027, 1, 7, 15, 0)))
        self.assertFalse(f({**E, "fehler": {"zeit": "2027-01-07T15:00:00"}}, dt.datetime(2027, 1, 7, 16)))
        self.assertTrue(f({**E, "fehler": {"zeit": "2027-01-07T15:00:00"}}, dt.datetime(2027, 1, 7, 18, 1)))

if __name__ == "__main__": unittest.main()
