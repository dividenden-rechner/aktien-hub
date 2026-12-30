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
ANKER = "<!--av-end-->"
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
        f'<button type="button" class="etf-chip" data-stichwort="{esc(k)}">{esc(k)}</button>' for k in STICHWORTE
    )
    anbieter_ohne = sum(1 for a in d["anbieter"] if not a.get("etfs"))
    return f"""{START}
<style>.etf-karten{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px;max-width:100%}}.etf-karte{{border:1px solid #ddd;padding:10px 12px;font-size:14px;line-height:1.4;box-sizing:border-box;min-width:0}}.etf-kopf{{display:flex;gap:10px;align-items:center;margin-bottom:6px}}.etf-logo{{width:32px;height:32px;object-fit:contain;border:1px solid #eef1f4;background:#fff;border-radius:6px;padding:2px;flex:none}}.etf-karte ul{{margin:0;padding:0;list-style:none}}.etf-karte li{{border-top:1px solid #eee;padding:6px 0}}.etf-karte small{{color:#666;display:block}}.etf-chips{{display:flex;flex-wrap:wrap;gap:6px}}.etf-chip{{border:1px solid #2e7d4f;background:#fff;color:#2e7d4f;padding:4px 10px;cursor:pointer;font:inherit}}.etf-chip[aria-pressed="true"]{{background:#99e6b1}}</style>
<section id="etf-suche"><h2>ETF-Suche: Welcher Anbieter hat meinen ETF im Altersvorsorgedepot?</h2>
<p>Gib einen Namen, eine ISIN oder eine WKN ein, oder wähle ein Stichwort. Angezeigt werden alle Anbieter, die den ETF laut Quelle im Altersvorsorgedepot anbieten. Eine Rangliste gibt es nicht, und es ist keine Anlageberatung.</p>
<div class="form-container"><div class="form-group"><label for="etf-q">Name, ISIN oder WKN</label><input id="etf-q" type="search" autocomplete="off" placeholder="z. B. Vanguard FTSE All-World oder IE00BK5BQT80"></div></div>
<p class="etf-chips">{chips}</p>
<p id="etf-treffer" aria-live="polite"></p>
<div id="etf-karten" class="etf-karten" aria-live="polite"></div>
<p class="hint">Stand der Daten: {esc(stand)}. {anbieter_ohne} Anbieter haben keine ETF-Liste veröffentlicht und erscheinen hier nicht. Quellen sind Anbieterseiten und, wo ein Anbieter keine eigene Liste nennt, Presse- und Vergleichsseiten. Keine Anlageberatung, keine Empfehlung.</p>
<script type="application/json" id="etf-data">{daten}</script>
<script>
(function(){{
var D=JSON.parse(document.getElementById("etf-data").textContent);
var q=document.getElementById("etf-q"),tb=document.getElementById("etf-karten"),info=document.getElementById("etf-treffer");
var aktiv=null;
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
function zeige(){{
  var s=q.value, rows=(s||aktiv) ? D.zeilen.filter(function(z){{return treffer(z,s)&&stichwortOk(z,aktiv);}}) : [];
  tb.innerHTML="";
  var gruppen={{}}, reihe=[];
  rows.forEach(function(z){{
    if(!gruppen[z.a]){{gruppen[z.a]={{d:z.d,liste:[]}};reihe.push(z.a);}}
    gruppen[z.a].liste.push(z);
  }});
  reihe.forEach(function(name){{
    var g=gruppen[name];
    var k=document.createElement("article");k.className="etf-karte";
    var kopf=document.createElement("div");kopf.className="etf-kopf";
    if(g.d){{var img=document.createElement("img");img.className="etf-logo";img.alt="";img.width=32;img.height=32;img.loading="lazy";img.src="https://t1.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON&fallback_opts=TYPE,SIZE,URL&url=https://"+g.d+"&size=64";img.onerror=function(){{img.style.visibility="hidden";}};kopf.appendChild(img);}}
    var h=document.createElement("strong");h.textContent=name;kopf.appendChild(h);k.appendChild(kopf);
    var ul=document.createElement("ul");
    g.liste.forEach(function(z){{
      var li=document.createElement("li");
      var n=document.createElement("span");n.textContent=z.n;li.appendChild(n);
      var sm=document.createElement("small");sm.textContent=[z.t,[z.i,z.w].filter(Boolean).join(" / ")].filter(Boolean).join(" · ");li.appendChild(sm);
      if(z.m){{var m=document.createElement("small");m.textContent=z.m;li.appendChild(m);}}
      if(z.q){{var a=document.createElement("a");a.href=z.q;a.rel="noopener";a.target="_blank";a.textContent="Quelle";a.style.fontSize="12px";li.appendChild(a);}}
      ul.appendChild(li);
    }});
    k.appendChild(ul);
    tb.appendChild(k);
  }});
  info.textContent = (s||aktiv) ? (rows.length+" ETF-Angebote bei "+reihe.length+" Anbietern") : "Gib einen Suchbegriff ein oder wähle ein Stichwort.";
}}
q.addEventListener("input",zeige);
document.querySelectorAll(".etf-chip").forEach(function(b){{
  b.addEventListener("click",function(){{
    var k=b.getAttribute("data-stichwort");
    aktiv = (aktiv===k)? null : k;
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
