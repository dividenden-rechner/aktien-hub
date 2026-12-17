"""Repariert ASCII-Umschreibungen (ae/oe/ue/ss) in deutschen Fliesstexten.

Der Kurzmeldungs-Bot schreibt gelegentlich "Geschaeftszahlen", "waehrend", "Fuer".
Ersetzt werden nur eindeutige Wortstaemme; Links, Bildpfade und Kommentare bleiben unberuehrt.
"""
import re

STAEMME = {
 "fuer":"für","gebuehr":"gebühr","waehr":"währ","rueck":"rück","geschaeft":"geschäft","zusaetz":"zusätz","hoeher":"höher","hoeh":"höh",
 "erhoeh":"erhöh","veraender":"veränder","aender":"änder","aktionaer":"aktionär","kuend":"künd","ertraeg":"erträg","erloes":"erlös",
 "behoerd":"behörd","verfuegb":"verfügb","verfuegt":"verfügt","staerk":"stärk","stuetz":"stütz","vollstaendig":"vollständig",
 "spuerbar":"spürbar","taetig":"tätig","belaeuft":"beläuft","bestaetig":"bestätig","praesenz":"präsenz","fruehe":"frühe","fruehzeit":"frühzeit",
 "haelt":"hält","gegenueber":"gegenüber","primaer":"primär","uebertr":"übertr","ausschuettung":"ausschüttung","saemtlich":"sämtlich",
 "jaehrlich":"jährlich","vierteljaehr":"vierteljähr","mehrjaehr":"mehrjähr","langjaehr":"langjähr","groess":"größ","veroeffentlich":"veröffentlich",
 "fuehr":"führ","koenn":"könn","muess":"müss","juengst":"jüngst","flexibilitaet":"flexibilität","gemaess":"gemäß","bewaeltig":"bewältig",
 "spaet":"spät","verhaeltnis":"verhältnis","naeher":"näher","naechst":"nächst","bemuehung":"bemühung","gruend":"gründ","regulaer":"regulär",
 "planmaessig":"planmäßig","kapazitaet":"kapazität","ergaenz":"ergänz","generalsekretaer":"generalsekretär","europaeisch":"europäisch",
 "erfuell":"erfüll","enthaelt":"enthält","ermoechtig":"ermächtig","verlaenger":"verlänger","aussergewoehn":"außergewöhn","foerder":"förder",
 "ablaeufe":"abläufe","abhaengig":"abhängig","verlaesst":"verlässt","schuettung":"schüttung","handelsplaetz":"handelsplätz","zwoelf":"zwölf",
 "fuenf":"fünf","kuerz":"kürz","kuenft":"künft","kuenstlich":"künstlich","guenstig":"günstig","beguenstig":"begünstig","endgueltig":"endgültig",
 "zustaendig":"zuständig","geraet":"gerät","haengt":"hängt","knuepft":"knüpft","schwaeche":"schwäche","erklaer":"erklär","eingeloest":"eingelöst",
 "einloes":"einlös","zufluess":"zuflüss","faelligkeit":"fälligkeit","vermoegen":"vermögen","unzulaessig":"unzulässig","annaehernd":"annähernd",
 "wertschoepf":"wertschöpf","gespraech":"gespräch","unabhaengig":"unabhängig","kanaend":"kanad","massnahme":"maßnahme","einbusse":"einbuße",
 "schliesst":"schließt","ausserhalb":"außerhalb","ausserdem":"außerdem","uebrig":"übrig","preiserhoeh":"preiserhöh","rueckgang":"rückgang",
 "praesident":"präsident","aeusser":"äußer","tochtergesellschaft":"tochtergesellschaft","toechter":"töchter","einschraenk":"einschränk",
 "loesung":"lösung","moeglich":"möglich","koennte":"könnte","wuerde":"würde","wuerden":"würden","duerfte":"dürfte","gruen":"grün","ueberzeug":"überzeug",
 "schaetz":"schätz","waehl":"wähl","maerkte":"märkte","markt":"markt","laender":"länder","verkaeufe":"verkäufe","kaeufe":"käufe","umsaetze":"umsätze",
 "gewinnbeteiligung":"gewinnbeteiligung","bestaend":"beständ","stabilitaet":"stabilität","qualitaet":"qualität","aktivitaet":"aktivität","liquiditaet":"liquidität",
 "kapitalrueck":"kapitalrück","zurueck":"zurück","aktienrueck":"aktienrück","schuldenrueck":"schuldenrück","wertpapierrueck":"wertpapierrück",
}
_STAEMME = {k:v for k,v in STAEMME.items() if k!=v}
_RX = re.compile("|".join(sorted(map(re.escape,_STAEMME),key=len,reverse=True)), re.I)
_UEBER = re.compile(r"\b(ue|Ue|UE)ber")
_GESCHUETZT = re.compile(r"(\]\([^)]*\)|<!--.*?-->|\(/[^)\s]*\)|https?://\S+|assets/\S+|\{\{logo:[^}]*\}\})", re.S)

def _ersetze(m):
    w=m.group(0); neu=_STAEMME[w.lower()]
    if w.isupper() and len(w)>2: return neu.upper()
    return neu[0].upper()+neu[1:] if w[0].isupper() else neu

def fix_text(t):
    teile=_GESCHUETZT.split(t)
    for i in range(0,len(teile),2):
        teile[i]=_UEBER.sub(lambda m: {"ue":"ü","Ue":"Ü","UE":"Ü"}[m.group(1)]+"ber",_RX.sub(_ersetze,teile[i]))
    return "".join(teile)

def fix_artikel(s):
    """Ganze Markdown-Datei: Front Matter nur title/description, Rest der Datei ganz."""
    if not s.startswith("---"): return fix_text(s)
    kopf,_,rest=s[3:].partition("\n---\n")
    zeilen=[]
    for z in kopf.split("\n"):
        if re.match(r"(title|description|story_text|story_kopf|image_alt):",z): z=fix_text(z)
        zeilen.append(z)
    return "---"+"\n".join(zeilen)+"\n---\n"+fix_text(rest)
