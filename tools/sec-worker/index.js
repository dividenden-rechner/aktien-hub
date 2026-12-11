// Cloudflare Worker: prüft jede Minute die SEC-Liste der aktuellen 8-K-Meldungen und startet den
// SEC-Schnell-Lauf auf GitHub nur dann, wenn eine Meldung von einer Firma aus unserer Liste kam.
// Zeitfenster: nur Einträge der letzten 70 Sekunden, dadurch startet jede Meldung genau einmal.
import CIKS from "./ciks.json";

const REPO = "dividenden-rechner/aktien-hub";
const WORKFLOW = "sec-schnell.yml";
const FORMEN = ["8-K", "6-K"];
const feedUrl = (form) => `https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=${form}&owner=include&count=100&output=atom`;
const FENSTER_MS = 70 * 1000;

export default {
  async scheduled(event, env, ctx) {
    const jetzt = Date.now();
    const erlaubt = new Set(CIKS.map(String));
    let treffer = false;
    for (const form of FORMEN) {
      const antwort = await fetch(feedUrl(form), { headers: { "User-Agent": env.SEC_USER_AGENT, Accept: "application/atom+xml" } });
      if (!antwort.ok) {
        console.log("SEC-Feed Fehler", form, antwort.status);
        continue;
      }
      const xml = await antwort.text();
      for (const eintrag of xml.split("<entry>").slice(1)) {
        const aktualisiert = eintrag.match(/<updated>([^<]+)<\/updated>/);
        const link = eintrag.match(/\/data\/(\d+)\//);
        if (!aktualisiert || !link) continue;
        if (jetzt - Date.parse(aktualisiert[1]) > FENSTER_MS) continue;
        if (erlaubt.has(String(parseInt(link[1], 10)))) treffer = true;
      }
    }
    if (!treffer) return;
    const start = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GH_TOKEN}`,
        Accept: "application/vnd.github+json",
        "User-Agent": "sec-trigger",
      },
      body: JSON.stringify({ ref: "main" }),
    });
    console.log("Lauf gestartet", start.status);
  },
};
