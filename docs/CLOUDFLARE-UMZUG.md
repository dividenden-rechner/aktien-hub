# Umzug auf Cloudflare (Nameserver) und Schutz vor Zugriffen aus China

Stand 28.12.2026. Ziel: Die Domain läuft über Cloudflare (Schutz, Cache, Firewall), der Webspace bleibt bei Strato. Erst danach startet die Werbung. Die Steuernummer ist die Voraussetzung für den Werbestart, der Umzug selbst hängt nicht daran.

Was im Repo schon passt: Die Worker (Konto, Newsletter, FMP-Proxy, SEC) laufen auf `*.workers.dev` und sind von der Domain unabhängig. `data/live.json` hat `domain_neu` auf `https://www.dividenden-rechner.de/`. Der Deploy geht per SFTP an Strato (`tools/deploy_strato.py`, Secrets `STRATO_SFTP_HOST`, `STRATO_SFTP_USER`, `STRATO_SFTP_PASS`).

## A. Vorbereitung (vor der Umstellung, nichts ändert sich dabei)

1. **Alle bestehenden DNS-Einträge sichern.** Bei Strato unter Domainverwaltung die Einträge der Domain aufschreiben oder als Screenshot sichern: A/AAAA für `@` und `www`, alle MX, alle TXT (SPF, DKIM, DMARC, Google-Bestätigung, AdSense), alle CNAME. Cloudflare liest sie beim Anlegen der Zone meist automatisch ein. Danach Zeile für Zeile vergleichen.
2. **SFTP-Host prüfen.** Steht in `STRATO_SFTP_HOST` der Domainname (`dividenden-rechner.de`) oder ein Strato-Servername (zum Beispiel `ssh.strato.de`)? Läuft der Name über die Domain, würde der Deploy nach der Umstellung an Cloudflare scheitern, weil Cloudflare kein SFTP durchlässt. Dann den Servernamen von Strato eintragen oder einen Eintrag `sftp.dividenden-rechner.de` anlegen, der auf die Strato-IP zeigt und **DNS only** (graue Wolke) ist.
3. **Mail prüfen.** Die MX-Einträge (Strato-Postfächer) müssen mit in die Cloudflare-Zone und bleiben **DNS only**. Dazu SPF (ein einziger TXT-Eintrag, `include` für Strato und Brevo), die Brevo-DKIM-Einträge und der DMARC-Eintrag für `newsletter@dividenden-rechner.de`. Fehlt einer, landen Newsletter im Spam.
4. **TTL senken.** Bei Strato die TTL der A- und MX-Einträge einen Tag vorher auf 300 Sekunden stellen, falls das möglich ist. Dann geht ein Rückweg schnell.
5. **SSL bei Strato prüfen.** Die Seite muss unter `https://www.dividenden-rechner.de` mit gültigem Zertifikat laufen. Nur dann ist später der Modus „Full (strict)“ möglich.
6. **Eine Notiz mit den alten Nameservern von Strato** anlegen, für den Rückweg.

## B. Umstellung

1. Bei Cloudflare die Domain als Zone hinzufügen (Free-Tarif reicht). Die eingelesenen Einträge mit der Sicherung aus A.1 abgleichen.
2. Einstellungen je Eintrag:
   - `@` und `www` (A/CNAME auf den Strato-Webspace): **Proxied** (orange Wolke).
   - MX, SPF/DKIM/DMARC, alle TXT, `sftp`: **DNS only** (graue Wolke).
3. SSL/TLS: Modus **Full (strict)**, „Always use HTTPS“ an. Die Weiterleitung von `dividenden-rechner.de` auf `www` bleibt wie sie ist (nicht doppelt bei Strato und Cloudflare einrichten).
4. Bei Strato die Nameserver der Domain auf die zwei von Cloudflare genannten Nameserver umstellen. Das dauert meist 1 bis 24 Stunden.
5. Cloudflare meldet, wenn die Zone aktiv ist.

## C. Danach prüfen (am selben Tag)

1. `https://www.dividenden-rechner.de/`, `/aktien-hub/` und eine Magazin-Seite laden, Zertifikat und Weiterleitungen testen.
2. **Mail:** Testmail an und von einem Strato-Postfach, eine Newsletter-Testmail über Brevo (Spam-Prüfung).
3. **Deploy:** In GitHub unter Actions den Workflow „Seite auf Strato veröffentlichen“ per „Run workflow“ starten und prüfen, dass er grün durchläuft und die Änderung auf der Seite erscheint.
4. **Newsletter-Anmeldung und Konto** testen (Worker, Weiterleitung auf `/newsletter-bestaetigt/`).
5. `ads.txt`, `robots.txt` und `sitemap.xml` unter der Domain abrufbar? Search Console zeigt die Property weiter als bestätigt? Falls die Bestätigung per TXT lief, muss der Eintrag in Cloudflare vorhanden sein.
6. Caching: Magazin- und News-Seiten ändern sich oft. Für HTML „Respect existing headers“ lassen oder eine Cache-Regel mit kurzer Dauer anlegen, damit neue Artikel nicht stundenlang alt angezeigt werden. Bilder, JS, CSS und Logos dürfen lange im Cache bleiben.

## D. Regel für China

In Cloudflare unter Security > WAF > Custom rules eine Regel anlegen:

- Name: `China Challenge`
- Ausdruck: `(ip.geoip.country eq "CN")`
- Aktion: **Managed Challenge** (nicht Block, so kommen echte Menschen durch, Bots nicht)
- Ausnahme für geprüfte Bots, falls nötig: `and not cf.client.bot`

Zusätzlich: Security > Bots > **Bot Fight Mode** an. Nach ein paar Tagen unter Security > Events prüfen, wie viele Anfragen die Regel trifft und ob echte Besucher betroffen sind. Wer die Regel für Hongkong (`HK`) oder Taiwan (`TW`) braucht, ergänzt das bewusst. Diese zählen nicht zu `CN`.

## E. Rückweg

Fällt etwas aus (Mail, Deploy, Zertifikat): Bei Strato die alten Nameserver wieder eintragen. Mit der gesenkten TTL wirkt das binnen Minuten bis wenigen Stunden. Danach in Ruhe in Cloudflare korrigieren.

## F. Werbung

Erst starten, wenn die Steuernummer da ist **und** Abschnitt C ohne Fehler durch ist. Danach in AdSense Seite und `ads.txt` prüfen lassen, Einwilligungsbanner (CMP) testen.

## Was ich nicht selbst erledigen kann

Die Umstellung der Nameserver bei Strato und das Anlegen der Zone bei Cloudflare laufen über deine Zugänge. Ich kann dabei die Einträge abgleichen, wenn du sie mir als Text oder Screenshot zeigst, und die Tests aus C mit dir durchgehen.
