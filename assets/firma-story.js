/* Instagram-Story aus den Fakten einer Firma (Aktien-Hub): Logo oben links, Kurs der letzten 5 Handelstage,
   KGV, Dividende je Aktie, Ausschüttung auf den Cashflow, dazu vier Diagramme (Umsatz, Marge, Dividende, Free Cashflow).
   Gezeichnet auf einem Canvas mit 1080 x 1920 Pixeln. Daten kommen aus den Firmendaten der Firmenseite. */
(function () {
  var W = 1080, H = 1920, F = "InterS, Inter, Arial, sans-serif", ROOT = (window.FA_ROOT || "");
  var VERDE = "#15803d", GRAU = "#5d6b78", INK = "#111111", LINIE = "#d9dee3";

  function de(v, nk) {
    if (v === null || v === undefined || isNaN(v)) return "–";
    return Number(v).toLocaleString("de-DE", { minimumFractionDigits: nk, maximumFractionDigits: nk });
  }
  function jahr(d) { return String(d || "").slice(0, 4); }
  function letzte(reihe, n) { return (reihe || []).slice(-n); }
  function loadImg(url) {
    return new Promise(function (res) { if (!url) return res(null); var i = new Image(); i.onload = function () { res(i); }; i.onerror = function () { res(null); }; i.src = url; });
  }
  function fetchJson(u) { return fetch(u).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }

  /* Schlusskurse der letzten 5 Handelstage aus den eigenen Tageskursen (Monatsdateien) */
  function kurse5(isin) {
    if (!isin) return Promise.resolve([]);
    var d = new Date(), monate = [];
    for (var k = 0; k < 2; k++) { var m = new Date(d.getFullYear(), d.getMonth() - k, 1); monate.push(m.getFullYear() + "-" + String(m.getMonth() + 1).padStart(2, "0")); }
    return Promise.all(monate.map(function (mo) { return fetchJson(ROOT + "data/kurse/tagesschluss/" + mo + ".json"); })).then(function (akte) {
      var tage = {};
      akte.forEach(function (a) { Object.keys((a && a.tage) || {}).forEach(function (t) { var v = a.tage[t][isin]; if (v && v[0]) tage[t] = v[0]; }); });
      return Object.keys(tage).sort().slice(-5).map(function (t) { return [t, tage[t]]; });
    });
  }

  /* Liniendiagramm mit Beschriftung der Werte */
  function linie(c, x, y, w, h, titel, labels, werte, fmt, farbe, ohneNull) {
    c.fillStyle = INK; c.font = "700 34px " + F; c.textAlign = "left"; c.textBaseline = "top"; c.fillText(titel, x, y);
    var top = y + 56, bot = y + h - 40, pts = werte.map(function (v, i) { return v; });
    var ok = pts.filter(function (v) { return v !== null && !isNaN(v); });
    if (!ok.length) return;
    var lo = Math.min.apply(null, ohneNull ? ok : ok.concat([0])), hi = Math.max.apply(null, ok), span = (hi - lo) || 1;
    function X(i) { return x + 50 + (labels.length > 1 ? i * (w - 100) / (labels.length - 1) : 0); }
    function Y(v) { return bot - (v - lo) / span * (bot - top); }
    c.strokeStyle = LINIE; c.lineWidth = 2; c.beginPath(); c.moveTo(x + 10, bot); c.lineTo(x + w - 10, bot); c.stroke();
    var pfad = ""; pts.forEach(function (v, i) { if (v === null || isNaN(v)) return; pfad += (pfad ? "L" : "M") + X(i) + "," + Y(v); });
    c.strokeStyle = farbe || VERDE; c.lineWidth = 6; c.lineJoin = "round"; c.stroke(new Path2D(pfad));
    c.fillStyle = farbe || VERDE;
    pts.forEach(function (v, i) { if (v === null || isNaN(v)) return; c.beginPath(); c.arc(X(i), Y(v), 7, 0, Math.PI * 2); c.fill(); });
    c.fillStyle = INK; c.font = "600 " + (w < 600 ? 22 : 28) + "px " + F; c.textAlign = "center";
    pts.forEach(function (v, i) { if (v === null || isNaN(v)) return; c.fillText(fmt(v), X(i), Y(v) - 46); });
    c.fillStyle = GRAU; c.font = "400 26px " + F;
    labels.forEach(function (l, i) { c.fillText(l, X(i), bot + 12); });
    c.textAlign = "left";
  }

  /* Säulen für Dividende und Umsatz */
  function saeulen(c, x, y, w, h, titel, labels, werte, fmt, farbe) {
    c.fillStyle = INK; c.font = "700 34px " + F; c.textAlign = "left"; c.textBaseline = "top"; c.fillText(titel, x, y);
    var top = y + 56, bot = y + h - 40, ok = werte.filter(function (v) { return v !== null && !isNaN(v); });
    var hi = Math.max.apply(null, ok.concat([1])), n = werte.length, bw = (w - 40) / n * 0.55;
    c.strokeStyle = LINIE; c.lineWidth = 2; c.beginPath(); c.moveTo(x + 10, bot); c.lineTo(x + w - 10, bot); c.stroke();
    werte.forEach(function (v, i) {
      var cx = x + 20 + (i + 0.5) * (w - 40) / n;
      if (v === null || isNaN(v)) { c.fillStyle = GRAU; c.font = "400 26px " + F; c.textAlign = "center"; c.fillText("–", cx, bot - 30); return; }
      var bh = Math.max(4, v / hi * (bot - top - 60));
      c.fillStyle = farbe || VERDE; c.fillRect(cx - bw / 2, bot - bh, bw, bh);
      c.fillStyle = INK; c.font = "600 26px " + F; c.textAlign = "center"; c.fillText(fmt(v), cx, bot - bh - 36);
    });
    c.fillStyle = GRAU; c.font = "400 26px " + F; c.textAlign = "center";
    labels.forEach(function (l, i) { c.fillText(l, x + 20 + (i + 0.5) * (w - 40) / n, bot + 12); });
    c.textAlign = "left";
  }

  function reihenAus(sec) {
    var k = (sec && sec.k) || {};
    var jahre = {};
    function einlesen(liste, key, f) { (liste || []).forEach(function (p) { var y = jahr(p[0]); jahre[y] = jahre[y] || {}; jahre[y][key] = f ? f(p[1]) : p[1]; }); }
    einlesen(k.umsatz, "umsatz");
    einlesen(k.gewinn, "gewinn");
    einlesen(k.dividende_je_aktie, "dividende");
    einlesen(k.operativer_cf, "ocf");
    einlesen(k.capex, "capex");
    var ys = Object.keys(jahre).sort().slice(-6);
    return {
      labels: ys,
      umsatz: ys.map(function (y) { return jahre[y].umsatz == null ? null : jahre[y].umsatz / 1e9; }),
      marge: ys.map(function (y) { var j = jahre[y]; return j.umsatz && j.gewinn != null ? j.gewinn / j.umsatz * 100 : null; }),
      dividende: ys.map(function (y) { return jahre[y].dividende == null ? null : jahre[y].dividende; }),
      fcf: ys.map(function (y) { var j = jahre[y]; return j.ocf == null || j.capex == null ? null : (j.ocf - Math.abs(j.capex)) / 1e9; })
    };
  }

  function zeichnen(D, kurs, logo) {
    var cv = document.createElement("canvas"); cv.width = W; cv.height = H;
    var c = cv.getContext("2d"), kz = D.kz || {}, r = reihenAus(D.sec);
    c.fillStyle = "#ffffff"; c.fillRect(0, 0, W, H);
    /* Kopf: Logo oben links, Name daneben */
    var lx = 60, ly = 70, ls = 120;
    if (logo) { c.drawImage(logo, lx, ly, ls, ls); }
    else { c.fillStyle = "#e7f3ec"; c.fillRect(lx, ly, ls, ls); c.fillStyle = VERDE; c.font = "700 64px " + F; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(String(D.name || D.sym || "?").charAt(0), lx + ls / 2, ly + ls / 2); }
    c.textAlign = "left"; c.textBaseline = "top";
    c.fillStyle = INK; c.font = "700 60px " + F; c.fillText(D.name || D.sym, lx + ls + 30, ly + 14);
    c.fillStyle = GRAU; c.font = "400 34px " + F; c.fillText(D.sym + " · Xetra", lx + ls + 30, ly + 82);
    /* Kurs der letzten 5 Handelstage */
    var y = 260;
    c.fillStyle = INK; c.font = "700 44px " + F; c.fillText("Kurs der letzten 5 Handelstage", 60, y);
    var labels = kurs.map(function (k) { return k[0].slice(8, 10) + "." + k[0].slice(5, 7) + "."; });
    var werte = kurs.map(function (k) { return k[1]; });
    if (werte.length >= 2) {
      linie(c, 60, y + 70, 960, 380, "", labels, werte, function (v) { return de(v, 2) + " €"; }, VERDE, true);
    } else {
      c.fillStyle = GRAU; c.font = "400 34px " + F; c.fillText("Noch zu wenig eigene Kurse für ein Diagramm.", 60, y + 90);
    }
    /* Kennzahlen */
    y = 740;
    var zeilen = [
      ["KGV", kz.kgv != null ? de(kz.kgv, 1) : "–"],
      ["Dividende je Aktie", kz.dividende != null ? de(kz.dividende, 2) + " €" + (kz.rendite != null ? "  (Rendite " + de(kz.rendite, 1) + " %)" : "") : "–"],
      ["Ausschüttung auf den Cashflow", kz.fcf_ausschuettung != null ? de(kz.fcf_ausschuettung, 1) + " %" : "–"]
    ];
    zeilen.forEach(function (z, i) {
      var yy = y + i * 96;
      c.strokeStyle = INK; c.lineWidth = 2; c.beginPath(); c.moveTo(60, yy); c.lineTo(1020, yy); c.stroke();
      c.fillStyle = "#262626"; c.font = "400 38px " + F; c.fillText(z[0], 60, yy + 22);
      c.fillStyle = INK; c.font = "700 46px " + F; c.textAlign = "right"; c.fillText(z[1], 1020, yy + 18); c.textAlign = "left";
    });
    c.strokeStyle = INK; c.lineWidth = 2; c.beginPath(); c.moveTo(60, y + 3 * 96); c.lineTo(1020, y + 3 * 96); c.stroke();
    /* Vier Diagramme in zwei Reihen */
    var yA = 1080, yB = 1480;
    saeulen(c, 40, yA, 500, 360, "Umsatz (Mrd. €)", r.labels, r.umsatz, function (v) { return de(v, 1); }, "#1e40af");
    linie(c, 580, yA, 460, 360, "Gewinnmarge (%)", r.labels, r.marge, function (v) { return de(v, 1) + " %"; }, VERDE);
    saeulen(c, 40, yB, 500, 360, "Dividende je Aktie (€)", r.labels, r.dividende, function (v) { return de(v, 2); }, "#8cc63f");
    linie(c, 580, yB, 460, 360, "Free Cashflow (Mrd. €)", r.labels, r.fcf, function (v) { return de(v, 2); }, "#2563eb");
    /* Fuß */
    c.fillStyle = GRAU; c.font = "400 24px " + F; c.textAlign = "left";
    c.fillText("Stand: " + (kz.datum ? kz.datum.split("-").reverse().join(".") : "–") + " · Quelle: Aktien-Hub (Geschäftsberichte, Xetra-Schlusskurse)", 60, 1892);
    return new Promise(function (res) { cv.toBlob(res, "image/png"); });
  }

  function teilen(blob, name) {
    var datei = new File([blob], name, { type: "image/png" });
    if (navigator.canShare && navigator.canShare({ files: [datei] })) {
      return navigator.share({ files: [datei], title: name }).catch(function () {});
    }
    var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove();
    return Promise.resolve();
  }

  function oeffnen(D) {
    if (!D) return;
    var zeigen = document.getElementById("fa-story-vorschau");
    if (!zeigen) {
      zeigen = document.createElement("div"); zeigen.id = "fa-story-vorschau";
      zeigen.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,.6);z-index:9999;overflow:auto;padding:16px;display:flex;flex-direction:column;align-items:center;gap:12px";
      zeigen.innerHTML = '<div style="display:flex;gap:10px"><button type="button" id="fa-story-teilen" class="dbtn">Story teilen</button><button type="button" id="fa-story-zu" class="dbtn">Schließen</button></div><img id="fa-story-bild" alt="Story-Vorschau" style="max-width:min(420px,100%);height:auto;background:#fff">';
      document.body.appendChild(zeigen);
      document.getElementById("fa-story-zu").onclick = function () { zeigen.remove(); };
    }
    var img = document.getElementById("fa-story-bild"); img.removeAttribute("src");
    var dateiname = "story-" + (D.sym || "firma").replace(/[^A-Za-z0-9.-]/g, "_") + ".png";
    Promise.all([kurse5(D.isin), loadImg(ROOT + "assets/logos/hub/" + String(D.sym || "").toUpperCase() + ".png")]).then(function (v) {
      return zeichnen(D, v[0], v[1]);
    }).then(function (blob) {
      if (!blob) return;
      img.src = URL.createObjectURL(blob);
      document.getElementById("fa-story-teilen").onclick = function () { teilen(blob, dateiname); };
    });
  }

  window.FirmaStory = { open: oeffnen };
})();
