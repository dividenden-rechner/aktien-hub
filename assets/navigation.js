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
/* Wasserzeichen: dezent mittig auf jedem eigenen Diagramm (SVG-Diagramme, Chart.js-Canvas, eigene Artikelgrafiken *-grafik.png).
   Liegt als halbdurchsichtige Ebene ueber dem Diagramm, faengt keine Klicks ab und passt sich bei Groessenaenderungen an. */
(function () {
  try {
    var s = document.querySelector('script[src*="assets/navigation.js"]'); if (!s) return;
    var root = new URL(s.getAttribute("src").split("assets/navigation.js")[0] || "./", location.href).href;
    if (/story-werkstatt/.test(location.pathname)) return;
    var st = document.createElement("style");
    st.textContent = ".wz-mark{position:absolute;z-index:1;display:flex;align-items:center;gap:7px;transform:translate(-50%,-50%);pointer-events:none;user-select:none;-webkit-user-select:none;opacity:.32;white-space:nowrap;font:700 12.5px/1 Inter,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#14202b;letter-spacing:-.01em;text-shadow:0 0 1px #fff,0 0 3px #fff,0 0 6px rgba(255,255,255,.9),0 1px 2px rgba(0,0,0,.22)}.wz-mark img{width:26px;height:26px;display:block;border-radius:50%;filter:grayscale(.25) drop-shadow(0 1px 2px rgba(0,0,0,.3))}.wz-mark span{display:flex;flex-direction:column;gap:3px;padding-left:7px;border-left:1px solid rgba(20,32,43,.45)}.wz-mark i{font-style:normal;font-weight:700;font-size:9px;letter-spacing:.2em;text-transform:uppercase;color:#14202b}@media(max-width:420px){.wz-mark{font-size:11px;gap:6px}.wz-mark img{width:22px;height:22px}.wz-mark i{font-size:8px}}@media print{.wz-mark{opacity:.25}}";
    document.head.appendChild(st);
    var SEL = 'svg[role="img"][viewBox], canvas, img[src*="assets/magazin/"][src$="-grafik.png"]';
    var liste = [];
    function setze(o) {
      var el = o.el, host = o.host, m = o.mark;
      if (!el.isConnected || !host.isConnected) { if (m.parentNode) m.parentNode.removeChild(m); return false; }
      var r = el.getBoundingClientRect(), h = host.getBoundingClientRect();
      if (r.width < 160 || r.height < 90) { m.style.display = "none"; return true; }
      m.style.display = "";
      m.style.left = (r.left - h.left - host.clientLeft + host.scrollLeft + r.width / 2) + "px";
      m.style.top = (r.top - h.top - host.clientTop + host.scrollTop + r.height / 2) + "px";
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
        m.innerHTML = '<img src="' + root + 'assets/logo.png" alt="" width="26" height="26"><span>dividenden-rechner.de<i>Aktien-Hub</i></span>';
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
