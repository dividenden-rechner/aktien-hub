/* Startanimation auf jeder Seite (einmal je Browser-Sitzung): Logo ploppt auf, dann zieht es in einer Bewegung nach links, waehrend der Schriftzug gleichzeitig nach rechts herausfaehrt. ?intro=1 erzwingt sie. */
(function () {
  try {
    if (/[?&]intro=1/.test(location.search)) sessionStorage.removeItem("introSeen");
    if (sessionStorage.getItem("introSeen") || document.getElementById("intro")) return;
    var s = document.querySelector('script[src*="assets/navigation.js"]'); if (!s) return;
    var root = new URL(s.getAttribute("src").split("assets/navigation.js")[0] || "./", location.href).href;
    var st = document.createElement("style");
    st.textContent = "#intro{position:fixed;inset:0;z-index:99999;background:#fff;display:flex;align-items:center;justify-content:center;animation:intro-out .45s ease 2.6s forwards;cursor:pointer;font-family:Inter,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}#intro .in{display:flex;align-items:center}#intro img{width:92px;height:92px;display:block;flex:none;transform:scale(0);animation:intro-pop .7s cubic-bezier(.2,1.5,.4,1) .15s forwards;position:relative;z-index:2;background:#fff;border-radius:50%}#intro .nm{display:block;overflow:hidden;white-space:nowrap;width:0;animation:intro-grow 1s cubic-bezier(.45,0,.2,1) .8s forwards}#intro .nm b{display:inline-block;font-size:34px;font-weight:700;color:#14202b;padding-left:18px;line-height:1.3;transform:translateX(-100%);animation:intro-slide 1s cubic-bezier(.45,0,.2,1) .8s forwards}#intro .nm b i{font-style:normal;color:#2f9e5b;font-weight:600}@keyframes intro-pop{to{transform:scale(1)}}@keyframes intro-grow{to{width:var(--w,420px)}}@keyframes intro-slide{to{transform:translateX(0)}}@keyframes intro-out{to{opacity:0;visibility:hidden}}@media(max-width:420px){#intro img{width:64px;height:64px}#intro .nm b{font-size:17px;padding-left:9px}}";
    document.head.appendChild(st);
    var el = document.createElement("div"); el.id = "intro"; el.setAttribute("aria-hidden", "true");
    el.innerHTML = '<div class="in"><img src="' + root + 'assets/logo-intro-v3.png" alt="" width="92" height="92"><span class="nm"><b>Dividenden-Rechner <i>Aktien-Hub</i></b></span></div>';
    document.body.insertBefore(el, document.body.firstChild);
    // Zielbreite = tatsaechliche Breite des Schriftzugs, damit Wachsen und Herausfahren gleichzeitig enden (kein Nachruckeln)
    var nm = el.querySelector(".nm"), nb = nm.querySelector("b");
    function mess() { nm.style.setProperty("--w", Math.ceil(nb.offsetWidth) + 1 + "px"); }
    mess(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(mess);
    var pre = document.getElementById("intro-pre"); if (pre) pre.remove();
    function fin() { var q = document.getElementById("intro-pre"); if (q) q.remove(); try { sessionStorage.setItem("introSeen", "1"); } catch (e) {} if (el.parentNode) el.parentNode.removeChild(el); if (st.parentNode) st.parentNode.removeChild(st); }
    el.addEventListener("click", fin);
    el.addEventListener("animationend", function (e) { if (e.animationName === "intro-out") fin(); });
    setTimeout(fin, 4000);
  } catch (e) {}
})();

/* Dreistrich-Menü für kleine Bildschirme. Ohne JavaScript bleibt die normale, scrollbare Menüzeile erhalten. */
(function () {
  var h = document.getElementById("hub-global-header"); if (!h) return;
  var inner = h.querySelector(".hub-nav-inner"), nav = h.querySelector(".hub-links"); if (!inner || !nav) return;
  if (!nav.id) nav.id = "hub-menu";
  var b = document.createElement("button");
  b.type = "button"; b.className = "hub-burger"; b.setAttribute("aria-label", "Menü öffnen"); b.setAttribute("aria-expanded", "false"); b.setAttribute("aria-controls", nav.id);
  b.innerHTML = "<span></span><span></span><span></span>";
  inner.insertBefore(b, nav); h.classList.add("hub-js");
  function set(o) { h.classList.toggle("hub-open", o); b.setAttribute("aria-expanded", String(o)); b.setAttribute("aria-label", o ? "Menü schließen" : "Menü öffnen"); }
  b.addEventListener("click", function () { set(!h.classList.contains("hub-open")); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && h.classList.contains("hub-open")) { set(false); b.focus(); } });
  document.addEventListener("click", function (e) { if (h.classList.contains("hub-open") && !h.contains(e.target)) set(false); });
  nav.addEventListener("click", function (e) { if (e.target.closest("a")) set(false); });
  window.addEventListener("resize", function () { if (window.innerWidth >= 1120) set(false); });
})();

/* App-Installation (PWA): Manifest ergänzen, falls die Seite keins hat, und Service Worker anmelden. */
(function () {
  try {
    var s = document.querySelector('script[src*="assets/navigation.js"]'); if (!s) return;
    var root = new URL(s.getAttribute("src").split("assets/navigation.js")[0] || "./", location.href).href;
    if (!document.querySelector('link[rel="manifest"]')) {
      var l = document.createElement("link"); l.rel = "manifest"; l.href = root + "manifest.webmanifest"; document.head.appendChild(l);
    }
    if ("serviceWorker" in navigator) navigator.serviceWorker.register(root + "sw.js", { scope: root }).catch(function () {});
  } catch (e) {}
})();

/* Unterseiten des Aktien-Hubs: Auswahlzeile oben (Märkte am Morgen, Energiemarkt, Wirtschaftsdaten, Rohstoffe, Wechselkurse, Aktien vergleichen).
   Auf der Startseite des Hubs steht sie fest im HTML, hier wird nur der Stil ergänzt; auf den Unterseiten wird sie unter die Brotkrumen gesetzt. */
(function () {
  try {
    var p = location.pathname.replace(/index\.html$/, "");
    var k = p.indexOf("/aktien-hub/"); if (k < 0) return;
    var rest = p.slice(k + 12).replace(/\/$/, "");
    var seiten = [["maerkte", "Märkte am Morgen"], ["energie-markt", "Energiemarkt"], ["wirtschaftsdaten", "Wirtschaftsdaten"], ["rohstoffe", "Rohstoffe"], ["wechselkurse", "Wechselkurse"], ["vergleich", "Aktien vergleichen"]];
    var aktiv = seiten.filter(function (s) { return s[0] === rest; })[0];
    if (rest !== "" && !aktiv) return;
    var st = document.createElement("style");
    st.textContent = ".hubnav{display:flex;flex-wrap:wrap;gap:2px 18px;margin:14px 0 6px;padding:0;border-bottom:1px solid #dfe5ea;font-family:inherit}.hubnav a{padding:7px 0;font-size:13px;font-weight:400;color:#5d6b78;text-decoration:none;border-bottom:2px solid transparent;margin-bottom:-1px;white-space:nowrap}.hubnav a:hover{color:#1a7a45}.hubnav a[aria-current=page]{color:#1a7a45;font-weight:600;border-bottom-color:#2f9e5b}";
    document.head.appendChild(st);
    function bau() {
      if (document.querySelector(".hubnav")) return;
      var base = p.slice(0, k + 12), nav = document.createElement("nav");
      nav.className = "hubnav"; nav.setAttribute("aria-label", "Bereiche des Aktien-Hubs");
      nav.innerHTML = seiten.map(function (s) { return '<a href="' + base + s[0] + '/"' + (aktiv && aktiv[0] === s[0] ? ' aria-current="page"' : "") + ">" + s[1] + "</a>"; }).join("");
      var kr = document.querySelector("main .crumbs");
      if (kr) kr.parentNode.insertBefore(nav, kr.nextSibling);
      else { var m = document.querySelector("main"); if (m) m.insertBefore(nav, m.firstChild); }
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bau); else bau();
  } catch (e) {}
})();
/* Wasserzeichen: kleines weisses Label "Dividenden-Rechner Aktien-Hub" auf jedem eigenen Diagramm (SVG-Diagramme, Chart.js-Canvas,
   eigene Artikelgrafiken *-grafik.png). Sitzt moeglichst in der Luecke zwischen Diagramm und Achsenbeschriftung (Jahre/Daten),
   sonst klein unten links im Diagramm. Faengt keine Klicks ab und passt sich bei Groessenaenderungen an. */
(function () {
  try {
    var s = document.querySelector('script[src*="assets/navigation.js"]'); if (!s) return;
    var root = new URL(s.getAttribute("src").split("assets/navigation.js")[0] || "./", location.href).href;
    if (/story-werkstatt/.test(location.pathname)) return;
    var st = document.createElement("style");
    st.textContent = ".wz-mark{position:absolute;z-index:1;display:flex;align-items:center;gap:4px;padding:2px 7px 2px 3px;background:#fff;border-radius:9px;box-shadow:0 0 0 1px rgba(20,32,43,.07);pointer-events:none;user-select:none;-webkit-user-select:none;opacity:.88;white-space:nowrap;font:600 10px/1.2 Inter,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#7a8794;letter-spacing:0}.wz-mark img{width:13px;height:13px;display:block;border-radius:50%}.wz-mark b{font-weight:600;color:#2f9e5b}@media(max-width:420px){.wz-mark{font-size:8px;gap:3px;padding:1px 5px 1px 2px;border-radius:7px;opacity:.8}.wz-mark img{width:10px;height:10px}}@media print{.wz-mark{opacity:.7}}";
    document.head.appendChild(st);
    var SEL = 'svg[role="img"][viewBox], canvas, img[src*="assets/magazin/"][src$="-grafik.png"]';
    var liste = [];
    /* Luecke zwischen Zeichenflaeche und unterster Textzeile (Achse) in Bildschirmkoordinaten suchen */
    function luecke(el, r) {
      if (el.tagName === "svg" || el.tagName === "SVG") {
        var tx = el.querySelectorAll("text"), maxB = -1, i, b;
        for (i = 0; i < tx.length; i++) { b = tx[i].getBoundingClientRect(); if (b.height && b.bottom > maxB) maxB = b.bottom; }
        if (maxB < 0 || maxB < r.top + r.height * 0.6) return null;
        var top = Infinity, l = Infinity, rr = -Infinity;
        for (i = 0; i < tx.length; i++) { b = tx[i].getBoundingClientRect(); if (b.height && b.bottom > maxB - 4) { top = Math.min(top, b.top); l = Math.min(l, b.left); rr = Math.max(rr, b.right); } }
        var fl = el.querySelectorAll("rect,path,line,polyline,polygon,circle"), unten = r.top, links = Infinity, rechts = -Infinity;
        for (i = 0; i < fl.length; i++) {
          b = fl[i].getBoundingClientRect();
          if (!b.width && !b.height) continue;
          if (b.height > r.height * 0.9 && b.width > r.width * 0.9) continue;
          if (b.bottom <= top + 0.5) { if (b.bottom > unten) unten = b.bottom; if (b.left < links) links = b.left; if (b.right > rechts) rechts = b.right; }
        }
        if (!isFinite(links)) { links = l; rechts = rr; }
        return { oben: unten, unten: top, links: links, rechts: rechts };
      }
      if (el.tagName === "CANVAS" && window.Chart && Chart.getChart) {
        var c = Chart.getChart(el); if (!c || !c.chartArea) return null;
        var ca = c.chartArea, sx = r.width / (c.width || r.width), sy = r.height / (c.height || r.height);
        var xs = c.scales && (c.scales.x || c.scales.xAxis);
        var lab = xs && xs.bottom > ca.bottom ? xs.top + (xs.paddingTop || 0) : ca.bottom;
        return { oben: r.top + ca.bottom * sy, unten: r.top + lab * sy, links: r.left + ca.left * sx, rechts: r.left + ca.right * sx, flTop: r.top + ca.top * sy };
      }
      return null;
    }
    /* zaehlt, wie viele Linienpunkte oder Balken eines SVG-Diagramms im gedachten Label-Rechteck liegen */
    function treffer(el, r, x, y, w, hh) {
      if (el.tagName !== "svg" && el.tagName !== "SVG") return 0;
      var n = 0, i, b, x2 = x + w, y2 = y + hh;
      var tx = el.querySelectorAll("text");
      for (i = 0; i < tx.length; i++) { b = tx[i].getBoundingClientRect(); if (b.right > x - 3 && b.left < x2 + 3 && b.bottom > y - 3 && b.top < y2 + 3) n += 5; }
      var re = el.querySelectorAll("rect");
      for (i = 0; i < re.length; i++) { b = re[i].getBoundingClientRect(); if (b.height > r.height * 0.9 && b.width > r.width * 0.9) continue; if (b.right > x && b.left < x2 && b.bottom > y && b.top < y2) n += 5; }
      var pa = el.querySelectorAll("path,polyline,line");
      for (i = 0; i < pa.length; i++) {
        var p = pa[i], cs = getComputedStyle(p);
        if (!cs.stroke || cs.stroke === "none" || parseFloat(cs.strokeWidth) < 1.2 || !p.getTotalLength) continue;
        var len = p.getTotalLength(), m = p.getScreenCTM(); if (!len || !m) continue;
        for (var t = 0; t <= 60; t++) { var q = p.getPointAtLength(len * t / 60), sx = m.a * q.x + m.c * q.y + m.e, sy = m.b * q.x + m.d * q.y + m.f; if (sx > x - 4 && sx < x2 + 4 && sy > y - 4 && sy < y2 + 4) n++; }
      }
      return n;
    }
    function setze(o) {
      var el = o.el, host = o.host, m = o.mark;
      if (!el.isConnected || !host.isConnected) { if (m.parentNode) m.parentNode.removeChild(m); return false; }
      var r = el.getBoundingClientRect(), h = host.getBoundingClientRect();
      if (r.width < 160 || r.height < 90) { m.style.display = "none"; return true; }
      m.style.display = "";
      var ox = h.left + host.clientLeft - host.scrollLeft, oy = h.top + host.clientTop - host.scrollTop;
      var mh = m.offsetHeight || 17, mw = m.offsetWidth || 150, g = null;
      try { g = luecke(el, r); } catch (e) { g = null; }
      if (g && g.unten - g.oben >= mh + 2) {
        /* in der Luecke ueber der Achse, rechtsbuendig zur Zeichenflaeche */
        m.style.left = (Math.min(g.rechts, r.right) - ox - mw) + "px";
        m.style.top = ((g.oben + g.unten) / 2 - oy - mh / 2) + "px";
      } else {
        /* sonst klein in eine freie Ecke der Zeichenflaeche (unten links, unten rechts, oben links, oben rechts) */
        var L = g ? Math.max(g.links, r.left) : r.left, R = g ? Math.min(g.rechts, r.right) : r.right;
        var U = g ? g.oben : r.bottom, O = r.top, k = [[L + 6, U - mh - 6], [R - mw - 6, U - mh - 6], [L + 6, O + 6], [R - mw - 6, O + 6]];
        var best = k[0], bw = Infinity;
        for (var j = 0; j < k.length; j++) { var w = treffer(el, r, k[j][0], k[j][1], mw, mh); if (w < bw) { bw = w; best = k[j]; } if (!w) break; }
        if (g && g.flTop !== undefined) { best = [L + 6, g.flTop + 6]; bw = 0; }
        if (bw) {
          /* keine Ecke frei: knapp ueber dem Diagramm, sofern dort im selben Kasten nichts steht */
          var ax = R - mw, ay = r.top - mh - 4, frei = ay >= h.top + 2, kids = host.children;
          var belegt = function (n, tiefe) {
            var kb = n.getBoundingClientRect();
            if (!kb.width || !kb.height || !(kb.right > ax - 3 && kb.left < ax + mw + 3 && kb.bottom > ay - 3 && kb.top < ay + mh + 3)) return false;
            if (tiefe < 3 && n.children.length) { for (var c = 0; c < n.children.length; c++) if (belegt(n.children[c], tiefe + 1)) return true; return false; }
            return true;
          };
          for (var z = 0; frei && z < kids.length; z++) {
            if (kids[z] === el || kids[z] === m) continue;
            if (belegt(kids[z], 0)) frei = false;
          }
          if (frei) best = [ax, ay];
        }
        m.style.left = (best[0] - ox) + "px";
        m.style.top = (best[1] - oy) + "px";
      }
      return true;
    }
    var ro = window.ResizeObserver ? new ResizeObserver(function () { alle(); }) : null;
    function alle() { liste = liste.filter(setze); }
    function pruefe() {
      var els = document.querySelectorAll(SEL);
      for (var i = 0; i < els.length; i++) {
        var el = els[i];
        if (el.__wz || el.closest(".wz-aus, #intro, [aria-hidden=true]")) continue;
        var host = el.parentNode; if (!host || host.nodeType !== 1) continue;
        el.__wz = 1;
        if (getComputedStyle(host).position === "static") host.style.position = "relative";
        var m = document.createElement("span"); m.className = "wz-mark"; m.setAttribute("aria-hidden", "true");
        m.innerHTML = '<img src="' + root + 'assets/logo.png" alt="" width="13" height="13">Dividenden-Rechner <b>Aktien-Hub</b>';
        host.appendChild(m);
        var o = { el: el, host: host, mark: m }; liste.push(o); setze(o);
        if (ro) { ro.observe(el); ro.observe(host); }
        if (el.tagName === "IMG" && !el.complete) el.addEventListener("load", alle);
      }
    }
    var t = 0;
    function spaeter() { clearTimeout(t); t = setTimeout(function () { pruefe(); alle(); }, 120); }
    function start() {
      pruefe();
      new MutationObserver(function (ms) {
        for (var i = 0; i < ms.length; i++) for (var j = 0; j < ms[i].addedNodes.length; j++) { var n = ms[i].addedNodes[j]; if (n.nodeType === 1 && !(n.classList && n.classList.contains("wz-mark"))) return spaeter(); }
      }).observe(document.body, { childList: true, subtree: true });
      window.addEventListener("resize", alle); window.addEventListener("load", spaeter);
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
  } catch (e) {}
})();
/* Google AdSense: laedt das AdSense-Skript auf jeder Seite, die es nicht schon im <head> hat (Startseite hat es fest eingebaut). */
(function () {
  try {
    if (/story-werkstatt|intern-|vorschau/.test(location.pathname)) return;
    if (document.querySelector('script[src*="adsbygoogle.js"]')) return;
    var g = document.createElement("script");
    g.async = true; g.crossOrigin = "anonymous";
    g.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5536616724453008";
    document.head.appendChild(g);
  } catch (e) {}
})();

/* Hauptmenü: Punkt „Ranglisten“ nach dem Screener ergänzen (steht in den Seiten-Kopfzeilen noch nicht überall fest im HTML). */
(function () {
  try {
    var s = document.querySelector('script[src*="assets/navigation.js"]'); if (!s) return;
    var nav = document.querySelector("#hub-global-header .hub-links"); if (!nav) return;
    if (nav.querySelector('a[href*="ranglisten/"]')) return;
    var root = new URL(s.getAttribute("src").split("assets/navigation.js")[0] || "./", location.href).href;
    var a = document.createElement("a"); a.href = root + "ranglisten/"; a.textContent = "Ranglisten";
    if (location.pathname.replace(/index\.html$/, "").indexOf("/ranglisten/") >= 0) a.setAttribute("aria-current", "page");
    // Platz: nach dem Screener (intern sichtbar), sonst nach den News (oeffentliche Seite ohne Screener), sonst vor dem Newsletter-Knopf
    var anker = nav.querySelector('a[href$="screener/"]') || nav.querySelector('a[href$="news/"]');
    if (anker) nav.insertBefore(a, anker.nextSibling);
    else { var nl = nav.querySelector(".hub-nl"); if (nl) nav.insertBefore(a, nl); else nav.appendChild(a); }
  } catch (e) {}
})();

/* Firmenseiten (Übersicht, Dividende, Fair Value): Adresse kopieren oder über das Teilen-Menü des Handys verschicken */
(function () {
  function los() {
    if (!/\/aktien-hub\/[a-z0-9-]+\/((dividende|fair-value)\/)?(index\.html)?$/.test(location.pathname)) return;
    var zeile = document.querySelector("main .titlerow") || document.querySelector(".titlerow"), h = zeile && zeile.querySelector("h1");
    if (!h || document.getElementById("teilen")) return;
    var url = location.origin + location.pathname.replace(/index\.html$/, ""), titel = h.textContent.trim();
    var st = document.createElement("style");
    st.textContent = "#teilen{display:flex;flex-wrap:wrap;align-items:center;gap:2px 22px;margin:0 0 8px}#teilen button{font:inherit;font-size:14px;font-weight:600;color:#1a7a45;background:none;border:0;padding:0;min-height:44px;cursor:pointer;display:inline-flex;align-items:center;gap:7px}#teilen button:hover{text-decoration:underline}#teilen svg{width:17px;height:17px;flex:none}#teilen input{font:inherit;font-size:16px;width:100%;padding:9px 10px;border:1px solid #dfe5ea;border-radius:6px}";
    document.head.appendChild(st);
    var S = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
    var box = document.createElement("div"); box.id = "teilen";
    box.innerHTML = '<button type="button">' + S + '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg><span aria-live="polite">Link kopieren</span></button>' +
      (navigator.share ? '<button type="button">' + S + '<path d="M12 15V3M8 7l4-4 4 4M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/></svg>Teilen</button>' : "");
    zeile.parentNode.insertBefore(box, zeile.nextSibling);
    var b = box.querySelectorAll("button"), t = b[0].querySelector("span"), uhr;
    function fertig() { t.textContent = "Link kopiert"; clearTimeout(uhr); uhr = setTimeout(function () { t.textContent = "Link kopieren"; }, 2500); }
    function ersatz() {      // ohne Zwischenablage: Adresse markiert anzeigen
      var f = box.querySelector("input") || box.appendChild(document.createElement("input"));
      f.readOnly = true; f.value = url; f.setAttribute("aria-label", "Adresse dieser Seite"); f.focus(); f.select();
      try { if (document.execCommand("copy")) { f.remove(); fertig(); } } catch (e) {}
    }
    b[0].onclick = function () { if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(fertig, ersatz); else ersatz(); };
    if (b[1]) b[1].onclick = function () { navigator.share({ title: titel, url: url }).catch(function () {}); };
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", los); else los();
})();
