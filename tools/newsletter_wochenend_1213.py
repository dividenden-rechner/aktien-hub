"""Wochenendnotizen 13.12.2026: baut newsletter-archiv/2026-12-13-wochenende.html (Vorlage: Ausgabe vom 06.12.)."""
import re

src = open('newsletter-archiv/2026-12-06-wochenende.html', encoding='utf-8').read()
head = src[:src.find('<tr><td style="padding:18px 28px 0')]
head = head.replace('Sonntag, 6. Dezember 2026', 'Sonntag, 13. Dezember 2026')
foot = src[src.find('<tr><td style="padding:24px 28px 8px 28px'):]
foot = re.sub(r'Fotos: .*?<br>', 'Fotos: Mina Rad, Trent Haddock, Jack Lee, Ansia Lasa (alle Unsplash).<br>', foot, count=1, flags=re.S)

B = 'https://www.dividenden-rechner.de'
YT = 'https://www.youtube.com/@dividenden-rechner'
YT_ABO = YT + '?sub_confirmation=1'

# YouTube-Symbol in der Fußzeile neben Instagram
ig_end = '<span style="padding-left:8px;color:#5d6b78;">@dividenden.rechner</span>'
assert ig_end in foot
foot = foot.replace(ig_end, ig_end +
    f'<a href="{YT}" style="text-decoration:none;"><img src="{B}/assets/newsletter/icons/youtube.png" width="32" height="32" alt="YouTube" style="border:0;vertical-align:middle;margin-left:14px;"></a>'
    '<span style="padding-left:8px;color:#5d6b78;">YouTube</span>')

intro = ("Hallo zusammen,<br><br>zwei Konzerne, die um den Abnehmmarkt ringen, ein Tabakhändler, der seit 56 Jahren die Dividende erhöht und jetzt ins Wanken gerät, "
         "ein Vermieter von Supermärkten mit über 7 Prozent Rendite, und am Donnerstag entscheiden EZB und Bank of England. "
         "Drei Geschichten und der Ausblick auf die neue Woche.<br><br>"
         "Und eine Neuigkeit in eigener Sache: Den Dividenden-Rechner gibt es jetzt auch auf YouTube.<br><br>Viel Spaß beim Lesen<br>Divi")

def uns(u):
    return re.sub(r'&w=\d+&h=\d+', '&w=1088&h=612', u).split('?')[0] + '?' + 'ixlib=rb-4.1.0&amp;w=1088&amp;h=612&amp;fit=crop&amp;crop=entropy&amp;q=80&amp;fm=jpg'

items = [
    ("ABNEHMMARKT", "Wegovy-Pille liegt vorn, Foundayo holt auf",
     "novo-nordisk-eli-lilly-abnehm-tabletten-pipeline-vergleich-innovation-day",
     f"{B}/assets/newsletter/wegovy-foundayo-verschreibungen.jpg",
     "Packungen der Wegovy-Pille und von Foundayo vor einem Chart der wöchentlichen Verschreibungen in den USA",
     "Seit Januar gibt es die Abnehmspritze als Tablette, und Novo Nordisk war als Erster im Regal. Die Wegovy-Pille wird in den USA noch immer mehr als doppelt so oft verschrieben wie Lillys Foundayo. "
     "Bei neuen Patienten rückt Lilly aber Woche für Woche näher, und seit Freitag darf Foundayo auch gegen Diabetes verordnet werden. Wer am Ende vorn liegt, entscheidet die Pipeline."),
    ("UNIVERSAL CORP.", "Muss der Dividendenkönig kürzen?",
     "universal-corp-dividendenkoenig-dividende-kuerzung-tabakhaendler",
     f"{B}/assets/magazin/universal-corp-dividendenkoenig-dividende-kuerzung-tabakhaendler-foto.jpg",
     "Tabakpflanzen auf einem Feld, große gelbgrüne Blätter in Nahaufnahme",
     "Seit 56 Jahren erhöht ein Tabakhändler aus Virginia jedes Jahr seine Dividende. Er kauft Rohtabak bei Bauern in über 30 Ländern und beliefert die großen Zigarettenkonzerne. "
     "Doch der Gewinn trägt die Ausschüttung kaum noch, und zwei Kunden halten die Fäden in der Hand."),
    ("SUPERMARKET INCOME REIT", "Über 7 Prozent, weil jeder einkaufen muss",
     "supermarket-income-reit-dividende-supermarkt-immobilien-england",
     uns("https://images.unsplash.com/photo-1670684684445-a4504dca0bbc"),
     "Supermarktgang mit Snacks in London",
     "Eingekauft wird immer, ob die Wirtschaft boomt oder nicht. Darauf setzt ein Londoner Vermieter, dem mehr als 130 Supermärkte von Tesco bis Carrefour gehören. "
     "Die Rendite wirkt wie ein Geschenk. Der Vergleich mit Realty Income und Agree zeigt, wo der Haken liegt."),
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

# YouTube-Kasten: direkt unter der Einleitung, gut sichtbar
VID = 'https://www.youtube.com/watch?v=Minpl-yvHj8'
VID_BILD = 'https://i.ytimg.com/vi/Minpl-yvHj8/maxresdefault.jpg'
youtube = (f'<tr><td style="padding:22px 28px 0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef7f1;border:1px solid #cfe6d8;border-radius:10px;">'
           f'<tr><td style="padding:16px 18px 0 18px;"><table role="presentation" cellpadding="0" cellspacing="0"><tr>'
           f'<td style="vertical-align:middle;padding-right:12px;"><a href="{YT_ABO}"><img src="{B}/assets/newsletter/icons/youtube-gross.png" width="42" height="30" alt="YouTube" style="display:block;border:0;"></a></td>'
           f'<td style="vertical-align:middle;"><div style="font-size:12px;font-weight:bold;color:#2f9e5b;letter-spacing:1px;">NEU AUF YOUTUBE</div>'
           f'<div style="font-size:19px;font-weight:bold;line-height:1.3;color:#14202b;">Der 7-Punkte-Check</div></td></tr></table></td></tr>'
           f'<tr><td style="padding:14px 18px 0 18px;"><a href="{VID}"><img src="{VID_BILD}" width="506" alt="Philip Morris im Sieben-Punkte-Check: Was taugt die Aktie nach dem Umbau? (Video)" style="display:block;width:100%;max-width:506px;height:auto;border:0;border-radius:6px;"></a>'
           f'<div style="font-size:15px;font-weight:bold;line-height:1.4;color:#14202b;padding-top:10px;"><a href="{VID}" style="color:#14202b;text-decoration:none;">&#9654; Philip Morris im Sieben-Punkte-Check: Was taugt die Aktie nach dem Umbau?</a></div></td></tr>'
           f'<tr><td style="padding:8px 18px 18px 18px;">'
           f'<div style="font-size:15px;line-height:1.55;color:#33414d;">Eine Aktie, sieben Kriterien, bis zu 21 Punkte: Umsatz, Dividende, Free Cashflow und Schulden, in wenigen Minuten erklärt. '
           f'Abonniere den Kanal, dann verpasst du keine Folge.</div>'
           f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:14px;"><tr>'
           f'<td style="background:#ff0000;border-radius:22px;"><a href="{VID}" style="display:inline-block;padding:10px 16px;color:#ffffff;font-weight:bold;font-size:14px;text-decoration:none;white-space:nowrap;">Video ansehen</a></td>'
           f'<td style="width:10px;">&nbsp;</td>'
           f'<td style="border:2px solid #ff0000;border-radius:22px;background:#ffffff;"><a href="{YT_ABO}" style="display:inline-block;padding:8px 14px;color:#ff0000;font-weight:bold;font-size:14px;text-decoration:none;white-space:nowrap;">Kanal abonnieren</a></td>'
           f'</tr></table></td></tr></table></td></tr>')

UA = f"{B}/news/wochenausblick-14-bis-18-dezember-2026/"
days = [("Montag", "Oracle nach US-Börsenschluss, der Prüfstein für das KI-Geschäft. In Florida beginnt der G20-Gipfel."),
        ("Dienstag", "Kaum Unternehmenszahlen, der G20-Gipfel geht in den zweiten Tag."),
        ("Mittwoch", "Der Hausbauer Lennar und Nordson melden, in Frankfurt beginnt die Sitzung des EZB-Rats."),
        ("Donnerstag", "Der Tag der Woche: um 13 Uhr die Bank of England, um 14:15 Uhr die EZB, dazu der ifo-Index, General Mills und Accenture, am Abend Nike und Micron."),
        ("Freitag", "Darden und Carnival, die Bank of Japan und der große Verfallstag an den US-Börsen.")]
rows = "".join(f'<tr><td style="padding:8px 8px 8px 0;border-bottom:1px solid #dfe5ea;vertical-align:top;font-weight:bold;width:96px;">{d}</td><td style="padding:8px 0;border-bottom:1px solid #dfe5ea;vertical-align:top;">{t}</td></tr>' for d, t in days)
ausb = (f'<tr><td style="padding:0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="padding:26px 0 0 0;">'
        f'<a href="{UA}"><img src="https://images.unsplash.com/photo-1598647739008-ce58845e644b?ixlib=rb-4.1.0&amp;w=1088&amp;h=612&amp;fit=crop&amp;crop=entropy&amp;q=80&amp;fm=jpg" width="544" alt="Fernglas vor einer Stadtkulisse" style="display:block;width:100%;max-width:544px;height:auto;border:0;"></a>'
        f'<div style="font-size:12px;font-weight:bold;color:#2f9e5b;letter-spacing:1px;padding-top:16px;">4 · AUSBLICK</div>'
        f'<div style="font-size:21px;font-weight:bold;line-height:1.3;padding:6px 0 10px 0;color:#14202b;">Die Woche der Notenbanken</div>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:15px;line-height:1.5;color:#33414d;">{rows}</table>'
        f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:16px;"><tr><td style="background:#2f9e5b;border-radius:22px;"><a href="{UA}" style="display:inline-block;padding:11px 24px;color:#ffffff;font-weight:bold;font-size:15px;text-decoration:none;">Zum Wochenausblick</a></td></tr></table>'
        f'</td></tr><tr><td style="padding-top:26px;border-bottom:1px solid #dfe5ea;font-size:0;line-height:0;">&nbsp;</td></tr></table></td></tr>')

mid = f'<tr><td style="padding:18px 28px 0 28px;font-size:16px;line-height:1.55;">{intro}</td></tr>'
html = head + mid + youtube + "".join(item(i + 1, *x) for i, x in enumerate(items)) + ausb + foot
open('newsletter-archiv/2026-12-13-wochenende.html', 'w', encoding='utf-8').write(html)
print(len(html))
