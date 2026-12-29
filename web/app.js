"use strict";
const $ = id => document.getElementById(id);
const PRO_SEITE = 30, LEER = { stufe: "", wer: "", weg: "", beratung: "", zulassung: "", q: "", gebiet: "", bundesweit: "1", thema: "", art: "", geber: "", frist: "", geschlossen: "", sortieren: "passend", ansicht: "liste" };
const WER = {
  "": ["Alle"],
  vor: ["Noch nicht gegründet", "Programme, die laut Quelle für Existenzgründer sind. Oft muss der Antrag vor der Gründung gestellt werden, bitte in den Voraussetzungen prüfen."],
  neu: ["Neu gegründet (unter 1 Jahr)", "Oben stehen Programme speziell für Gründer und junge Firmen, danach Programme für Unternehmen jeden Alters."],
  jung: ["1–2 Jahre am Markt", "Oben stehen Programme, die dieses Alter nennen, danach Programme für Unternehmen jeden Alters."],
  alt: ["3 Jahre und länger", "Oben stehen Programme, die dieses Alter nennen, danach Programme für Unternehmen jeden Alters."],
  privat: ["Privatpersonen"],
};
const WEG = {
  selbst: "Selbst, direkt bei der Förderstelle", hausbank: "Über die Hausbank", kammer: "Über Kammer oder Leitstelle",
  koordinator: "Projektkoordinator bei Verbundprojekten", ohne: "Nicht angegeben",
};
const BERATUNG = { ja: "Ja", teils: "Ja, teilweise", nein: "Nein", ohne: "Nicht angegeben" };
const ZULASSUNG = { ja: "Zulassung nötig", quali: "Qualifikation nötig", ohne: "Nicht angegeben" };
const beraterZeile = p => `Beratungskosten bezahlt: ${BERATUNG[p.beratung || "ohne"].toLowerCase()} · Berater: ${p.zulassung ? ZULASSUNG[p.zulassung] : "Zulassung nicht angegeben"}`;
const ALTER = { 2: "Passt laut Quelle zu deiner Phase", 1: "Alter der Firma egal", 0: "Alter nicht angegeben, bitte prüfen" };
const STUFEN = { bestaetigt: ["Bestätigt", "steht fest"], angekuendigt: ["Angekündigt", "geplant, kann sich ändern"], moeglich: ["Möglich", "noch unsicher"] };
let bald = { eintraege: [], ohne_fund: [] };
let programme = [], aenderungen = [], f = { ...LEER }, sichtbar = PRO_SEITE, treffer = [], stempel = "";

const tag = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const inTagen = n => { const d = new Date(); d.setDate(d.getDate() + n); return tag(d); };
const datum = s => s ? s.slice(0, 10).split("-").reverse().join(".") : "";
const falten = s => s.toLowerCase().replaceAll("ß", "ss").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const el = (name, attr = {}, ...kinder) => {
  const e = document.createElement(name);
  for (const [k, v] of Object.entries(attr)) if (v != null) k === "class" ? e.className = v : e.setAttribute(k, v);
  e.append(...kinder.filter(k => k != null)); return e;
};
const naechste = p => p.fristdaten.find(d => d >= tag(new Date()));
const gesperrt = p => p.status === "zu" || p.status === "pause";

function passt(p, x, woerter) {
  if (p.entfernt || (!x.geschlossen && gesperrt(p))) return false;
  if (x.wer === "privat" ? !p.ziel.includes("Privatpersonen") : x.wer && !(x.wer in p.phase)) return false;
  if (x.weg && !(x.weg === "ohne" ? !p.weg.length : p.weg.includes(x.weg))) return false;
  if (x.beratung && !(x.beratung === "ja" ? ["ja", "teils"].includes(p.beratung) : (p.beratung || "ohne") === x.beratung)) return false;
  if (x.zulassung && (p.zulassung || "ohne") !== x.zulassung) return false;
  if (x.gebiet && !p.gebiet.includes(x.gebiet) && !(x.bundesweit && p.gebiet.includes("Bundesweit"))) return false;
  if (x.thema && !p.thema.includes(x.thema)) return false;
  if (x.art && !p.art.includes(x.art)) return false;
  if (x.geber && !p.geber.includes(x.geber)) return false;
  if (x.frist) { const n = naechste(p); if (!n || n > inTagen(+x.frist)) return false; }
  return woerter.every(w => p._s.includes(w));
}
function suchen() {
  const w = falten(f.q).split(/\s+/).filter(Boolean);
  const punkte = p => w.reduce((s, x) => s + p._t.includes(x), 0);
  const nach = {
    neu: (a, b) => b.datum.localeCompare(a.datum),
    frist: (a, b) => (naechste(a) || "9").localeCompare(naechste(b) || "9"),
    likes: (a, b) => Likes.zahl(b.id) - Likes.zahl(a.id) || b.datum.localeCompare(a.datum),
    name: (a, b) => a.titel.localeCompare(b.titel, "de"),
    passend: (a, b) => (b.phase[f.wer] ?? 0) - (a.phase[f.wer] ?? 0) || b.datum.localeCompare(a.datum),
  }[f.sortieren] || (() => 0);
  treffer = programme.filter(p => passt(p, f, w));
  treffer.sort((a, b) => (f.sortieren === "passend" && w.length ? punkte(b) - punkte(a) : 0) || nach(a, b));
}
function marken(p) {
  const text = { zu: "Kein Antrag mehr möglich", pause: "Derzeit kein Antrag möglich", eingeschraenkt: p.hinweis }[p.status];
  return text ? el("span", { class: "marke stopp" }, text) : null;
}
function eintrag(p) {
  const n = naechste(p);
  return el("li", {},
    el("h2", {}, el("a", { href: "#p=" + p.id }, p.titel)),
    el("p", { class: "zeile" }, marken(p), [p.gebiet.join(", "), p.art.join(", "), p.ziel.join(", ")].filter(Boolean).join(" · ")),
    f.wer in p.phase ? el("p", { class: "zeile" }, el("span", { class: "marke" + (p.phase[f.wer] ? "" : " stopp") }, ALTER[p.phase[f.wer]])) : null,
    el("p", { class: "zeile" }, "Antrag: " + (p.weg.length ? p.weg.map(w => WEG[w]).join(" oder ") : "in der Quelle nicht angegeben")),
    el("p", { class: "zeile" }, beraterZeile(p)),
    el("p", {}, p.kurz),
    Likes.knopf(p.id),
    n ? el("p", { class: "frist" }, el("span", { class: "marke" }, "Datum im Fristtext: " + datum(n)), p.frist.length > 220 ? p.frist.slice(0, 220) + " …" : p.frist) : null);
}
function zeichnen() {
  document.querySelectorAll("[data-ansicht]").forEach(b => b.dataset.ansicht === f.ansicht ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  $("ansicht-liste").hidden = f.ansicht !== "liste"; $("ansicht-aenderungen").hidden = f.ansicht !== "aenderungen"; $("ansicht-bald").hidden = f.ansicht !== "bald";
  baldZeichnen();
  document.querySelectorAll("#zielgruppen button").forEach(b => b.setAttribute("aria-pressed", b.value === f.wer));
  $("wer-hinweis").textContent = WER[f.wer]?.[1] || ""; $("wer-hinweis").hidden = !WER[f.wer]?.[1];
  for (const k of ["q", "weg", "beratung", "zulassung", "gebiet", "thema", "art", "geber", "frist", "sortieren"]) if ($(k).value !== f[k]) $(k).value = f[k];
  for (const k of ["bundesweit", "geschlossen"]) $(k).checked = !!f[k];
  $("bundesweit").disabled = !f.gebiet || f.gebiet === "Bundesweit";
  suchen();
  $("anzahl").textContent = treffer.length === 1 ? "1 Förderung" : treffer.length.toLocaleString("de") + " Förderungen";
  $("liste").replaceChildren(...(treffer.length ? treffer.slice(0, sichtbar).map(eintrag) : [el("li", { class: "leer" }, "Keine Förderung gefunden. Nimm einen Filter weg oder suche mit einem anderen Wort.")]));
  $("mehr").hidden = treffer.length <= sichtbar;
}
const naechsterTermin = b => b.termine.find(t => t >= tag(new Date()));
const vorbei = b => b.termine.length > 0 && !naechsterTermin(b);
function baldZeichnen() {
  document.querySelectorAll("#stufen button").forEach(b => b.setAttribute("aria-pressed", b.value === f.stufe));
  $("bald-wer").value = f.wer; $("bald-gebiet").value = f.gebiet;
  const l = bald.eintraege.filter(b => (!f.stufe || b.stufe === f.stufe) && (!f.wer || b.fuer.includes(f.wer)) && (!f.gebiet || [f.gebiet, "Bundesweit", "EU"].includes(b.gebiet)));
  const rang = b => vorbei(b) ? "9" : naechsterTermin(b) || "8" + Object.keys(STUFEN).indexOf(b.stufe);
  l.sort((a, b) => rang(a).localeCompare(rang(b)));
  $("bald-anzahl").textContent = l.length === 1 ? "1 Eintrag" : l.length + " Einträge";
  $("bald-liste").replaceChildren(...(l.length ? l.map(b => el("li", {},
    el("h2", {}, b.titel),
    el("p", { class: "zeile" }, el("span", { class: "marke stufe-" + b.stufe }, STUFEN[b.stufe][0]), [b.art, b.gebiet, b.fuer.map(w => WER[w][0]).join(", ")].join(" · ")),
    el("p", { class: "termin" }, vorbei(b) ? el("span", { class: "marke stopp" }, "Termin vorbei, bitte Quelle prüfen") : null, b.wann),
    el("p", {}, b.kurz),
    b.betrag ? el("p", {}, el("strong", {}, "Höhe: "), b.betrag) : null,
    el("p", {}, el("strong", {}, "Wichtig: "), b.achtung),
    el("p", {}, el("strong", {}, "Beratungskosten bezahlt? "), BERATUNG[b.beratung || "ohne"] + ". " + b.beratung_text),
    el("p", {}, el("strong", {}, "Berater mit Zulassung? "), ZULASSUNG[b.zulassung || "ohne"] + ". " + b.zulassung_text),
    el("p", { class: "zeile" }, "Quelle: ", ...b.quellen.flatMap((q, i) => [i ? ", " : "", el("a", { href: q.url, target: "_blank", rel: "noopener noreferrer" }, q.titel), q.amtlich ? "" : " (nicht amtlich)"])),
    Likes.knopf(b.id))) : [el("li", { class: "leer" }, "Dazu gibt es keinen Eintrag. Nimm einen Filter weg.")]));
  const fehlt = f.gebiet && bald.ohne_fund.includes(f.gebiet) ? ` Für ${f.gebiet} selbst wurde nichts Belegtes gefunden, hier stehen nur Bund und EU.` : "";
  $("bald-stand").textContent = bald.stand ? `Von Hand recherchiert am ${datum(bald.stand)}, wird nicht automatisch aktualisiert.${fehlt} Keine Gewähr, dass alles vollständig ist.` : "";
}
function zahlen() {
  const offen = programme.filter(p => !p.entfernt && !gesperrt(p)), grenze = inTagen(-7);
  const nah = offen.filter(p => naechste(p) && naechste(p) <= inTagen(30)).length;
  const zaehl = art => new Set(aenderungen.filter(a => a.art === art && a.datum >= grenze).map(a => a.id)).size;
  const kachel = (n, text, x) => { const b = el("button", { type: "button" }, el("strong", {}, n.toLocaleString("de")), el("span", {}, text)); b.onclick = () => setzen({ ...LEER, ...x }); return b; };
  $("zahlen").replaceChildren(
    kachel(offen.length, "Programme ohne Antragsstopp", {}),
    kachel(nah, "mit Datum in den nächsten 30 Tagen", { frist: "30", sortieren: "frist" }),
    kachel(bald.eintraege.filter(b => !vorbei(b)).length, "kommt bald", { ansicht: "bald" }),
    kachel(zaehl("neu"), "neu in den letzten 7 Tagen", { ansicht: "aenderungen" }),
    kachel(zaehl("geändert"), "geändert in den letzten 7 Tagen", { ansicht: "aenderungen" }));
}
function aenderungenZeichnen() {
  const da = new Map(programme.map(p => [p.id, p]));
  $("aenderungen").replaceChildren(...(aenderungen.length ? aenderungen.slice(0, 300).map(a => el("li", {},
    el("h2", {}, da.has(a.id) ? el("a", { href: "#p=" + a.id }, a.titel) : a.titel),
    el("p", { class: "zeile" }, el("span", { class: "marke" + (a.art === "entfernt" ? " stopp" : "") }, a.art), datum(a.datum) + (a.felder ? " · " + a.felder : ""))))
    : [el("li", { class: "leer" }, "Noch keine Änderungen. Der heutige Stand ist die Grundlage, ab dem nächsten Abruf erscheinen hier neue, geänderte und entfernte Programme.")]));
}
async function detail(id) {
  const p = programme.find(x => x.id === id); if (!p) return zu();
  const kopf = el("div", { class: "d-leiste" }, el("span", { class: "zeile" }, p.geber.join(", ")), el("button", { type: "button" }, "Schließen"));
  kopf.lastChild.onclick = zu;
  const inhalt = $("detail-inhalt"), titel = el("h2", { id: "d-titel" }, p.titel);
  inhalt.replaceChildren(kopf, titel, el("p", {}, "Wird geladen …"));
  if (!$("detail").open) $("detail").showModal();
  $("detail").scrollTop = 0;
  let d;
  try { d = await Zugang.json("p/" + id); }
  catch { inhalt.lastChild.textContent = "Die Einzelheiten konnten nicht geladen werden. Bitte später noch einmal versuchen."; return; }
  if (new URLSearchParams(location.hash.slice(1)).get("p") !== id) return;
  const fakten = el("dl", { class: "fakten" });
  for (const [k, v] of [["Für wen", p.ziel.join(", ")], ["Gebiet", p.gebiet.join(", ")], ["Förderart", p.art.join(", ")], ["Thema", p.thema.join(", ")],
    ["Unternehmensgröße", p.groesse.join(", ")], ["Datum laut Quelle", datum(p.datum)], ["Geändert", datum(p.geaendert)], ["Nicht mehr im Export", datum(p.entfernt)]])
    if (v) fakten.append(el("dt", {}, k), el("dd", {}, v));
  // Der HTML-Text wurde beim Abruf auf erlaubte Formatierung reduziert (Klasse Sauber in abruf.py).
  const text = h => { const t = el("div", { class: "text" }); t.innerHTML = h; return t; };
  const wege = Object.entries(d.wege).map(([k, satz]) => el("li", {}, el("strong", {}, WEG[k]), el("br"), "„" + satz + "“"));
  const r = d.berater, zitat = s => r.quelle ? s : "„" + s + "“";
  const rat = [el("h3", {}, "Berater"),
    el("p", {}, el("strong", {}, "Werden Beratungskosten bezahlt? "), BERATUNG[r.kosten || "ohne"] + "."),
    r.kostensatz ? el("p", {}, "Bezahlt wird: " + zitat(r.kostensatz)) : null, r.neinsatz ? el("p", {}, "Nicht bezahlt wird: " + zitat(r.neinsatz)) : null,
    el("p", {}, el("strong", {}, "Braucht der Berater eine Zulassung? "), r.zulassung ? ZULASSUNG[r.zulassung] + "." : "Nicht angegeben. Das heißt nicht, dass keine nötig ist."),
    r.zulassungssatz ? el("p", {}, zitat(r.zulassungssatz)) : null,
    r.quelle ? el("p", { class: "zeile" }, "Von Hand geprüft, Quelle: ", el("a", { href: r.quelle.url, target: "_blank", rel: "noopener noreferrer" }, r.quelle.titel)) : null,
    p.ziel.includes("Unternehmen") && !["ja", "teils"].includes(r.kosten) ? el("p", { class: "zeile" }, "Tipp: Für allgemeine Unternehmensberatung gibt es ein eigenes Programm vom Bund. Es zahlt nicht für Beratung, die sich überwiegend um Fördermittel dreht. ", el("a", { href: "#p=686143100f9b" }, "Zum BAFA-Programm")) : null].filter(Boolean);
  const teil = (t, h) => h ? [el("h3", {}, t), text(h)] : [];
  const kontakt = d.kontakte.map(k => { const e = el("p", {}, el("strong", {}, k.name || "Kontakt"));
    if (k.adresse) e.append(el("br"), k.adresse);
    if (k.tel) e.append(el("br"), "Telefon: ", el("a", { href: "tel:" + k.tel.replace(/[^+\d]/g, "") }, k.tel));
    if (k.mail) e.append(el("br"), "E-Mail: ", el("a", { href: "mailto:" + k.mail }, k.mail));
    if (k.web) e.append(el("br"), el("a", { href: k.web, target: "_blank", rel: "noopener noreferrer" }, "Webseite")); return e; });
  const links = d.links.map(l => el("li", {}, el("a", { href: l.url, target: "_blank", rel: "noopener noreferrer" }, l.titel || l.url)));
  const richtlinie = d.richtlinie ? el("details", {}, el("summary", {}, "Richtlinie und Rechtsgrundlage"), text(d.richtlinie)) : null;
  if (richtlinie && !d.summary) richtlinie.open = true;
  inhalt.replaceChildren(kopf, titel, ...[marken(p), Likes.knopf(p.id)].filter(Boolean), fakten,
    el("a", { class: "offiziell", href: d.original, target: "_blank", rel: "noopener noreferrer" }, "Offizielle Seite öffnen"),
    ...(richtlinie?.open ? [richtlinie] : []),
    el("h3", {}, "Wer stellt den Antrag?"), wege.length ? el("ul", {}, ...wege) : el("p", {}, "Die Förderdatenbank nennt den Antragsweg nicht. Bitte in der Richtlinie oder bei der Förderstelle nachsehen."),
    ...rat,
    ...teil("Was wird gefördert?", d.summary), ...teil("Fristen", d.frist), ...teil("Voraussetzungen", d.voraussetzungen), ...teil("Antragsverfahren", d.verfahren), ...teil("Unterlagen", d.unterlagen),
    ...(links.length ? [el("h3", {}, "Weiterführende Links"), el("ul", {}, ...links)] : []),
    ...(kontakt.length ? [el("h3", {}, "Kontakt"), ...kontakt] : []), ...(richtlinie && !richtlinie.open ? [richtlinie] : []));
}
function adresse(p) {
  const u = new URLSearchParams(); for (const k in LEER) if (f[k] !== LEER[k]) u.set(k, f[k]); if (p) u.set("p", p); return "#" + u;
}
function setzen(x) { f = { ...f, ...x }; sichtbar = PRO_SEITE; history.replaceState(null, "", adresse()); zeichnen(); }
function zu() { if ($("detail").open) $("detail").close(); }
function ausAdresse() {
  const u = new URLSearchParams(location.hash.slice(1)), p = u.get("p");
  if (p) { // nur Detail öffnen, Filter behalten
    if ([...u.keys()].some(k => k in LEER)) for (const k in LEER) f[k] = u.get(k) ?? LEER[k];
    zeichnen(); history.replaceState(null, "", adresse(p)); return detail(p);
  }
  zu(); for (const k in LEER) f[k] = u.get(k) ?? LEER[k]; sichtbar = PRO_SEITE; zeichnen();
}
function auswahl(id, feld) {
  const n = {}; for (const p of programme) if (!p.entfernt) for (const x of p[feld]) n[x] = (n[x] || 0) + 1;
  const namen = Object.keys(n).sort((a, b) => (b === "Bundesweit") - (a === "Bundesweit") || a.localeCompare(b, "de"));
  $(id).replaceChildren(el("option", { value: "" }, "Alle"), ...namen.map(x => el("option", { value: x }, x)));
}
async function status() {
  const s = await Zugang.json("status");
  if (s.erfolg) $("stand").textContent = `Zuletzt geprüft: ${datum(s.erfolg.zeit)}, ${s.erfolg.zeit.slice(11, 16)} Uhr`;
  const alt = s.erfolg && Date.now() - new Date(s.erfolg.zeit) > 5 * 24 * 3600e3;
  $("warnung").hidden = !s.fehler && !alt;
  $("warnung").textContent = s.fehler ? `Der letzte Abruf am ${datum(s.fehler.zeit)} hat nicht geklappt. Du siehst den letzten guten Stand. Grund: ${s.fehler.meldung}`
    : "Die Daten sind älter als fünf Tage.";
  return s.erfolg?.zeit || "";
}
async function laden() {
  const neu = await status(); if (!neu) { $("stand").textContent = "Der erste Abruf läuft. Das dauert etwa eine Minute."; return; }
  if (neu === stempel) return;
  const [l, a, b] = await Promise.all(["liste", "aenderungen", "bald"].map(Zugang.json));
  programme = l; aenderungen = a; bald = b; const erstes = !stempel;
  for (const p of programme) { p._t = falten(p.titel); p._s = falten([p.titel, p.suche, p.thema.join(" "), p.gebiet.join(" ")].join(" ")); }
  for (const [id, feld] of [["gebiet", "gebiet"], ["thema", "thema"], ["art", "art"], ["geber", "geber"]]) auswahl(id, feld);
  $("bald-gebiet").replaceChildren(...[...$("gebiet").options].map(o => el("option", { value: o.value }, o.value ? o.textContent : "Alle")));
  zahlen(); aenderungenZeichnen(); erstes ? ausAdresse() : zeichnen();
  stempel = neu;
}
for (const [z, [name]] of Object.entries(WER)) {
  const b = el("button", { type: "button", value: z }, name); b.onclick = () => setzen({ wer: z }); $("zielgruppen").append(b);
}
$("weg").append(el("option", { value: "" }, "Egal"), ...Object.entries(WEG).map(([k, v]) => el("option", { value: k }, v)));
Zugang.bereit.then(() => Likes.start(() => { $("sortieren").querySelector("[value=likes]").hidden = false; if (stempel) zeichnen(); }));
for (const [k, [name, was]] of Object.entries({ "": ["Alle", ""], ...STUFEN })) {
  const b = el("button", { type: "button", value: k }, name, was ? el("small", {}, was) : ""); b.onclick = () => setzen({ stufe: k }); $("stufen").append(b);
}
$("bald-wer").append(...Object.entries(WER).map(([k, [name]]) => el("option", { value: k }, name)));
$("bald-wer").onchange = () => setzen({ wer: $("bald-wer").value });
$("bald-gebiet").onchange = () => setzen({ gebiet: $("bald-gebiet").value });
$("beratung").append(...[["", "Egal"], ["ja", "Ja, ganz oder teilweise"], ["nein", "Ausdrücklich nicht"], ["ohne", "Nicht angegeben"]].map(([k, v]) => el("option", { value: k }, v)));
$("zulassung").append(el("option", { value: "" }, "Egal"), ...Object.entries(ZULASSUNG).map(([k, v]) => el("option", { value: k }, v)));
let warten; $("q").oninput = () => { clearTimeout(warten); warten = setTimeout(() => setzen({ q: $("q").value }), 150); };
for (const k of ["weg", "beratung", "zulassung", "gebiet", "thema", "art", "geber", "frist", "sortieren"]) $(k).onchange = () => setzen({ [k]: $(k).value });
for (const k of ["bundesweit", "geschlossen"]) $(k).onchange = () => setzen({ [k]: $(k).checked ? "1" : "" });
$("filter").onreset = e => { e.preventDefault(); setzen({ ...LEER }); };
$("filter").onsubmit = e => e.preventDefault();
$("filter-auf").onclick = () => $("filter-auf").setAttribute("aria-expanded", $("filter").classList.toggle("offen"));
$("mehr").onclick = () => { sichtbar += PRO_SEITE; zeichnen(); };
document.querySelectorAll("[data-ansicht]").forEach(b => b.onclick = () => setzen({ ansicht: b.dataset.ansicht }));
$("detail").onclose = () => { if (new URLSearchParams(location.hash.slice(1)).get("p")) history.replaceState(null, "", adresse()); };
$("detail").onclick = e => { if (e.target === $("detail")) zu(); };
window.onhashchange = ausAdresse;
const versuch = () => laden().catch(e => { console.error(e); if (!stempel) $("stand").textContent = "Noch keine Daten. Der erste Abruf dauert etwa eine Minute."; });
Zugang.bereit.then(() => { versuch(); setInterval(versuch, location.hostname === "localhost" ? 60000 : 900000); });
