#!/usr/bin/env python3
"""ETF-Suche im Altersvorsorgedepot: baut den Block zwischen <!--etf-start--> und <!--etf-end--> auf altersvorsorgedepot/index.html.

Quelle ist data/av-etf-angebot.json (je Anbieter die ETFs mit ISIN/WKN, Depottyp, Quelle und Stand).
Die Suche läuft im Browser über das eingebettete JSON. Stichworte (All-World, MSCI World, ACWI, S&P 500, Europe 600)
werden über Aliase erkannt. Es gibt keine Rangliste und keine Empfehlung: die Liste zeigt nur, welcher Anbieter einen
ETF im Altersvorsorgedepot laut Quelle anbietet.
"""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "altersvorsorgedepot", "index.html")
DATA = os.path.join(ROOT, "data", "av-etf-angebot.json")
ANBIETER = os.path.join(ROOT, "data", "av-anbieter.json")
START, END = "<!--etf-start-->", "<!--etf-end-->"
ANKER = "<!--calc-end-->"
esc = html.escape

# Stichwort -> Suchbegriffe (nach Normalisierung: nur Kleinbuchstaben und Ziffern)
STICHWORTE = {
    "All-World": ["allworld", "allcountry"],
    "MSCI World": ["msciworld"],
    "ACWI": ["acwi", "acworld", "allcountry"],
    "S&P 500": ["sp500"],
    "Europe 600": ["europe600"],
}


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def domains():
    """Anbietername -> Domain für das Firmenlogo (aus data/av-anbieter.json)."""
    with open(ANBIETER, encoding="utf-8") as f:
        return {x["name"]: x.get("domain", "") for x in json.load(f)["anbieter"]}


def etf_zeilen(d):
    zeilen = []
    dom = domains()
    for a in d["anbieter"]:
        for e in a.get("etfs") or []:
            zeilen.append({
                "a": a["name"],
                "d": dom.get(a["name"], ""),
                "t": e.get("depottyp", ""),
                "n": e.get("etf_name", ""),
                "i": e.get("isin", ""),
                "w": e.get("wkn", ""),
                "m": e.get("anmerkung", ""),
                "q": e.get("quelle", ""),
                "s": e.get("stand", ""),
                "k": norm(e.get("etf_name", "")),
            })
    return zeilen


def block(d):
    zeilen = etf_zeilen(d)
    stand = d.get("stand", "")
    daten = json.dumps({"zeilen": zeilen, "stichworte": STICHWORTE, "stand": stand}, ensure_ascii=False)
    daten = daten.replace("</", "<\\/")  # JSON darf kein </script> enthalten
    chips = "".join(
        f'<button type="button" class="etf-chip" data-stichwort="{esc(k)}" aria-pressed="false">{esc(k)}</button>' for k in STICHWORTE
    )
    anbieter_ohne = sum(1 for a in d["anbieter"] if not a.get("etfs"))
    return f"""{START}
<style>
.etf-suche{{margin:18px 0 8px}}
.etf-alle{{margin:14px 0}}.etf-alle summary{{cursor:pointer;color:#1a7f4b;font-weight:600;padding:6px 0}}
.etf-suche .sr-only{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}
.etf-feld{{display:block;width:100%;max-width:560px;box-sizing:border-box;font:inherit;font-size:16px;padding:12px 22px;border:1px solid #cfd6dc;border-radius:999px;background:#fff;color:#14202b;outline:none}}
.etf-feld:focus{{border-color:#1a7f4b;box-shadow:0 0 0 3px #99e6b1}}
.etf-chips{{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 6px}}
.etf-chip{{border:1px solid #cfd6dc;border-radius:999px;background:#fff;padding:5px 14px;font:inherit;font-size:.84rem;color:#33414d;cursor:pointer}}
.etf-chip[aria-pressed="true"]{{background:#99e6b1;border-color:#1a7f4b;color:#0f3d27;font-weight:600}}
.etf-t{{width:100%;min-width:600px;border-collapse:separate;border-spacing:0;font-size:.86rem;line-height:1.4;color:#33414d}}
.etf-t th,.etf-t td{{padding:10px 14px;text-align:left;vertical-align:top;border-bottom:1px solid #eef1f4}}
.etf-t thead th{{background:#f6f8fa;font-size:.74rem;font-weight:600;color:#5b6874;text-transform:uppercase;letter-spacing:.03em}}
.etf-t tbody tr:last-child td{{border-bottom:0}}
.etf-t .etf-anb{{display:flex;gap:10px;align-items:center}}
.etf-t .etf-anb small{{display:block;color:#6b7782;font-size:.78rem}}
.etf-t .etf-logo{{width:24px;height:24px;object-fit:contain;border-radius:6px;border:1px solid #eef1f4;background:#fff;padding:2px;flex:none}}
.etf-t .etf-hinweis{{font-size:.8rem;color:#5b6874;margin-top:2px}}
</style>
<section id="etf-suche" class="etf-suche" aria-labelledby="h-etf-suche">
<h2 id="h-etf-suche">Welche ETFs gibt es im Altersvorsorgedepot 2027?</h2>
<p>Im Altersvorsorgedepot investierst du über ETFs, also börsengehandelte Indexfonds. Insgesamt gibt es eine große Auswahl an Fonds für Aktien und Anleihen. Welche ETFs ein Anbieter tatsächlich anbietet, ist aber von Anbieter zu Anbieter unterschiedlich: Manche setzen auf zwei vorausgewählte Fonds, andere auf eine Positivliste mit mehreren hundert ETFs. Die Suche unten zeigt, welcher Anbieter welchen ETF laut Quelle führt.</p>
<label class="sr-only" for="etf-q">Name, ISIN oder WKN</label>
<input id="etf-q" class="etf-feld" type="search" autocomplete="off" placeholder="ETF suchen: Name, ISIN oder WKN" aria-label="ETF suchen: Name, ISIN oder WKN">
<div class="etf-chips" role="group" aria-label="Stichworte">{chips}</div>
<p class="av-count" id="etf-treffer" aria-live="polite"></p>
<details class="etf-alle" id="etf-details"><summary>Alle ETF-Angebote anzeigen ({len(zeilen)} Einträge)</summary><div class="av-tablewrap" id="etf-wrap"><table class="etf-t"><thead><tr><th>Anbieter</th><th>Depot</th><th>ETF</th><th>ISIN / WKN</th><th>Quelle</th></tr></thead><tbody id="etf-zeilen"></tbody></table></div></details>
<p class="hint">Stand der Daten: {esc(stand)}. {anbieter_ohne} Anbieter haben keine ETF-Liste veröffentlicht und erscheinen hier nicht. Quellen sind Anbieterseiten und, wo ein Anbieter keine eigene Liste nennt, Presse- und Vergleichsseiten. Keine Anlageberatung, keine Empfehlung.</p>
<script type="application/json" id="etf-data">{daten}</script>
<script>
(function(){{
var D=JSON.parse(document.getElementById("etf-data").textContent);
var q=document.getElementById("etf-q"),tb=document.getElementById("etf-zeilen"),info=document.getElementById("etf-treffer"),wrap=document.getElementById("etf-wrap");
var aktiv=null;var det=document.getElementById("etf-details");
function norm(s){{return (s||"").toLowerCase().replace(/[^a-z0-9]/g,"");}}
function treffer(z,s){{
  if(!s) return true;
  var n=norm(s), up=s.trim().toUpperCase().replace(/\\s/g,"");
  if(z.i && up.length>=6 && z.i.toUpperCase().indexOf(up)>=0) return true;
  if(z.w && up.length>=4 && z.w.toUpperCase().indexOf(up)>=0) return true;
  return z.k.indexOf(n)>=0;
}}
function stichwortOk(z,k){{
  if(!k) return true;
  return (D.stichworte[k]||[]).some(function(b){{return z.k.indexOf(b)>=0;}});
}}
function el(t,txt){{var e=document.createElement(t);if(txt!==undefined)e.textContent=txt;return e;}}
function zeige(){{
  var s=q.value, aktiv_=(s||aktiv);
  var rows=D.zeilen.filter(function(z){{return treffer(z,s)&&stichwortOk(z,aktiv);}});
  tb.innerHTML="";
  if(aktiv_) det.open=true;
  rows.forEach(function(z){{
    var tr=el("tr");
    var td1=el("td");var box=el("div");box.className="etf-anb";
    if(z.d){{var img=el("img");img.className="etf-logo";img.alt="";img.width=24;img.height=24;img.loading="lazy";img.src="https://t1.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON&fallback_opts=TYPE,SIZE,URL&url=https://"+z.d+"&size=64";img.onerror=function(){{img.style.visibility="hidden";}};box.appendChild(img);}}
    var nm=el("span",z.a);box.appendChild(nm);td1.appendChild(box);tr.appendChild(td1);
    tr.appendChild(el("td",z.t||"nicht genannt"));
    var td3=el("td",z.n);if(z.m){{td3.appendChild(el("div",z.m)).className="etf-hinweis";}}tr.appendChild(td3);
    tr.appendChild(el("td",[z.i,z.w].filter(Boolean).join(" / ")||"nicht genannt"));
    var td5=el("td");if(z.q){{var a=el("a","Quelle");a.href=z.q;a.rel="noopener";a.target="_blank";td5.appendChild(a);}}tr.appendChild(td5);
    tb.appendChild(tr);
  }});
  info.textContent = (rows.length+" ETF-Angebote bei "+new Set(rows.map(function(z){{return z.a;}})).size+" Anbietern"+(aktiv_?"":" (alle)"));
}}
q.addEventListener("input",zeige);
document.querySelectorAll(".etf-chip").forEach(function(b){{
  b.addEventListener("click",function(){{
    var k=b.getAttribute("data-stichwort");
    aktiv=(aktiv===k)?null:k;
    document.querySelectorAll(".etf-chip").forEach(function(x){{x.setAttribute("aria-pressed", x.getAttribute("data-stichwort")===aktiv?"true":"false");}});
    zeige();
  }});
}});
zeige();
}})();
</script>
</section>
{END}"""


def main():
    d = json.load(open(DATA, encoding="utf-8"))
    seite = open(PAGE, encoding="utf-8").read()
    neu = block(d)
    if START in seite and END in seite:
        seite = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _m: neu, seite, flags=re.S)
    else:
        if ANKER not in seite:
            raise SystemExit("Anker <!--av-end--> fehlt auf der Seite")
        seite = seite.replace(ANKER, ANKER + "\n" + neu, 1)
    open(PAGE, "w", encoding="utf-8").write(seite)
    print("ETF-Suche geschrieben:", len(etf_zeilen(d)), "Zeilen")


if __name__ == "__main__":
    main()
