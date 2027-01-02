/* Laufender Kurs für Öl, Gas, Gold und Silber aus dem außerbörslichen Handel, über den eigenen Zwischenserver. Füllt #live beim Öffnen und jede Minute neu. */
(function () {
  var el = document.getElementById("live"); if (!el || !window.fetch) return;
  var U = window.LIVE_URL || "https://fmp-proxy.dividenden-rechner.workers.dev/live", N = { brent: "Brent", wti: "WTI (USA)", erdgas: "Erdgas (USA)", gold: "Gold", silber: "Silber", platin: "Platin", kupfer: "Kupfer", nasdaq: "Nasdaq 100", sp500: "S&amp;P 500" };
  var E = { brent: "je Fass", wti: "je Fass", erdgas: "je Million BTU", gold: "je Feinunze", silber: "je Feinunze", platin: "je Feinunze", kupfer: "je Pfund", nasdaq: "Punkte", sp500: "Punkte" }, da = false;
  var bis = Date.parse(el.getAttribute("data-bis") || "");
  if (!el.hidden && Date.now() >= bis) el.hidden = true;
  function de(v, n) { return v.toLocaleString("de-DE", { minimumFractionDigits: n, maximumFractionDigits: n }); }
  function wann(t, tag) { return new Date(t).toLocaleString("de-DE", tag ? { timeZone: "Europe/Berlin", weekday: "long", hour: "2-digit", minute: "2-digit" } : { timeZone: "Europe/Berlin", hour: "2-digit", minute: "2-digit" }).replace(" um ", ", "); }
  function zeigen(d) {
    if (!d || !d.werte || Date.now() - d.zeit > 3 * 36e5) return;
    var s = +el.getAttribute("data-schluss"), z = "";
    el.getAttribute("data-reihen").split(" ").forEach(function (k) {
      var w = d.werte[k]; if (!w) return;
      var ref = k === "brent" && s && Math.abs(w.schluss / s - 1) < .01 ? s : w.schluss, p = (w.preis / ref - 1) * 100, n = Math.round(p * 10) / 10;
      z += '<div class="zl' + (z ? "" : " k") + '"><div class="n">' + N[k] + "<small>" + E[k] + '</small></div><div class="w">' + (E[k] === "Punkte" ? de(w.preis, 0) : de(w.preis, 2) + " $") + "<small>" + (n > 0 ? "+" : n < 0 ? "−" : "") + de(Math.abs(n), 1) + " % seit Börsenschluss</small></div></div>";
    });
    if (!z) return;
    var c = el.children;
    c[0].textContent = d.offen ? "Aktueller Kurs (vorläufig)" : "Wochenendhandel (vorläufig)";
    if (!d.offen && [1, 2, 3, 4].indexOf(new Date(d.zeit).getDay()) >= 0) c[0].textContent = "Handel am Feiertag (vorläufig)";
    c[1].textContent = "Außerbörslich, Stand " + wann(d.zeit, true) + " Uhr. " + (d.offen ? "Der Börsenkurs kann leicht abweichen." : "Die Umsätze sind klein, der Börsenkurs kann anders ausfallen. Die Börse öffnet am " + wann(d.oeffnet, true).replace(", ", " um ") + " Uhr.");
    c[2].innerHTML = z; el.hidden = false; da = true;
  }
  function holen() { if (da && document.hidden) return; fetch(U).then(function (r) { return r.ok ? r.json() : null; }).then(zeigen).catch(function () { }); }
  holen(); setInterval(holen, 60000);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) holen(); });
})();
