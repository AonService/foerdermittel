// Verschlüsselt mit AES-256-GCM. Schlüssel: Umgebungsvariable DATENSCHLUESSEL (32 Byte, base64).
//   node verschluesseln.mjs seite web dist     fertige Webseite mit verschlüsselten Daten bauen
//   node verschluesseln.mjs zu|auf EIN AUS     einzelne Datei ver- oder entschlüsseln
import { createCipheriv, createDecipheriv, createHash, randomBytes } from "node:crypto";
import { cpSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync, gzipSync } from "node:zlib";

const schluessel = Buffer.from(process.env.DATENSCHLUESSEL || "", "base64");
if (schluessel.length !== 32) { console.error("DATENSCHLUESSEL fehlt oder ist ungültig."); process.exit(1); }
// Der Name geht in die Prüfung ein, damit niemand Dateien vertauschen kann.
const zu = (daten, name) => {
  const iv = randomBytes(12), c = createCipheriv("aes-256-gcm", schluessel, iv); c.setAAD(Buffer.from(name));
  return Buffer.concat([iv, c.update(gzipSync(daten)), c.final(), c.getAuthTag()]);
};
const auf = (b, name) => {
  const d = createDecipheriv("aes-256-gcm", schluessel, b.subarray(0, 12)); d.setAAD(Buffer.from(name)); d.setAuthTag(b.subarray(-16));
  return gunzipSync(Buffer.concat([d.update(b.subarray(12, -16)), d.final()]));
};
const [modus, ein, aus] = process.argv.slice(2);
if (modus === "zu") writeFileSync(aus, zu(readFileSync(ein), "stand"));
else if (modus === "auf") writeFileSync(aus, auf(readFileSync(ein), "stand"));
else if (modus === "seite") {
  rmSync(aus, { recursive: true, force: true }); mkdirSync(join(aus, "daten", "p"), { recursive: true });
  for (const f of readdirSync(ein)) if (f !== "daten") cpSync(join(ein, f), join(aus, f));
  const js = join(aus, "zugang.js"), alt = "const GESCHUETZT = false;", text = readFileSync(js, "utf8");
  if (!text.includes(alt)) throw new Error("Schalter in zugang.js nicht gefunden");
  writeFileSync(js, text.replace(alt, "const GESCHUETZT = true;"));
  // Versionskennung an CSS und JS hängen, damit Browser nie alte und neue Dateien mischen
  const html = join(aus, "index.html");
  writeFileSync(html, readFileSync(html, "utf8").replace(/(href|src)="([\w-]+\.(?:css|js))"/g, (_, attr, f) =>
    `${attr}="${f}?v=${createHash("sha256").update(readFileSync(join(aus, f))).digest("hex").slice(0, 10)}"`));
  let n = 0;
  for (const ordner of ["", "p/"]) for (const f of readdirSync(join(ein, "daten", ordner))) if (f.endsWith(".json")) {
    const name = ordner + f.slice(0, -5); writeFileSync(join(aus, "daten", name + ".bin"), zu(readFileSync(join(ein, "daten", ordner, f)), name)); n++;
  }
  console.log(`${n} Dateien verschlüsselt`);
} else { console.error("Aufruf: seite|zu|auf EIN AUS"); process.exit(1); }
