"""Wochenendnotizen 20.12.2026: baut newsletter-archiv/2026-12-20-wochenende.html (Vorlage: Ausgabe vom 13.12.)."""
import re

src = open('newsletter-archiv/2026-12-13-wochenende.html', encoding='utf-8').read()
head = src[:src.find('<tr><td style="padding:18px 28px 0')]
head = head.replace('Sonntag, 13. Dezember 2026', 'Sonntag, 20. Dezember 2026')
foot = src[src.find('<tr><td style="padding:24px 28px 8px 28px'):]

B = 'https://www.dividenden-rechner.de'
YT = 'https://www.youtube.com/@Dividenden-Rechner'
YT_ABO = YT + '?sub_confirmation=1'
VID = 'https://www.youtube.com/watch?v=qKpeYF-0lhE'
VID_BILD = 'https://i.ytimg.com/vi/qKpeYF-0lhE/maxresdefault.jpg'

intro = ("Hallo zusammen,<br><br>ein Marketingchef, der einen Konzern aus der Absatzflaute holen soll, ein Kabelhersteller, der mit einem Schiff im Gepäck "
         "in den Markt für Stromnetze geht, und ein Öl- und Gaskonzern, auf den Europa im Winter angewiesen bleibt. "
         "Dazu das neue Video auf unserem YouTube-Kanal und der Blick auf die Weihnachtswoche.<br><br>Viel Spaß beim Lesen<br>Divi")

def uns(u):
    return u

items = [
    ("GENERAL MILLS", "General Mills holt einen neuen Marketingchef: Was Kraft Heinz mit 700 Millionen Dollar vorgemacht hat",
     "general-mills-ben-irby-marketingchef-kraft-heinz",
     f"{B}/assets/magazin/general-mills-ben-irby-foto.jpg",
     "Ben Irby, künftiger Marketingchef von General Mills",
     "Cheerios, Pillsbury und Betty Crocker: General Mills stellt sein Marketing neu auf, mitten in einer Absatzflaute. "
     "Was Studien über Werbung in schwachen Zeiten sagen und wie weit Kraft Heinz mit seiner Offensive ist, zeigt der Vergleich."),
    ("NEXANS", "Nexans kauft den Kabelhersteller Viakable: Warum die Aktie ein Fünftel verliert, obwohl der Markt boomt",
     "nexans-viakable-uebernahme-kabelmarkt-prysmian-nkt",
     f"{B}/assets/magazin/nexans-aurora-jansz-io-aufmacher.jpg",
     "Das Kabelverlegeschiff Nexans Aurora vor der Küste Westaustraliens",
     "Der französische Kabelkonzern übernimmt Viakable aus Mexiko für 4,4 Milliarden Dollar und finanziert das mit einer Kapitalerhöhung. "
     "Die Börse ist skeptisch, der Markt für Kabel wächst trotzdem. Dazu ein Blick auf das Schiff Aurora und auf das, was Nexans sonst macht."),
    ("EQUINOR", "Equinor: Braucht Europa diesen Konzern?",
     "equinor-europas-gasanker",
     f"{B}/assets/magazin/equinor-europas-gasanker-aufmacher.jpg",
     "Zwei Equinor-Mitarbeiter in Schutzkleidung an einer Anlage an der norwegischen Küste",
     "Norwegen liefert fast ein Drittel des Gases, das die EU importiert, und Equinor ist einer der wichtigsten Produzenten des Landes. "
     "Die Ölpreise fallen, die Dividende ist durch den Cashflow gedeckt, folgt aber dem Rohstoffzyklus. Ein Blick auf die Frage, ob Europa auf den Konzern angewiesen ist."),
]

def item(n, tag, title, slug, img, alt, text):
    u = f"{B}/news/{slug}/"
    im = f'<a href="{u}"><img src="{img}" width="544" alt="{alt}" style="display:block;width:100%;max-width:544px;height:auto;border:0;"></a>'
    return (f'<tr><td style="padding:0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="padding:26px 0 0 0;">{im}'
            f'<div style="font-size:12px;font-weight:bold;color:#2f9e5b;letter-spacing:1px;padding-top:16px;">{n} · {tag}</div>'
            f'<div style="font-size:21px;font-weight:bold;line-height:1.3;padding:6px 0 0 0;color:#14202b;">{title}</div>'
            f'<div style="font-size:16px;line-height:1.55;color:#33414d;padding-top:10px;">{text}</div>'
            f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:16px;"><tr><td style="background:#2f9e5b;border-radius:22px;"><a href="{u}" style="display:inline-block;padding:11px 24px;color:#ffffff;font-weight:bold;font-size:15px;text-decoration:none;">Mehr dazu</a></td></tr></table>'
            f'</td></tr><tr><td style="padding-top:26px;border-bottom:1px solid #dfe5ea;font-size:0;line-height:0;">&nbsp;</td></tr></table></td></tr>')

youtube = (f'<tr><td style="padding:22px 28px 0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef7f1;border:1px solid #cfe6d8;border-radius:10px;">'
           f'<tr><td style="padding:16px 18px 0 18px;"><table role="presentation" cellpadding="0" cellspacing="0"><tr>'
           f'<td style="vertical-align:middle;padding-right:12px;"><a href="{YT_ABO}"><img src="{B}/assets/newsletter/icons/youtube-gross.png" width="42" height="30" alt="YouTube" style="display:block;border:0;"></a></td>'
           f'<td style="vertical-align:middle;"><div style="font-size:12px;font-weight:bold;color:#2f9e5b;letter-spacing:1px;">NEU AUF YOUTUBE</div>'
           f'<div style="font-size:19px;font-weight:bold;line-height:1.3;color:#14202b;">Neu auf YouTube: Der 7-Punkte-Check</div></td></tr></table></td></tr>'
           f'<tr><td style="padding:14px 18px 0 18px;"><a href="{VID}"><img src="{VID_BILD}" width="506" alt="Accenture im 7-Punkte-Check: 19 von 21 Punkten (Video)" style="display:block;width:100%;max-width:506px;height:auto;border:0;border-radius:6px;"></a>'
           f'<div style="font-size:15px;font-weight:bold;line-height:1.4;color:#14202b;padding-top:10px;"><a href="{VID}" style="color:#14202b;text-decoration:none;">&#9654; Accenture im 7-Punkte-Check: 19 von 21 Punkten</a></div></td></tr>'
           f'<tr><td style="padding:8px 18px 18px 18px;">'
           f'<div style="font-size:15px;line-height:1.55;color:#33414d;">Sieben Kriterien, bis zu 21 Punkte: Umsatz, Dividende, Free Cashflow und Schulden, in wenigen Minuten erklärt. Abonniere den Kanal, dann verpasst du keine Folge.</div>'
           f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:14px;"><tr>'
           f'<td style="background:#ff0000;border-radius:22px;"><a href="{VID}" style="display:inline-block;padding:10px 16px;color:#ffffff;font-weight:bold;font-size:14px;text-decoration:none;white-space:nowrap;">Video ansehen</a></td>'
           f'<td style="width:10px;">&nbsp;</td>'
           f'<td style="border:2px solid #ff0000;border-radius:22px;background:#ffffff;"><a href="{YT}" style="display:inline-block;padding:8px 14px;color:#ff0000;font-weight:bold;font-size:14px;text-decoration:none;white-space:nowrap;">Kanal ansehen</a></td>'
           f'</tr></table></td></tr></table></td></tr>')

UA = f"{B}/aktien-hub/"
days = [("Montag, 21.12.", "Analog Devices zahlt eine Dividende von 1,10 US-Dollar aus, Tapestry 0,4625 US-Dollar."),
        ("Dienstag, 22.12.", "SEI Investments geht ex Dividende, die Auszahlung folgt später."),
        ("Mittwoch, 23.12.", "Cincinnati Financial geht ex Dividende (0,94 US-Dollar)."),
        ("Donnerstag, 24.12.", "Heiligabend: Die Börsen schließen früher. Global Payments und Garmin zahlen ihre Dividenden aus."),
        ("Freitag, 25.12.", "Feiertag, die Börsen sind geschlossen.")]
rows = "".join(f'<tr><td style="padding:8px 8px 8px 0;border-bottom:1px solid #dfe5ea;vertical-align:top;font-weight:bold;width:120px;">{d}</td><td style="padding:8px 0;border-bottom:1px solid #dfe5ea;vertical-align:top;">{t}</td></tr>' for d, t in days)
ausb = (f'<tr><td style="padding:0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="padding:26px 0 0 0;">'
        f'<a href="{UA}"><img src="https://images.unsplash.com/photo-1598647739008-ce58845e644b?ixlib=rb-4.1.0&amp;w=1088&amp;h=612&amp;fit=crop&amp;crop=entropy&amp;q=80&amp;fm=jpg" width="544" alt="Fernglas vor einer Stadtkulisse" style="display:block;width:100%;max-width:544px;height:auto;border:0;"></a>'
        f'<div style="font-size:12px;font-weight:bold;color:#2f9e5b;letter-spacing:1px;padding-top:16px;">4 · AUSBLICK</div>'
        f'<div style="font-size:21px;font-weight:bold;line-height:1.3;padding:6px 0 10px 0;color:#14202b;">Die Weihnachtswoche</div>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:15px;line-height:1.5;color:#33414d;">{rows}</table>'
        f'</td></tr><tr><td style="padding-top:26px;border-bottom:1px solid #dfe5ea;font-size:0;line-height:0;">&nbsp;</td></tr></table></td></tr>')

mid = f'<tr><td style="padding:18px 28px 0 28px;font-size:16px;line-height:1.55;">{intro}</td></tr>'
foot = re.sub(r'Fotos: .*?<br>', 'Fotos: Nexans und General Mills (Pressebilder), Dividenden-Rechner.de, Unsplash.<br>', foot, count=1, flags=re.S)
html = head + mid + youtube + "".join(item(i + 1, *x) for i, x in enumerate(items)) + ausb + foot
open('newsletter-archiv/2026-12-20-wochenende.html', 'w', encoding='utf-8').write(html)
print(len(html))
