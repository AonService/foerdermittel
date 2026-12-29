// Like-Speicher: GET liefert {programm: anzahl}, POST {id, geraet, an} setzt oder löscht ein Like.
const HERKUNFT = ["https://aonservice.github.io", "http://localhost:8420"];
const MAX_LIKES = 50000;

export default {
  async fetch(request, env) {
    const herkunft = request.headers.get("Origin");
    const kopf = { "Content-Type": "application/json", "Cache-Control": "no-store", "Vary": "Origin", "X-Content-Type-Options": "nosniff" };
    if (HERKUNFT.includes(herkunft)) Object.assign(kopf, { "Access-Control-Allow-Origin": herkunft, "Access-Control-Allow-Methods": "GET, POST", "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400" });
    const antwort = (daten, status = 200) => new Response(JSON.stringify(daten), { status, headers: kopf });
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: kopf });
    if (request.method === "GET") {
      const { results } = await env.DB.prepare("SELECT programm, COUNT(*) AS n FROM likes GROUP BY programm").all();
      return antwort(Object.fromEntries(results.map(r => [r.programm, r.n])));
    }
    if (request.method !== "POST") return antwort({ fehler: "nicht erlaubt" }, 405);
    if (!HERKUNFT.includes(herkunft)) return antwort({ fehler: "nicht erlaubt" }, 403);
    // IP-Adresse nur kurz zum Begrenzen verwenden, nie speichern
    const { success } = await env.BREMSE.limit({ key: request.headers.get("CF-Connecting-IP") || "lokal" });
    if (!success) return antwort({ fehler: "zu viele Anfragen" }, 429);
    const text = await request.text();
    let d; try { d = text.length < 300 ? JSON.parse(text) : null; } catch { d = null; }
    if (!d || !/^[0-9a-f]{12}$/.test(d.id) || !/^[0-9a-f-]{36}$/.test(d.geraet) || typeof d.an !== "boolean") return antwort({ fehler: "ungültig" }, 400);
    if (d.an) await env.DB.prepare("INSERT OR IGNORE INTO likes(programm, geraet) SELECT ?1, ?2 WHERE (SELECT COUNT(*) FROM likes) < ?3").bind(d.id, d.geraet, MAX_LIKES).run();
    else await env.DB.prepare("DELETE FROM likes WHERE programm = ?1 AND geraet = ?2").bind(d.id, d.geraet).run();
    return antwort({ anzahl: await env.DB.prepare("SELECT COUNT(*) AS n FROM likes WHERE programm = ?1").bind(d.id).first("n") });
  },
};
