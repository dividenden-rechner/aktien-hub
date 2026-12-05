import re
src=open('newsletter-archiv/2026-11-29-marktbrief.html').read()
head=src[:src.find('<tr><td style="padding:18px 28px 0')]
head=head.replace('Sonntag, 29. November 2026','Sonntag, 6. Dezember 2026')
foot=src[src.find('<tr><td style="padding:24px 28px 8px 28px'):]
foot=re.sub(r'Fotos: .*?<br>','Fotos: Karte Dividenden-Rechner.de, Bier-Bild KI-generiert, paws and prints (Unsplash), Ansia Lasa (Unsplash).<br>',foot,count=1,flags=re.S)
B='https://www.dividenden-rechner.de'
intro=("Hallo zusammen,<br><br>ein Kontinent, der auf der Karte Trump gehört und im Hafen China, eine Branche, die Bier mit Aperol mischt, "
"ein Schokoladenkonzern, der Proteinriegel kauft, und am Mittwoch die Fed. Drei Geschichten, der Rückblick auf die Woche und der Ausblick auf die neue.<br><br>Viel Spaß beim Lesen<br>Divi")
UNS="https://images.unsplash.com/photo-1759167632930-298bca6b4268?ixlib=rb-4.1.0&amp;w=1088&amp;h=612&amp;fit=crop&amp;crop=entropy&amp;q=80&amp;fm=jpg"
items=[
("LATEINAMERIKA","Ist Trumps Monroe-Doktrin fast am Ziel?","monroe-doktrin-lateinamerika-brasilien-trump","assets/magazin/monroe-lateinamerika-trump-karte.jpg","Karte von Lateinamerika: Einstufung der Regierungen nach ihrer Nähe zu Donald Trump",
 "Auf der Karte sieht es nach einem Sieg aus: Fast ganz Lateinamerika steht politisch hinter Washington, nur Brasilien, Kuba und Nicaragua halten dagegen. Dann folgt der Blick in den Hafen von Chancay, in die Kupferminen Chiles und nach Brüssel. Dort wird offenbar eine ganz andere Landkarte gezeichnet."),
("MOLSON COORS","Brauereien suchen nach dem neuen Geschäft","bier-mit-schuss-biercocktails-molson-coors","assets/magazin/bier-mit-schuss-biercocktails-molson-coors-foto.jpg","Flasche Bier mit Aperol, Eis und Zitronenscheibe auf einem Holztisch im Biergarten (KI-Bild)",
 "Erst wurde weniger geraucht, dann weniger getrunken. Die Tabakkonzerne haben ihren Ersatz in Erhitzern und Nikotinbeuteln gefunden, die Brauer suchen noch. Ihre jüngste Idee kommt mit Eis und Zitrone aus dem Biergarten: Bier mit Schuss."),
("HERSHEY","Hershey kauft Protein, und der Mars-Chef sitzt bei Novo Nordisk am Tisch","glp1-snacks-mars-weihrauch-novo-nordisk",None,"Regale mit Süßigkeiten und Snacks im Supermarkt",
 "Wer mit der Abnehmspritze lebt, kauft offenbar weniger Schokolade und Chips. Hershey antwortet mit einem Milliarden-Zukauf: einem Hersteller von Proteinriegeln. Und beim Hersteller des Medikaments sitzt ein Mann aus der Süßwarenbranche mit am Tisch."),
]
def item(n,tag,title,slug,img,alt,text):
    u=f"{B}/news/{slug}/"
    if img is None: im=f'<a href="{u}"><img src="{UNS}" width="544" alt="{alt}" style="display:block;width:100%;max-width:544px;height:auto;border:0;"></a>'
    else: im=f'<a href="{u}"><img src="{B}/{img}" width="544" alt="{alt}" style="display:block;width:100%;max-width:544px;height:auto;border:0;"></a>'
    return (f'<tr><td style="padding:0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="padding:26px 0 0 0;">{im}'
    f'<div style="font-size:12px;font-weight:bold;color:#2f9e5b;letter-spacing:1px;padding-top:16px;">{n} · {tag}</div>'
    f'<div style="font-size:21px;font-weight:bold;line-height:1.3;padding:6px 0 0 0;color:#14202b;">{title}</div>'
    f'<div style="font-size:16px;line-height:1.55;color:#33414d;padding-top:10px;">{text}</div>'
    f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:16px;"><tr><td style="background:#2f9e5b;border-radius:22px;"><a href="{u}" style="display:inline-block;padding:11px 24px;color:#ffffff;font-weight:bold;font-size:15px;text-decoration:none;">Mehr dazu</a></td></tr></table>'
    f'</td></tr><tr><td style="padding-top:26px;border-bottom:1px solid #dfe5ea;font-size:0;line-height:0;">&nbsp;</td></tr></table></td></tr>')
UA=f"{B}/news/wochenausblick-7-bis-11-dezember-2026/"
rueck=(f'<tr><td style="padding:0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="padding:26px 0 0 0;">'
 f'<div style="font-size:12px;font-weight:bold;color:#2f9e5b;letter-spacing:1px;">4 · RÜCKBLICK</div>'
 f'<div style="font-size:21px;font-weight:bold;line-height:1.3;padding:6px 0 0 0;color:#14202b;">Ruhig gestartet, am Freitag der Rutsch</div>'
 f'<div style="font-size:16px;line-height:1.55;color:#33414d;padding-top:10px;">Ein Arbeitsmarktbericht mit 6.000 abgebauten Stellen und Zweifel an den Umsatzzielen von OpenAI drückten die Nasdaq am Freitag um 2,4 Prozent, Nvidia verlor knapp 8 Prozent. Über die fünf Tage blieben die US-Indizes trotzdem ungefähr auf dem Stand vom Vorfreitag, der Dow Jones schloss bei 50.761 Punkten.</div>'
 f'</td></tr><tr><td style="padding-top:26px;border-bottom:1px solid #dfe5ea;font-size:0;line-height:0;">&nbsp;</td></tr></table></td></tr>')
days=[("Montag","Ruhiger Start, nach US-Börsenschluss der Hausbauer Toll Brothers."),
("Dienstag","AutoZone vor Börsenbeginn, nach Börsenschluss Lululemon, Casey's und Synopsys."),
("Mittwoch","Der Tag der Woche: Campbell vor Börsenbeginn, um 20 Uhr die Fed, danach Broadcom und Adobe."),
("Donnerstag","US-Inflation um 14:30 Uhr, Birkenstock am Morgen, am Abend Costco."),
("Freitag","Nach Fed und Inflation vermutlich ruhiger, Oracle meldet erst am 14. Dezember.")]
rows="".join(f'<tr><td style="padding:8px 8px 8px 0;border-bottom:1px solid #dfe5ea;vertical-align:top;font-weight:bold;width:96px;">{d}</td><td style="padding:8px 0;border-bottom:1px solid #dfe5ea;vertical-align:top;">{t}</td></tr>' for d,t in days)
ausb=(f'<tr><td style="padding:0 28px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="padding:26px 0 0 0;">'
 f'<a href="{UA}"><img src="https://images.unsplash.com/photo-1598647739008-ce58845e644b?ixlib=rb-4.1.0&amp;w=1088&amp;h=612&amp;fit=crop&amp;crop=entropy&amp;q=80&amp;fm=jpg" width="544" alt="Fernglas vor einer Stadtkulisse" style="display:block;width:100%;max-width:544px;height:auto;border:0;"></a>'
 f'<div style="font-size:12px;font-weight:bold;color:#2f9e5b;letter-spacing:1px;padding-top:16px;">5 · AUSBLICK</div>'
 f'<div style="font-size:21px;font-weight:bold;line-height:1.3;padding:6px 0 10px 0;color:#14202b;">Die Woche der Fed</div>'
 f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:15px;line-height:1.5;color:#33414d;">{rows}</table>'
 f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:16px;"><tr><td style="background:#2f9e5b;border-radius:22px;"><a href="{UA}" style="display:inline-block;padding:11px 24px;color:#ffffff;font-weight:bold;font-size:15px;text-decoration:none;">Zum Wochenausblick</a></td></tr></table>'
 f'</td></tr><tr><td style="padding-top:26px;border-bottom:1px solid #dfe5ea;font-size:0;line-height:0;">&nbsp;</td></tr></table></td></tr>')
mid=f'<tr><td style="padding:18px 28px 0 28px;font-size:16px;line-height:1.55;">{intro}</td></tr>'
html=head+mid+"".join(item(i+1,*x) for i,x in enumerate(items))+rueck+ausb+foot
open('newsletter-archiv/2026-12-06-wochenende.html','w').write(html)
print(len(html))
