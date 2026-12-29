"""Grafiken fuer den Banken-Artikel (29.12.2026). Regeln fuer alle Artikel-Charts (Divi, 29.12.):
Hub-Stil im hellen Gruen der Story-Vorlage (#99e6b1), Schrift in #2e7d4f, Zweitfarbe Blau (kein Gold), Seitenlogo oben rechts, Firmenlogos direkt an den Items
(Balken, Zeilen, Legende), damit man die Firma sofort wiedererkennt. Logos aus assets/logos/<kuerzel>.png.
Aufruf: python3 tools/artikel_charts_banken.py   (schreibt nach assets/magazin/)"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, os, sys
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T, GR, G, BL = "#14202b", "#6a7783", "#99e6b1", "#3f78b0"
GT = "#2e7d4f"  # dunkles Gruen nur fuer Schrift
OUT = os.path.join(ROOT, "assets", "magazin") + "/"
L = lambda k: np.asarray(Image.open(os.path.join(ROOT, "assets", "logos", k + ".png")).convert("RGBA"))
def de(x, n=0): return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def logo(ax, k, xy, px=44, coords="data", al=(.5, .5)):
    im = L(k); z = px / max(im.shape[:2])
    ax.add_artist(AnnotationBbox(OffsetImage(im, zoom=z * 100 / ax.figure.dpi), xy, xycoords=coords, frameon=False, box_alignment=al, annotation_clip=False))
def marke(im, firma=None):
    """Seitenlogo mit Schriftzug oben rechts (wie im Seitenkopf: Dividenden-Rechner in Tinte, Aktien-Hub in Gruen); optional Firmenlogo links davon."""
    from PIL import ImageDraw, ImageFont
    from matplotlib import font_manager as fm
    d = ImageDraw.Draw(im); fb = ImageFont.truetype(fm.findfont(fm.FontProperties(family=plt.rcParams["font.family"], weight="bold")), 19)
    lg = Image.open(os.path.join(ROOT, "assets", "logo.png")).convert("RGBA").resize((64, 64), Image.LANCZOS)
    x0 = im.width - 22 - 64; im.alpha_composite(lg, (x0, 16))
    t1, t2 = "Dividenden-Rechner", "Aktien-Hub"; w1 = d.textlength(t1, font=fb); w2 = d.textlength(t2, font=fb)
    d.text((x0 - 10 - w1, 20), t1, font=fb, fill=T); d.text((x0 - 10 - w2, 44), t2, font=fb, fill=GT)
    if firma:
        fl = Image.open(os.path.join(ROOT, "assets", "logos", firma + ".png")).convert("RGBA").resize((52, 52), Image.LANCZOS)
        im.alpha_composite(fl, (int(x0 - 10 - w1 - 14 - 52), 22))
    return im
def fertig(fig, name):
    p = OUT + name; fig.savefig(p, facecolor="white"); plt.close(fig)
    marke(Image.open(p).convert("RGBA")).convert("RGB").save(p, optimize=True)

def base(title, sub, foot, left=.07, bot=.12):
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=100)
    fig.text(.04, .93, title, fontsize=19, fontweight="bold", color=T); fig.text(.04, .875, sub, fontsize=13, color=GR); fig.text(.04, .02, foot, fontsize=11, color=GR)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0, labelsize=13, colors=GR); ax.grid(False)
    fig.subplots_adjust(left=left, right=.96, top=.80, bottom=bot); return fig, ax

# 1) Investmentbanking Q3: Ertraege absolut, Zuwachs zum Vorjahr grau obendrauf
# (Vorjahr: JPM 2.627, WFC 554, Citi 1.238, MS 2.108 aus den Berichten; Goldman aus +21 % auf 3.224 zurueckgerechnet)
b = [("Goldman Sachs", "gs", 3224, 2664, 21), ("JPMorgan", "jpm", 3005, 2627, 14), ("Morgan Stanley", "ms", 2159, 2108, 2), ("Citigroup", "c", 1350, 1238, 9), ("Wells Fargo", "wfc", 611, 554, 10)]
fig, ax = base("Investmentbanking im dritten Quartal 2026", "Erträge in Millionen US-Dollar, grau der Zuwachs gegenüber dem dritten Quartal 2025",
               "Quellen: Quartalsberichte der Banken (Goldman: Vorjahr aus +21 % zurückgerechnet). Abgrenzung der Segmente weicht leicht ab.", bot=.27)
x = np.arange(5)
ax.bar(x, [v[3] for v in b], color=G, width=.58, label="Drittes Quartal 2025")
ax.bar(x, [v[2] - v[3] for v in b], bottom=[v[3] for v in b], color="#b4bcc4", width=.58, label="Zuwachs bis drittes Quartal 2026")
for i, (n, k, v, vj, p) in enumerate(b):
    ax.text(i, v + 330, f"{de(v)} Mio. $", ha="center", fontsize=15, fontweight="bold", color=T)
    ax.text(i, v + 70, f"+{de(p)} %", ha="center", fontsize=14, fontweight="bold", color=GR)
    logo(ax, k, (i, -.02), 58, ("data", "axes fraction"), (.5, 1))
ax.set_xticks(x); ax.set_xticklabels([v[0] for v in b], fontsize=13, color=T); ax.tick_params(axis="x", pad=66); ax.set_ylim(0, 4000); ax.set_yticks([])
ax.legend(frameon=False, fontsize=13, loc="upper right")
fertig(fig, "banken-ib-gebuehren-q3-2026.png")

# 2) Aktienemissionen
fig, ax = base("Aktienemissionen zwischen den Mega-Börsengängen", "Erträge aus Aktienemissionen in Millionen US-Dollar je Quartal",
               "Quellen: Quartalsberichte von Morgan Stanley (Equity-Underwriting) und Citigroup (Equity underwriting fees).", bot=.17)
ms = [652, 851, 525]; ci = [194, 426, 343]; x = np.arange(3); w = .36
ax.bar(x - w/2, ms, w, color=G); ax.bar(x + w/2, ci, w, color=BL)
for i in range(3):
    for xx, v, k in ((x[i] - w/2, ms[i], "ms"), (x[i] + w/2, ci[i], "c")):
        ax.text(xx, v + 12, de(v), ha="center", fontsize=15, fontweight="bold", color=T); logo(ax, k, (xx, v + 135), 40)
ax.set_xticks(x); ax.set_xticklabels(["3. Quartal 2025", "2. Quartal 2026\n(SpaceX im Juni)", "3. Quartal 2026"], fontsize=14, color=T); ax.set_yticks([]); ax.set_ylim(0, 1120)
fertig(fig, "banken-aktienemissionen-quartale.png")

# 3) Handel vs Investmentbanking
d = [("Goldman Sachs", "gs", 6441, 3224), ("Morgan Stanley", "ms", 5799, 2159), ("JPMorgan", "jpm", 4954, 3098), ("Citigroup", "c", 1727, 1350), ("Wells Fargo", "wfc", 543, 611)]
fig, ax = base("Aktienhandel bringt meist mehr als Investmentbanking", "Erträge im dritten Quartal 2026 in Millionen US-Dollar",
               "Quellen: Quartalsberichte der Banken. JPMorgan: Investment-Banking-Erträge; Wells Fargo: Equities und Investment Banking der Sparte CIB.", left=.26)
y = np.arange(5)[::-1]; h = .34
ax.barh(y + h/2, [v[2] for v in d], h, color=G, label="Aktienhandel (Equity Markets)"); ax.barh(y - h/2, [v[3] for v in d], h, color=BL, label="Investmentbanking")
for i, (n, k, a, c) in enumerate(d):
    ax.text(a + 80, y[i] + h/2, de(a), va="center", fontsize=14, fontweight="bold", color=T); ax.text(c + 80, y[i] - h/2, de(c), va="center", fontsize=14, fontweight="bold", color=T)
    logo(ax, k, (-.235, y[i]), 40, ("axes fraction", "data")); ax.text(-.015, y[i], n, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=13, color=T)
ax.set_yticks([]); ax.set_xticks([]); ax.set_xlim(0, 7500); ax.legend(frameon=False, fontsize=13, loc="lower right")
fertig(fig, "banken-handel-vs-investmentbanking.png")

# 4) Fair-Value-Chart Morgan Stanley (mit Firmenlogo neben dem Seitenlogo)
import artikel_fv as a
a.fan_kgv("MS", OUT + "morgan-stanley-fair-value-kgv.png", "Morgan Stanley", kgvs=(11, 13, 15, 17), basis=13)
p = OUT + "morgan-stanley-fair-value-kgv.png"
marke(Image.open(p).convert("RGBA"), "ms").convert("RGB").save(p, optimize=True)
