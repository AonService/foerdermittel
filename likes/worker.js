// Zugang und Likes.
// POST /anmelden {passwort}  -> {schluessel}, wenn das Passwort stimmt (Groß- und Kleinschreibung egal)
// GET  /                     -> {programm: anzahl}      POST / {id, geraet, an} -> {anzahl}   (beide nur mit Schlüssel)
// Geheime Werte: PASSWORT_HASH (sha256 von SALZ + Passwort in Kleinbuchstaben, hex), SALZ, DATENSCHLUESSEL
const HERKUNFT = ["https://aonservice.github.io", "http://localhost:8420"];
const MAX_LIKES = 50000;
const enc = new TextEncoder();
const sha = async t => new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode(t)));
const gleich = async (a, b) => crypto.subtle.timingSafeEqual(await sha(a), await sha(b));

export default {
  async fetch(request, env) {
    const herkunft = request.headers.get("Origin"), pfad = new URL(request.url).pathname;
    const kopf = { "Content-Type": "application/json", "Cache-Control": "no-store", "Vary": "Origin", "X-Content-Type-Options": "nosniff" };
    if (HERKUNFT.includes(herkunft)) Object.assign(kopf, { "Access-Control-Allow-Origin": herkunft, "Access-Control-Allow-Methods": "GET, POST", "Access-Control-Allow-Headers": "Content-Type, Authorization", "Access-Control-Max-Age": "86400" });
    const antwort = (daten, status = 200) => new Response(JSON.stringify(daten), { status, headers: kopf });
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: kopf });
    if (request.method !== "GET" && request.method !== "POST") return antwort({ fehler: "nicht erlaubt" }, 405);
    if (!env.PASSWORT_HASH || !env.SALZ || !env.DATENSCHLUESSEL) return antwort({ fehler: "nicht eingerichtet" }, 503);
    const ip = request.headers.get("CF-Connecting-IP") || "lokal";   // nur zum Begrenzen, wird nie gespeichert
    let d = null;
    if (request.method === "POST") {
      if (!HERKUNFT.includes(herkunft)) return antwort({ fehler: "nicht erlaubt" }, 403);
      if (!(await (pfad === "/anmelden" ? env.BREMSE_ANMELDEN : env.BREMSE).limit({ key: ip })).success) return antwort({ fehler: "zu viele Anfragen" }, 429);
      const text = await request.text();
      try { d = text.length < 400 ? JSON.parse(text) : null; } catch { d = null; }
    }
    if (pfad === "/anmelden") {
      if (typeof d?.passwort !== "string") return antwort({ fehler: "ungültig" }, 400);
      const hash = [...await sha(env.SALZ + d.passwort.trim().toLowerCase())].map(x => x.toString(16).padStart(2, "0")).join("");
      return await gleich(hash, env.PASSWORT_HASH) ? antwort({ schluessel: env.DATENSCHLUESSEL }) : antwort({ fehler: "falsch" }, 401);
    }
    if (!await gleich(request.headers.get("Authorization") || "", "Bearer " + env.DATENSCHLUESSEL)) return antwort({ fehler: "nicht angemeldet" }, 401);
    if (request.method === "GET") {
      const { results } = await env.DB.prepare("SELECT programm, COUNT(*) AS n FROM likes GROUP BY programm").all();
      return antwort(Object.fromEntries(results.map(r => [r.programm, r.n])));
    }
    if (!d || !/^[0-9a-f]{12}$/.test(d.id) || !/^[0-9a-f-]{36}$/.test(d.geraet) || typeof d.an !== "boolean") return antwort({ fehler: "ungültig" }, 400);
    if (d.an) await env.DB.prepare("INSERT OR IGNORE INTO likes(programm, geraet) SELECT ?1, ?2 WHERE (SELECT COUNT(*) FROM likes) < ?3").bind(d.id, d.geraet, MAX_LIKES).run();
    else await env.DB.prepare("DELETE FROM likes WHERE programm = ?1 AND geraet = ?2").bind(d.id, d.geraet).run();
    return antwort({ anzahl: await env.DB.prepare("SELECT COUNT(*) AS n FROM likes WHERE programm = ?1").bind(d.id).first("n") });
  },
};
