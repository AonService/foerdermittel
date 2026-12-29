"use strict";
/* Gemeinsame Likes ohne Anmeldung. Gespeichert wird nur eine zufällige Kennung dieses Browsers, kein Name. */
const Likes = (() => {
  const URL_ONLINE = "";                                   // Adresse des Like-Speichers, leer = Funktion aus
  const adresse = location.hostname === "localhost" ? "http://localhost:8787" : URL_ONLINE;
  let zahlen = {}, meine = new Set(), bereit = false, geraet = "";
  const lesen = k => { try { return localStorage.getItem(k); } catch { return null; } };
  const merken = (k, v) => { try { localStorage.setItem(k, v); } catch { /* privater Modus: gilt nur bis zum Schließen */ } };
  const zahl = id => zahlen[id] || 0;
  function zeigen(b) {
    const id = b.dataset.like, an = meine.has(id), n = zahl(id);
    b.setAttribute("aria-pressed", an); b.lastChild.textContent = n ? `${n} ${n === 1 ? "Like" : "Likes"}` : "Gefällt mir";
    b.setAttribute("aria-label", `${an ? "Like zurücknehmen" : "Gefällt mir"}, bisher ${n} Likes`);
  }
  const alle = id => document.querySelectorAll(`[data-like="${id}"]`).forEach(zeigen);
  async function druecken(id, b) {
    const an = !meine.has(id), vorher = zahl(id), umschalten = x => { x ? meine.add(id) : meine.delete(id); };
    umschalten(an); zahlen[id] = Math.max(0, vorher + (an ? 1 : -1)); alle(id);
    b.parentNode.querySelector(".like-fehler")?.remove();
    try {
      const r = await fetch(adresse, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id, geraet, an }) });
      if (!r.ok) throw 0; zahlen[id] = (await r.json()).anzahl; merken("likes", JSON.stringify([...meine]));
    } catch {
      umschalten(!an); zahlen[id] = vorher;
      const f = document.createElement("span"); f.className = "like-fehler"; f.setAttribute("role", "alert"); f.textContent = "Nicht gespeichert. Bitte noch einmal versuchen."; b.after(f);
    }
    alle(id);
  }
  function knopf(id) {
    if (!bereit) return null;
    const b = document.createElement("button"); b.type = "button"; b.className = "like"; b.dataset.like = id;
    const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true");
    p.setAttribute("d", "M12 20.5C5 15.5 2.5 12 2.5 8.4A4.9 4.9 0 0 1 12 6.6a4.9 4.9 0 0 1 9.5 1.8c0 3.6-2.5 7.1-9.5 12.1Z");
    s.append(p); b.append(s, document.createElement("span")); zeigen(b); b.onclick = () => druecken(id, b); return b;
  }
  async function start(fertig) {
    if (!adresse) return;
    geraet = lesen("geraet") || crypto.randomUUID(); merken("geraet", geraet);
    try { meine = new Set(JSON.parse(lesen("likes") || "[]")); } catch { meine = new Set(); }
    try { const r = await fetch(adresse); if (!r.ok) throw 0; zahlen = await r.json(); bereit = true; fertig(); } catch { /* Seite läuft ohne Likes weiter */ }
  }
  return { start, knopf, zahl };
})();
