"""Täglicher Abruf der Förderdatenbank: laden, prüfen, vergleichen, Webseiten-Daten schreiben.

python3 abruf.py                 Export laden und verarbeiten
python3 abruf.py --datei X.zip   vorhandene Datei verarbeiten (kein Download)
"""
import argparse, datetime as dt, fcntl, hashlib, html, json, os, re, sqlite3, sys, urllib.request, zipfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

BASIS = Path(__file__).resolve().parent
EXPORT_URL = "https://www.foerderdatenbank.de/FDB/WS/export"
HREF = "{http://www.w3.org/1999/xlink}href"
ORDNER = "/BMWI/FDB/Content/DE/Foerderprogramm/"
MAX_ENTPACKT = 1_000_000_000
MAX_DOWNLOAD = 300_000_000
MIN_PROGRAMME = 1500          # weniger im Export = sicher unvollständig
MAX_SCHWUND = 0.10            # mehr als 10 % weniger als zuletzt = nicht übernehmen
EXPORTE_BEHALTEN = 14

# Nur diese Zielgruppen interessieren. Programme ohne eine davon werden nicht aufgenommen.
ZIELGRUPPEN = {"unternehmen": "Unternehmen", "existenzgruenderin": "Gründer", "privatperson": "Privatpersonen"}
GEBIETE = {"_bundesweit": "Bundesweit", "bundesweit": "Bundesweit", "baden_wuerttemberg": "Baden-Württemberg",
           "bayern": "Bayern", "berlin": "Berlin", "brandenburg": "Brandenburg", "bremen": "Bremen", "hamburg": "Hamburg",
           "hessen": "Hessen", "mecklenburg_vorpommern": "Mecklenburg-Vorpommern", "de_ni": "Niedersachsen",
           "nordrhein_westfalen": "Nordrhein-Westfalen", "rheinland_pfalz": "Rheinland-Pfalz", "saarland": "Saarland",
           "sachsen": "Sachsen", "de_st": "Sachsen-Anhalt", "schlesig_holstein": "Schleswig-Holstein",
           "thueringen": "Thüringen", "sonstige": "Sonstige Gebiete"}
THEMEN = {"infrastruktur": "Infrastruktur", "gesundheit_soziales": "Gesundheit & Soziales",
          "unternehmensfinanzierung": "Unternehmensfinanzierung", "forschung_innovation_themenspezifisch": "Forschung (themenspezifisch)",
          "forschung_innovation_themenoffen": "Forschung (themenoffen)", "aus_weiterbildung": "Aus- & Weiterbildung",
          "umwelt_naturschutz": "Umwelt & Naturschutz", "landwirtschaft_laendliche_entwicklung": "Landwirtschaft & ländlicher Raum",
          "existenzgruendung_festigung": "Gründung & Festigung", "energieeffizienz_erneuerbare_energien": "Energie",
          "mobilitaet": "Mobilität", "kultur_medien_sport": "Kultur, Medien & Sport", "digitalisierung": "Digitalisierung",
          "regionalfoerderung": "Regionalförderung", "wohnungsbau_modernisierung": "Wohnen & Modernisieren", "arbeit": "Arbeit",
          "smart_cities_regionen": "Smart Cities & Regionen", "beratung": "Beratung", "staedtebau_stadterneuerung": "Städtebau",
          "frauenfoerderung": "Frauenförderung", "aussenwirtschaft": "Außenwirtschaft", "messen_ausstellungen": "Messen",
          "corona": "Corona"}
ARTEN = {"zuschuss": "Zuschuss", "darlehen": "Darlehen", "buergschaft": "Bürgschaft", "beteiligung": "Beteiligung",
         "garantie": "Garantie", "sonstige": "Sonstige"}
GROESSEN = {"kleinstunternehmen": "Kleinst", "kleines_unternehmen": "Klein", "mittleres_unternehmen": "Mittel", "grosses_unternehmen": "Groß"}
GEBER = {"bund": "Bund", "land": "Land", "eu": "EU"}
TEXTFELDER = {"title": "Titel", "header": "Status", "teaserText": "Kurzbeschreibung", "summary": "Beschreibung",
              "regulatoryFWork": "Voraussetzungen", "procInfluence": "Fristen", "procMethod": "Antragsverfahren",
              "competenceDescr": "Unterlagen", "bodyText": "Richtlinie"}


class AbrufFehler(Exception):
    pass


# ---------- Text ----------
def reparieren(t):
    """Der Export ersetzt manche Sonderzeichen durch '?'. Nur eindeutige Muster werden korrigiert."""
    teile = re.split(r"(\S*(?:://|www\.)\S*)", t)          # Internetadressen nie anfassen
    for i in range(0, len(teile), 2):
        s = teile[i]
        s = re.sub(r"([aouAOU])\?(?=[a-zß])", lambda m: dict(zip("aouAOU", "äöüÄÖÜ"))[m[1]], s)
        s = re.sub(r"(?<=\s)\?(?=\s)", "–", s)
        s = re.sub(r"(?<=\d)\?(?=\d)", "–", s)
        s = re.sub(r"(?<=\d)\?(?=%)", " ", s)
        s = re.sub(r"(?<=[A-ZÄÖÜ]{2})\?(?=[A-ZÄÖÜ]{2})", "-", s)
        s = re.sub(r"(?<=[a-z])\?(?=s\b)", "’", s)
        s = re.sub(r"(?:(?<=^)|(?<=[\s(\[/]))\?(?=\w)([^?]{1,250}?)(?<=[\w.!)%])\?(?=[\s.,;:)\]/-]|$)", r"„\1“", s)
        teile[i] = s
    return "".join(teile)


class Sauber(HTMLParser):
    """Lässt nur harmlose Formatierung und http(s)-Links durch."""
    ERLAUBT = {"p", "ul", "ol", "li", "table", "thead", "tbody", "tr", "td", "th", "strong", "em", "sup", "sub"}
    KOPF = {f"h{i}" for i in range(1, 7)}
    VERWERFEN = {"script", "style"}

    def __init__(self, links):
        super().__init__(convert_charrefs=True)
        self.links, self.aus, self.text, self.offen, self.stumm = links, [], [], [], 0

    def _leeren(self):
        if self.text:
            self.aus.append(html.escape(reparieren("".join(self.text)), quote=False))
            self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in self.VERWERFEN:
            self.stumm += 1
        elif tag == "br":
            self._leeren(); self.aus.append("<br>")
        elif tag == "a":
            ziel = dict(attrs).get("xlink:href") or dict(attrs).get("href") or ""
            url = self.links.get(ziel.replace("target:", ""), {}).get("url") if ziel.startswith("target:") else ziel
            url = sichere_url(url)
            self._leeren(); self.offen.append(("a", bool(url)))
            if url:
                self.aus.append(f'<a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">')
        elif tag in self.ERLAUBT or tag in self.KOPF:
            self._leeren(); t = "h4" if tag in self.KOPF else tag
            self.offen.append((tag, True)); self.aus.append(f"<{t}>")

    def handle_endtag(self, tag):
        if tag in self.VERWERFEN:
            self.stumm = max(0, self.stumm - 1); return
        if not any(t == tag for t, _ in self.offen):
            return
        self._leeren()
        while self.offen:
            t, sichtbar = self.offen.pop()
            if sichtbar:
                self.aus.append(f"</{'h4' if t in self.KOPF else t}>")
            if t == tag:
                break

    def handle_data(self, d):
        if not self.stumm:
            self.text.append(re.sub(r"\s+", " ", d))

    def fertig(self):
        self.close(); self._leeren()
        while self.offen:
            self.handle_endtag(self.offen[-1][0])
        return re.sub(r"<(p|li|h4|strong|em)>\s*</\1>", "", "".join(self.aus)).strip()


def sichere_url(u):
    u = (u or "").strip()
    return u if re.match(r"https?://[^\s<>\"']+$", u, re.I) else None


def sauberes_html(roh, links):
    p = Sauber(links); p.feed(roh); return p.fertig()


def klartext(h):
    h = re.sub(r"</(p|li|h4|td|th|tr)>|<br>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", h))).strip()


# ---------- Export lesen ----------
def roh(p):
    if p is None:
        return ""
    t = "".join(x.text or "" for x in p.iter() if x.tag in ("text", "value"))
    return t.replace("<![CDATA[", "").replace("]]>", "").strip()


def xml_lesen(b):
    if b"<!DOCTYPE" in b or b"<!ENTITY" in b:
        raise ET.ParseError("DOCTYPE nicht erlaubt")
    try:
        return ET.fromstring(b)
    except ET.ParseError:       # einzelne verbotene Steuerzeichen entfernen
        return ET.fromstring(re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", b))


def status_aus(kopf):
    k = kopf.lower()
    if not k:
        return "ohne"
    if "verlängerung" in k:
        return "eingeschraenkt"
    if re.search(r"nicht (mehr|merh)|einreichung nicht|ausgelaufen", k):
        return "zu"
    if "derzeit nicht" in k:
        return "pause"
    return "eingeschraenkt"


MONATE = {m: i + 1 for i, m in enumerate("Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split())}


def daten_im_text(t):
    aus = set()
    for d, m, j in re.findall(r"(\d{1,2})\.\s*(\d{1,2}\.|" + "|".join(MONATE) + r")\s*(20\d\d)", t):
        try:
            aus.add(dt.date(int(j), MONATE.get(m) or int(m[:-1]), int(d)).isoformat())
        except ValueError:
            pass
    return sorted(aus)


def export_lesen(pfad):
    links, kontakte, adressen, dokumente, fehler = {}, {}, {}, [], 0
    try:
        z = zipfile.ZipFile(pfad)
    except zipfile.BadZipFile as e:
        raise AbrufFehler("Die geladene Datei ist kein gültiges ZIP.") from e
    with z:
        infos = z.infolist()
        if sum(i.file_size for i in infos) > MAX_ENTPACKT:
            raise AbrufFehler("Der Export ist unerwartet groß.")
        for i in infos:
            if not i.filename.endswith(".xml"):
                continue
            try:
                r = xml_lesen(z.read(i))
            except ET.ParseError:
                fehler += 1; continue
            except zipfile.BadZipFile as e:
                raise AbrufFehler("Der Export ist beschädigt.") from e
            pf = f'{r.get("path")}/{r.get("name")}'
            P = {p.get("name", "")[4:]: p for p in r.findall("property")}
            typ = r.get("type")
            if typ == "gsb:ExternalLink":
                links[pf] = {"titel": klartext(sauberes_html(roh(P.get("title")), {})).replace(" (externer Link)", ""), "url": sichere_url(roh(P.get("url")))}
            elif typ == "gsb:ContactData":
                kontakte[pf] = P
            elif typ == "gsb:Address":
                adressen[pf] = P
            elif typ == "gsb:ServiceOffer" and pf.startswith(ORDNER):
                dokumente.append((pf, P))
    if fehler > max(20, len(infos) * 0.01):
        raise AbrufFehler(f"{fehler} Dateien im Export sind nicht lesbar.")
    return links, kontakte, adressen, dokumente, fehler


def ziele(p):
    return [a.get(HREF, "").replace("target:", "") for a in p.iter("link")] if p is not None else []


def kontakt_bauen(pf, kontakte, adressen, links):
    P = kontakte.get(pf)
    if P is None:
        return None
    k = {"name": klartext(sauberes_html(roh(P.get("title")), {})), "mail": roh(P.get("email")), "tel": roh(P.get("phone"))}
    k["web"] = next((links[x]["url"] for x in ziele(P.get("website")) if x in links and links[x]["url"]), None)
    A = next((adressen[x] for x in ziele(P.get("cl2Addresses")) if x in adressen), None)
    if A is not None:
        k["adresse"] = ", ".join(x for x in (f'{roh(A.get("road"))} {roh(A.get("houseId"))}'.strip(),
                                             f'{roh(A.get("zipCode"))} {roh(A.get("city"))}'.strip()) if x)
    return {a: b for a, b in k.items() if b}


# Wer darf? Name der Phase -> Altersangaben der Quelle, die dazu passen
PHASEN = {"vor": {"kleiner_als_eins"}, "neu": {"kleiner_als_eins"}, "jung": {"01", "02"},
          "alt": {f"{i:02}" for i in range(3, 21)} | {"groesser_als_zwanzig"}}


def phasen(ziel, alter):
    """Ordnet ein Programm Gründungsphasen zu. Wert: 2 = Quelle nennt die Phase, 1 = Alter laut Quelle egal, 0 = Alter nicht angegeben."""
    jahre, firma, gruender = alter - {"nicht_relevant"}, "unternehmen" in ziel, "existenzgruenderin" in ziel
    aus = {}
    for name, passend in PHASEN.items():
        if jahre:
            if jahre & passend and (gruender if name == "vor" else firma or gruender):
                aus[name] = 2
        elif gruender and name in ("vor", "neu"):
            aus[name] = 2
        elif firma and name != "vor":
            aus[name] = 1 if alter else 0
    return aus


# Wer stellt den Antrag? Die Quelle hat dafür kein Feld, deshalb feste Textregeln. Jeder Treffer behält seinen Satz als Beleg.
_ANTRAG = r"(?:\w*[Aa]ntr[aä]g(?:e|s|es|en)?|Antragstellung|Antragsunterlagen|\w*[Ss]kizzen?|Projektvorschl[aä]ge?|Bewerbung(?:en)?|Förderung|Zuschuss|\w*[Dd]arlehen|\w*[Kk]redit|Bürgschaft|Unterlagen|Beteiligung\w*)"
_BANK = r"(?:Hausbank(?:en)?|Kreditinstitut\w*|Geschäftsbank\w*|Finanzierungsinstitut\w*|Kreditgeber\w*|Finanzierungspartner\w*|Bank Ihrer Wahl)"
_KAMMER = r"(?:Handwerkskammer\w*|Industrie- und Handelskammer\w*|Ingenieurkammer\w*|Kammer|IHK|HWK|Leitstelle\w*)"
_KOORD = r"(?:\w*[Kk]oordinator(?:in|en)?|Verbundkoordination|Konsortialführ\w*|Lead ?[Pp]artner\w*)"
_SIE = r"(?:[Ss]tellen|[Rr]eichen|[Rr]ichten|[Ss]enden|[Bb]eantragen|[Ll]egen) Sie\b"
_VERB = r"(?:zu stellen|zu richten|zu beantragen|einzureichen|vorzulegen|gestellt|eingereicht|gerichtet|beantragt|stellen|einreichen|beantragen)"
WEGE = {
    "hausbank": [_SIE + r".{0,170}\b(?:bei|über|an)\b (?:[\w/-]+ ){0,4}" + _BANK,
                 r"[Aa]ntr[aä]g\w*.{0,60}\b(?:ist|sind|wird|werden|erfolgt|kann|können|müssen)\b.{0,80}\b(?:bei|über|durch|von)\b (?:[\w/-]+ ){0,3}" + _BANK,
                 _BANK + r" (?:stellt|beantragt|leitet|reicht)\b.{0,80}[Aa]ntr[aä]g", r"nicht direkt, sondern .{0,40}über .{0,30}" + _BANK],
    "kammer": [_SIE + r".{0,150}\b(?:bei|über|an)\b (?:\w+ ){0,3}" + _KAMMER + r"\b",
               _ANTRAG + r".{0,60}\b(?:ist|sind|wird|werden)\b.{0,80}\b(?:bei|über|an)\b (?:\w+ ){0,3}" + _KAMMER + r"\b"],
    "koordinator": [_KOORD + r".{0,200}\b(?:reicht|reichen|legt|legen|vorzulegen|einzureichen|einreichen)\b", r"[Ss]kizze.{0,80}(?:durch|von) (?:\w+ ){0,3}" + _KOORD],
    "selbst": [_SIE + r".{0,220}?" + _ANTRAG, _ANTRAG + r" (?:\w+ ){0,6}" + _SIE, r"Sie (?:können|müssen) .{0,120}" + _ANTRAG + r".{0,120}" + _VERB,
               r"[Aa]ntr[aä]ge?\b.{0,60}\b(?:ist|sind|können|kann|müssen|muss)\b.{0,160}\b(?:bei|an|beim|über)\b.{0,160}" + _VERB],
}
_WEGE = {k: [re.compile(r) for r in v] for k, v in WEGE.items()}


def antragswege(h):
    """Antragsweg -> Belegsatz. Kurze, redaktionelle Texte zählen vor dem langen Richtlinientext."""
    aus = {}
    for stufe in (("procMethod", "procInfluence", "summary"), ("regulatoryFWork", "bodyText")):
        for feld in stufe:
            t = klartext(re.sub(r"</(?:p|li|h4|td|th)>|<br>", " ¶ ", h[feld]))
            for satz in re.split(r"\s*¶\s*|(?<=[a-zäöüß)“]{2})[.!?]\s+(?=[A-ZÄÖÜ„])", t):
                if not re.search(r"[Aa]ntr[aä]g|[Kk]izze|reichen|richten|stellen|" + _BANK, satz) or re.search(r"\bkönnen .{0,60}\bnicht beantrag|\bnicht über ein", satz):
                    continue
                treffer = [k for k, rs in _WEGE.items() if any(r.search(satz) for r in rs)]
                # Bank oder Kammer im selben Satz: nur dann auch "selbst", wenn der direkte Weg genannt ist
                if {"hausbank", "kammer", "koordinator"} & set(treffer) and "selbst" in treffer and not re.search(r"\b(?:direkt|unmittelbar)\b", satz):
                    treffer.remove("selbst")
                if "hausbank" in treffer and re.search(r"\boder (?:auch )?(?:direkt|unmittelbar)\b", satz) and "selbst" not in treffer:
                    treffer.append("selbst")
                for k in treffer:
                    aus.setdefault(k, satz.strip()[:400])
        if aus:
            break
    return aus


# ---------- Berater: Kosten und Zulassung ----------
_BER = r"\b(?:(?!Förder|Steuer|Studien|Berufs|Rechts|Schuldner|Fördermittel|Rückkehr|Sozial|Verbraucher)\w*[Bb]eratung(?:en|sleistung(?:en)?|sdienst(?:e|en|leistung(?:en)?)?|skosten|sausgaben|shonorar\w*|stag\w*|smaßnahme\w*|smodul\w*)?|Berater(?:honorar\w*|kosten|leistung\w*)|\w*[Cc]oaching(?:s|leistung(?:en)?|maßnahme\w*)?)\b"
_NICHT_BER = re.compile(r"(?i)beratungsgespräch|beratungsstelle|beratungsnetz|beratungsangebot|kostenfrei|kostenlos|unentgeltlich|beraten lassen|wenden Sie sich|wenden sich|flüchtl|integration|vulnerab|antidiskrimin|opfer|schüler|ratsuchend|ehrenamt|verbraucher|vor (?:der )?Antragstellung|persönliche Beratung|KMU-Beihilfe|Beratungsdienste gemäß|lotsendienst|nach Beratung|Beratung durch die|obliegt|voraussetzung für die förderung|^\W*ob |doppelfinanzierung|medizin|rückkehr|supervision|behandlung|ministerium vorgelegt|mit der aufgabe|für familien|langzeitarbeits|deren haupttätigkeit|in Rechtssachen|überschreiten|sofern keine|ausgenommen sind|öffentliche verwaltungen erbracht|NACE|Schulungsträger|frauenbeauftragte")
# Bloßes Wort "Beratung" reicht nicht: Es muss um bezahlte Beratung für den Geförderten gehen
_BEZAHLT = re.compile(r"(?i)extern|dritter|inanspruchnahme|honorar|(?:unternehmens|gründungs|betriebs|energie|innovations|transformations|potenzial|wirtschafts|organisations)beratung|beratungs(?:leistung|kosten|ausgabe|dienst|gutschein|tag|modul)|berater(?:kosten|honorar|leistung)|coaching|architekt|beratungen|durch \w*berater")
_POS = re.compile(r"(?i)\b(?:gefördert (?:werden|wird)|fördert|förderfähig|zuwendungsfähig|unterstützt|bezuschusst|förderung (?:für|von|der)|gegenstand der förderung|zuschuss (?:für|zu)|erhalten .{0,40}(?:für|zu))")
_NEG = re.compile(r"(?i)\bnicht (?:\w+ ){0,3}(?:gefördert|förderfähig|zuwendungsfähig|bezuschusst|förderungsfähig|berücksichtig)|(?:nicht|kein\w*) (?:\w+ ){0,3}gegenstand|von der förderung ausgeschlossen|ausgeschlossen (?:ist|sind|von)|keine (?:förderung|zuwendung)|nicht[- ](?:zuwendungsfähig|förderfähig)")
_FACH = r"(?:(?!Steuer|Rechts|Anlage|Studien)\w*[Bb]erater(?:in|innen|n|s)?\b|\w*[Bb]eratungs(?:unternehmen|kr[aä]ft\w*|anbieter\w*|person\w*|büro\w*|stelle\w*)|\w*[Cc]oach(?:es|s|in|innen)?\b|(?:\w*[Ee]nergie\w*-)?\w*[Ee]xpert(?:e|en|in|innen)\b|[Ss]achverständige\w*)"
_ZU = r"(?:zertifiziert\w*|akkreditiert\w*|zugelassen\w*|gelistet\w*|autorisiert\w*|(?<!allgemein )anerkannt(?:e|en|er)?\b(?! werden| wird| Veröff)|registriert\w*|[Ee]xpertenliste|Beraterbörse|Beraterpool|Beraterliste|Zertifikat\w*|Zulassung|Akkreditierung)"
_QU = r"(?:qualifiziert\w*|Qualifikation\w*|Qualifizierung\w*|Berufserfahrung|beruflich\w* Erfahrung\w*|fachlich geeignet\w*|Sachkunde|Fachkunde)"
_PFLICHT = r"(?:müssen|muss|dürfen nur|darf nur|ist (?:durch|von)|sind (?:durch|von)|durch|von|nur|ausschließlich|einzubinden|voraus|verfügen|nachweisen|nachzuweisen)"
_NICHT_FACH = re.compile(r"(?i)jury|gremium|beirat|ihm gehören|weltweit|wirtschaftsprüf|steuerberater|wissenschaftliche exper|versicherungsunternehmen|unabhängige exper|schäden|gutachterausschuss|filmf|zur beratung hinzu|bewertung der (?:anträge|skizze|vorschläge)|kommission|integrationsberat|flüchtl|objektzustand|grundstück|bautenstand|empfohlen|gutachterlichen stellungnahme|oder durch den antragsteller|wertsteigerung|langzeit|rezertifi")
_BER_RE, _FACH_RE, _ZU_RE, _QU_RE, _PF_RE = (re.compile(x) for x in (_BER, _FACH, _ZU, _QU, _PFLICHT))


_datei = Path(__file__).resolve().parent / "redaktion" / "berater.json"
BERATER_GEPRUEFT = json.loads(_datei.read_text("utf-8"))["programme"] if _datei.exists() else {}
BERATER_WORT = re.compile(r"erat|oach|xpert|achverst")


def _ausschnitt(satz, stelle, breite=380):
    """Kürzt lange Sätze rund um die Fundstelle, an Wortgrenzen."""
    satz = satz.strip()
    if len(satz) <= breite:
        return satz
    a = max(0, min(stelle - breite // 2, len(satz) - breite))
    x = satz[a:a + breite]
    return ("… " + x.split(" ", 1)[1] if a else x).rsplit(" ", 1)[0] + (" …" if a + breite < len(satz) else "")


def _saetze(html_text):
    """Sätze und Listenpunkte; Listenpunkte bekommen ihren Einleitungssatz ("Nicht gefördert werden:") mit."""
    x = re.sub(r"<li[^>]*>", " ¶ • ", html_text)
    t, kopf = klartext(re.sub(r"</(?:p|li|ul|ol|h4|td|th|tr)>|<br>", " ¶ ", x)), ""
    teile = [x for x in re.split(r"\s*¶\s*", t) if x.strip(" •")]
    ist_punkt = [bool(re.match(r"(?:•|[-–]|[a-z]{1,2}\)|\d{1,2}\.? |\(\d+\))\s*", x)) for x in teile]
    for nr, teil in enumerate(teile):
        punkt = ist_punkt[nr]
        if re.search(r"(?::|,|\bdie|\bsind|\bfür)$", teil) and BERATER_WORT.search(teil[-300:]):       # Einleitung einer Liste: Punkte anhängen
            n = nr + 1
            while n < len(teile) and ist_punkt[n] and len(teil) < 700:
                teil += " " + teile[n].strip(" •-–")
                n += 1
        for satz in re.split(r"(?<=[a-zäöüß)“]{2})[.!?;]\s+(?=[A-ZÄÖÜ„])", teil):
            satz = satz.strip(" •")
            if not satz:
                continue
            if not BERATER_WORT.search(satz):                 # schnell weiter, nur Einleitungssatz merken
                kopf = satz[-160:] if satz.endswith(":") else kopf if punkt else ""
                continue
            yield (kopf if punkt else ""), satz
            if satz.endswith(":"):
                kopf = satz[-160:]
            elif not punkt:
                kopf = ""


def berater(h):
    """{"kosten": "ja"|"teils"|"nein"|"", "kostensatz", "neinsatz", "zulassung": "ja"|"quali"|"", "zulassungssatz"}, je mit Beleg."""
    ja = nein = zu = qu = ""
    for feld in ("title", "summary", "procMethod", "regulatoryFWork", "bodyText"):
        if feld == "title" or not re.search(r"(?i)berat|coach|expert|sachverst", h[feld]):
            continue
        for kopf, satz in _saetze(h[feld]):
            m = _BER_RE.search(satz)
            if m and not _NICHT_BER.search(satz) and _BEZAHLT.search(kopf + satz) and (not ja or not nein):
                nah = satz[max(0, m.start() - 260):m.end() + 160]
                voll = (kopf + " " + satz).strip()
                if _NEG.search(nah) or _NEG.search(kopf):
                    nein = nein or len(voll) > 50 and _ausschnitt(voll, len(voll) - len(satz) + m.start())
                elif _POS.search(nah) or _POS.search(kopf):
                    ja = ja or _ausschnitt(voll, len(voll) - len(satz) + m.start())
            if (not zu) and not _NICHT_FACH.search(satz):
                for f in _FACH_RE.finditer(satz):
                    nah = satz[max(0, f.start() - 110):f.end() + 130]
                    if _PF_RE.search(nah) and _ZU_RE.search(nah):
                        zu = _ausschnitt(satz, f.start())
                        break
                    if not qu and _PF_RE.search(nah) and _QU_RE.search(nah) and "xpert" not in f[0]:
                        qu = _ausschnitt(satz, f.start())
    return {"kosten": "teils" if ja and nein else "ja" if ja else "nein" if nein else "", "kostensatz": ja, "neinsatz": nein or "",
            "zulassung": "ja" if zu else "quali" if qu else "", "zulassungssatz": zu or qu}


def kern(h):
    """Ohne Kurzbeschreibung: Text ab der Überschrift nehmen, die den Inhalt nennt, statt der Rechtsgrundlage."""
    m = re.search(r"<h4>[^<]*(?:Ziel und Gegenstand|Gegenstand der Förderung|Förderziel|Zuwendungszweck)[^<]*</h4>(.+)", h, re.S)
    return klartext(m[1]) if m and len(klartext(m[1])) > 40 else klartext(h)


def programm_bauen(pf, P, links, kontakte, adressen):
    kat = {}
    for n in ("cl2Processes", "cl2Satisfaction"):
        for x in ziele(P.get(n)):
            m = re.search(r"/Categories/FDB/([^/]+)/(?:.*/)?([^/]+)$", x)
            if m:
                kat.setdefault(m[1], set()).add(m[2])
    werte = lambda name, tab: [v for k, v in tab.items() if k in kat.get(name, ())]
    zg = werte("Foerderberechtigte", ZIELGRUPPEN)
    h = {n: sauberes_html(roh(P.get(n)), links) for n in TEXTFELDER}
    h = {n: x if re.search(r"\w", klartext(x)) else "" for n, x in h.items()}     # Felder nur mit "." o. ä. sind leer
    t = {n: klartext(h[n]) for n in TEXTFELDER}
    ordner = pf[len(ORDNER):].split("/")[0]
    geber = werte("Foerdergeber", GEBER) or [{"Bund": "Bund", "Land": "Land", "EU": "EU"}.get(ordner, "Sonstige")]
    ext = [links[x] for x in dict.fromkeys(ziele(P.get("cl2CustServices"))) if x in links and links[x]["url"]]
    kon = [k for k in (kontakt_bauen(x, kontakte, adressen, links) for x in dict.fromkeys(ziele(P.get("cl2Contacts")))) if k]
    wege = antragswege(h)
    kennung = hashlib.sha1(pf.encode()).hexdigest()[:12]
    rat = {**berater(h), **BERATER_GEPRUEFT.get(kennung, {})}       # von Hand geprüfte Angaben gehen vor
    # Prüfsummen auf Rohdaten: Änderungen an diesem Programm erzeugen so keine falschen "geändert"-Meldungen
    H = lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]
    summen = {TEXTFELDER[n]: H(roh(P.get(n))) for n in TEXTFELDER}
    summen["Kategorien"] = H(json.dumps({k: sorted(v) for k, v in sorted(kat.items())}))
    summen["Links"] = H(json.dumps(sorted(x["url"] for x in ext)))
    summen["Kontakt"] = H(json.dumps(sorted(json.dumps(k, sort_keys=True) for k in kon)))
    frist = " ".join(x for x in (t["procInfluence"],) if x)
    kurz = t["teaserText"] or t["summary"] or kern(h["bodyText"])
    if not t["teaserText"] and not t["summary"] and re.match(r"(Rechtsgrundlage|Richtlinie|Bekanntmachung)", kurz):
        kurz = "Die Förderdatenbank liefert hier keine Beschreibung. Einzelheiten stehen in der verlinkten Richtlinie."
    return {
        "id": kennung,
        "titel": t["title"] or pf.rsplit("/", 1)[1], "kurz": kurz[:320].rsplit(" ", 1)[0] + " …" if len(kurz) > 320 else kurz,
        "gebiet": list(dict.fromkeys(werte("Foerdergebiet", GEBIETE))), "ziel": zg, "thema": werte("Foerderbereich", THEMEN),
        "art": werte("Foerderart", ARTEN), "groesse": werte("Unternehmensgroesse", GROESSEN), "geber": geber,
        "weg": list(wege), "beratung": rat["kosten"], "zulassung": rat["zulassung"],
        "phase": phasen(kat.get("Foerderberechtigte", set()), kat.get("Unternehmensalter", set())),
        "status": status_aus(t["header"]), "hinweis": t["header"], "frist": frist[:400], "fristdaten": daten_im_text(frist),
        "datum": roh(P.get("dateOfIssue"))[:10],
        "suche": " ".join((roh(P.get("keywords")), t["teaserText"], t["summary"] or t["bodyText"][:2500], " ".join(k.get("name", "") for k in kon))),
        "detail": {"wege": wege, "berater": rat, "summary": h["summary"], "voraussetzungen": h["regulatoryFWork"], "frist": h["procInfluence"],
                   "verfahren": h["procMethod"], "unterlagen": h["competenceDescr"], "richtlinie": h["bodyText"],
                   "links": ext, "kontakte": kon, "original": "https://www.foerderdatenbank.de" + pf.replace("/BMWI", "", 1) + ".html"},
        "summen": summen,
    }


# ---------- Speicher ----------
def db_oeffnen(basis):
    (basis / "daten").mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(basis / "daten" / "foerder.db")
    db.executescript("""
      CREATE TABLE IF NOT EXISTS programm(id TEXT PRIMARY KEY, zuerst TEXT, geaendert TEXT, entfernt TEXT, summen TEXT, daten TEXT);
      CREATE TABLE IF NOT EXISTS aenderung(nr INTEGER PRIMARY KEY, datum TEXT, id TEXT, titel TEXT, art TEXT, felder TEXT);
      CREATE TABLE IF NOT EXISTS lauf(nr INTEGER PRIMARY KEY, zeit TEXT, ok INTEGER, export INTEGER, passend INTEGER,
        neu INTEGER, geaendert INTEGER, entfernt INTEGER, meldung TEXT);""")
    return db


def uebernehmen(db, programme, export_zahl, heute, zeit):
    alt = {r[0]: r[1:] for r in db.execute("SELECT id, summen, entfernt, daten FROM programm")}
    letzte = db.execute("SELECT export, passend FROM lauf WHERE ok=1 ORDER BY nr DESC LIMIT 1").fetchone()
    if export_zahl < MIN_PROGRAMME:
        raise AbrufFehler(f"Nur {export_zahl} Programme im Export, das ist zu wenig.")
    for jetzt, vorher in zip((export_zahl, len(programme)), letzte or ()):
        if jetzt < vorher * (1 - MAX_SCHWUND):
            raise AbrufFehler(f"Nur noch {jetzt} statt {vorher} Programme. Das sieht nach einem unvollständigen Export aus.")
    erster, z = letzte is None, {"neu": 0, "geändert": 0, "entfernt": 0}

    def merken(id, titel, art, felder=()):
        z[art] += 1
        db.execute("INSERT INTO aenderung(datum,id,titel,art,felder) VALUES(?,?,?,?,?)", (heute, id, titel, art, ", ".join(felder)))
    with db:
        for p in programme:
            summen, d = json.dumps(p["summen"], sort_keys=True), json.dumps({k: v for k, v in p.items() if k != "summen"}, ensure_ascii=False)
            if p["id"] not in alt:
                db.execute("INSERT INTO programm VALUES(?,?,NULL,NULL,?,?)", (p["id"], heute, summen, d))
                if not erster:
                    merken(p["id"], p["titel"], "neu")
                continue
            s_alt, weg, _ = alt[p["id"]]
            db.execute("UPDATE programm SET summen=?, daten=?, entfernt=NULL WHERE id=?", (summen, d, p["id"]))
            if weg:
                merken(p["id"], p["titel"], "neu", ["wieder im Export"])
            elif summen != s_alt:
                a = json.loads(s_alt)
                db.execute("UPDATE programm SET geaendert=? WHERE id=?", (heute, p["id"]))
                merken(p["id"], p["titel"], "geändert", [k for k, v in p["summen"].items() if a.get(k) != v])
        da = {p["id"] for p in programme}
        for id, (_, weg, d) in alt.items():
            if id not in da and not weg:
                db.execute("UPDATE programm SET entfernt=? WHERE id=?", (heute, id))
                merken(id, json.loads(d)["titel"], "entfernt")
        db.execute("INSERT INTO lauf(zeit,ok,export,passend,neu,geaendert,entfernt,meldung) VALUES(?,1,?,?,?,?,?,'')",
                   (zeit, export_zahl, len(programme), z["neu"], z["geändert"], z["entfernt"]))
    return z


def schreiben(pfad, obj):
    neu = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    if pfad.exists() and pfad.read_text("utf-8") == neu:
        return
    tmp = pfad.with_suffix(".tmp"); tmp.write_text(neu, "utf-8"); os.replace(tmp, pfad)


def status_schreiben(db, basis):
    ok = db.execute("SELECT zeit, export, passend, neu, geaendert, entfernt FROM lauf WHERE ok=1 ORDER BY nr DESC LIMIT 1").fetchone()
    letzter = db.execute("SELECT zeit, ok, meldung FROM lauf ORDER BY nr DESC LIMIT 1").fetchone()
    schreiben(basis / "web" / "daten" / "status.json", {
        "erfolg": dict(zip(("zeit", "export", "passend", "neu", "geaendert", "entfernt"), ok)) if ok else None,
        "fehler": {"zeit": letzter[0], "meldung": letzter[2]} if letzter and not letzter[1] else None})


def webdaten(db, basis):
    ziel = basis / "web" / "daten"; (ziel / "p").mkdir(parents=True, exist_ok=True)
    liste, ids = [], set()
    for id, zuerst, geaendert, entfernt, d in db.execute("SELECT id, zuerst, geaendert, entfernt, daten FROM programm"):
        p = json.loads(d); detail = p.pop("detail"); ids.add(id)
        schreiben(ziel / "p" / f"{id}.json", detail)
        if entfernt:
            p["entfernt"] = entfernt
        if geaendert:
            p["geaendert"] = geaendert
        p["zuerst"] = zuerst
        liste.append(p)
    liste.sort(key=lambda p: (p["datum"], p["id"]), reverse=True)
    schreiben(ziel / "liste.json", liste)
    bald = basis / "redaktion" / "kommt-bald.json"       # von Hand recherchiert, siehe README
    schreiben(ziel / "bald.json", json.loads(bald.read_text("utf-8")) if bald.exists() else {"stand": "", "ohne_fund": [], "eintraege": []})
    schreiben(ziel / "aenderungen.json", [dict(zip(("datum", "id", "titel", "art", "felder"), r)) for r in
              db.execute("SELECT datum,id,titel,art,felder FROM aenderung ORDER BY nr DESC LIMIT 1000")])


# ---------- Ablauf ----------
def herunterladen(ziel):
    tmp = ziel.with_suffix(".teil")
    req = urllib.request.Request(EXPORT_URL, headers={"User-Agent": "Mozilla/5.0 (compatible; Foerdermittel-Uebersicht/1.0; taeglicher XML-Export)"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
            menge = 0
            while b := r.read(1 << 16):
                menge += len(b)
                if menge > MAX_DOWNLOAD:
                    raise AbrufFehler("Der Download ist unerwartet groß.")
                f.write(b)
        if not zipfile.is_zipfile(tmp):
            raise AbrufFehler("Die Förderdatenbank hat keine ZIP-Datei geliefert.")
        os.replace(tmp, ziel)
    except OSError as e:
        raise AbrufFehler(f"Download fehlgeschlagen: {e}") from e
    finally:
        tmp.unlink(missing_ok=True)


def lauf(basis=BASIS, datei=None, heute=None):
    basis = Path(basis); heute = heute or dt.date.today().isoformat(); zeit = dt.datetime.now().isoformat(timespec="seconds")
    (basis / "web" / "daten").mkdir(parents=True, exist_ok=True); db = db_oeffnen(basis)
    with open(basis / "daten" / "sperre", "w") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        try:
            if datei is None:
                ordner = basis / "daten" / "exporte"; ordner.mkdir(exist_ok=True)
                datei = ordner / f"{heute}.zip"; herunterladen(datei)
                for alt in sorted(ordner.glob("????-??-??.zip"))[:-EXPORTE_BEHALTEN]:
                    alt.unlink()
            links, kontakte, adressen, dokumente, fehler = export_lesen(datei)
            alle = [programm_bauen(pf, P, links, kontakte, adressen) for pf, P in dokumente]
            passend = [p for p in alle if p["ziel"]]
            z = uebernehmen(db, passend, len(alle), heute, zeit)
            webdaten(db, basis)
            print(f"OK: {len(alle)} Programme im Export, {len(passend)} passend, {z['neu']} neu, {z['geändert']} geändert, "
                  f"{z['entfernt']} entfernt, {fehler} unlesbare Dateien")
            return True
        except Exception as e:
            meldung = str(e) if isinstance(e, AbrufFehler) else f"Unerwarteter Fehler: {type(e).__name__}: {e}"
            if not (basis / "web" / "daten" / "liste.json").exists() and db.execute("SELECT 1 FROM programm LIMIT 1").fetchone():
                webdaten(db, basis)      # online startet jeder Lauf leer: letzten guten Stand wiederherstellen
            with db:
                db.execute("INSERT INTO lauf(zeit,ok,meldung) VALUES(?,0,?)", (zeit, meldung))
            print("FEHLER:", meldung, file=sys.stderr)
            return False
        finally:
            status_schreiben(db, basis); db.close()


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--datei", type=Path)
    sys.exit(0 if lauf(datei=a.parse_args().datei) else 1)
