"use strict";
/* Passwortschutz: Der Speicher prüft das Passwort und gibt nur dann den Schlüssel heraus, mit dem dieser Browser die Daten entschlüsselt. */
const GESCHUETZT = false;                                  // wird beim Veröffentlichen eingeschaltet
const SPEICHER = location.hostname === "localhost" ? "http://localhost:8787" : "https://foerdermittel-likes.aonservice.workers.dev";
const Zugang = (() => {
  const $ = id => document.getElementById(id);
  let roh = null, fertig; const bereit = new Promise(r => fertig = r);
  const ablage = { lesen() { try { return localStorage.getItem("schluessel"); } catch { return null; } },
    merken(v) { try { v ? localStorage.setItem("schluessel", v) : localStorage.removeItem("schluessel"); } catch { /* privater Modus */ } } };
  const bytes = b64 => Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  async function json(name) {
    if (!GESCHUETZT) { const r = await fetch(`daten/${name}.json`); if (!r.ok) throw Error("fehlt"); return r.json(); }
    const r = await fetch(`daten/${name}.bin`); if (!r.ok) throw Error("fehlt");
    const b = new Uint8Array(await r.arrayBuffer()), k = await crypto.subtle.importKey("raw", bytes(roh), "AES-GCM", false, ["decrypt"]);
    const klar = await crypto.subtle.decrypt({ name: "AES-GCM", iv: b.slice(0, 12), additionalData: new TextEncoder().encode(name) }, k, b.slice(12));
    return new Response(new Blob([klar]).stream().pipeThrough(new DecompressionStream("gzip"))).json();
  }
  function offen() { $("anmeldung").hidden = true; $("app").hidden = false; $("abmelden").hidden = !GESCHUETZT; fertig(); }
  function fragen(meldung = "") { $("app").hidden = true; $("anmeldung").hidden = false; $("anmelde-fehler").textContent = meldung; $("passwort").focus(); }
  async function anmelden(e) {
    e.preventDefault(); const k = $("anmelde-knopf"); k.disabled = true; $("anmelde-fehler").textContent = "";
    try {
      const r = await fetch(SPEICHER + "/anmelden", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ passwort: $("passwort").value }) });
      if (r.ok) { roh = (await r.json()).schluessel; await json("status"); ablage.merken(roh); $("passwort").value = ""; return offen(); }
      $("anmelde-fehler").textContent = r.status === 401 ? "Das Passwort stimmt nicht." : r.status === 429 ? "Zu viele Versuche. Bitte eine Minute warten." : "Die Anmeldung geht gerade nicht. Bitte später noch einmal versuchen.";
    } catch { $("anmelde-fehler").textContent = "Keine Verbindung. Bitte später noch einmal versuchen."; }
    finally { k.disabled = false; }
  }
  async function start() {
    if (!GESCHUETZT) return offen();
    $("anmeldung").onsubmit = anmelden; $("abmelden").onclick = () => { ablage.merken(null); location.reload(); };
    roh = ablage.lesen(); if (!roh) return fragen();
    try { await json("status"); offen(); }
    catch (e) { if (e.name === "OperationError") { ablage.merken(null); fragen("Bitte melde dich neu an."); } else fragen("Die Daten konnten nicht geladen werden. Bitte später noch einmal versuchen."); }
  }
  return { start, bereit, json, kopf: () => ({ Authorization: "Bearer " + roh }) };
})();
Zugang.start();
