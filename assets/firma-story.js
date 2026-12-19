/* Instagram-Story aus den Fakten einer Firma (Aktien-Hub): Logo oben links, Kurs der letzten 30 Tage,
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
  /* Weicher Schatten, Farbverlauf und abgerundete Balken wie auf den Diagrammen im Aktien-Hub */
  function schatten(c) { c.shadowColor = "rgba(15,23,42,.20)"; c.shadowBlur = 22; c.shadowOffsetX = 0; c.shadowOffsetY = 10; }
  function ohneSchatten(c) { c.shadowColor = "rgba(0,0,0,0)"; c.shadowBlur = 0; c.shadowOffsetX = 0; c.shadowOffsetY = 0; }
  function flaeche(c, pfad, x0, x1, oben, bot, farbe) {
    var g = c.createLinearGradient(0, oben, 0, bot);
    g.addColorStop(0, farbe + "47"); g.addColorStop(1, farbe + "00");
    c.save(); ohneSchatten(c); c.fillStyle = g; c.fill(new Path2D(pfad + "L" + x1 + "," + bot + "L" + x0 + "," + bot + "Z")); c.restore();
  }
  function punkt(c, x, y, r, farbe) {
    c.save(); schatten(c); c.fillStyle = farbe; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); c.restore();
    c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.lineWidth = 3; c.strokeStyle = "#ffffff"; c.stroke();
  }
  /* Weiche Kurve durch alle Werte (Catmull-Rom, schwach), damit Hoch- und Tiefpunkte rund statt spitz sind */
  function glatt(pts) {
    if (!pts.length) return "";
    var d = "M" + pts[0][0] + "," + pts[0][1];
    for (var i = 0; i < pts.length - 1; i++) {
      var p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
      var a = [p1[0] + (p2[0] - p0[0]) / 8, p1[1] + (p2[1] - p0[1]) / 8], b = [p2[0] - (p3[0] - p1[0]) / 8, p2[1] - (p3[1] - p1[1]) / 8];
      d += "C" + a[0].toFixed(1) + "," + a[1].toFixed(1) + " " + b[0].toFixed(1) + "," + b[1].toFixed(1) + " " + p2[0].toFixed(1) + "," + p2[1].toFixed(1);
    }
    return d;
  }
  function balken(c, x, y, w, h, r) {
    r = Math.min(r, w / 2, h); c.beginPath(); c.moveTo(x, y + h); c.lineTo(x, y + r); c.arcTo(x, y, x + w, y, r); c.arcTo(x + w, y, x + w, y + h, r); c.lineTo(x + w, y + h); c.closePath();
  }

  function loadImg(url) {
    return new Promise(function (res) { if (!url) return res(null); var i = new Image(); i.onload = function () { res(i); }; i.onerror = function () { res(null); }; i.src = url; });
  }
  function fetchJson(u) { return fetch(u).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }

  /* Schlusskurse der letzten 30 Tage aus den eigenen Tageskursen (Monatsdateien) */
  function kurse30(isin) {
    if (!isin) return Promise.resolve([]);
    var d = new Date(), monate = [];
    for (var k = 0; k < 2; k++) { var m = new Date(d.getFullYear(), d.getMonth() - k, 1); monate.push(m.getFullYear() + "-" + String(m.getMonth() + 1).padStart(2, "0")); }
    return Promise.all(monate.map(function (mo) { return fetchJson(ROOT + "data/kurse/tagesschluss/" + mo + ".json"); })).then(function (akte) {
      var tage = {};
      akte.forEach(function (a) { Object.keys((a && a.tage) || {}).forEach(function (t) { var v = a.tage[t][isin]; if (v && v[0]) tage[t] = v[0]; }); });
      var ab = new Date(d.getTime() - 30 * 864e5).toISOString().slice(0, 10);
      return Object.keys(tage).sort().filter(function (t) { return t >= ab; }).map(function (t) { return [t, tage[t]]; });
    });
  }

  /* Liniendiagramm mit Beschriftung der Werte */
  function linie(c, x, y, w, h, titel, labels, werte, fmt, farbe, ohneNull) {
    c.fillStyle = INK; c.font = "700 28px " + F; c.textAlign = "left"; c.textBaseline = "top"; c.fillText(titel, x, y);
    var top = y + 96, bot = y + h - 36, pts = werte.map(function (v, i) { return v; });
    var ok = pts.filter(function (v) { return v !== null && !isNaN(v); });
    if (!ok.length) return;
    var lo = Math.min.apply(null, ohneNull ? ok : ok.concat([0])), hi = Math.max.apply(null, ok), span = (hi - lo) || 1;
    function X(i) { return x + 50 + (labels.length > 1 ? i * (w - 100) / (labels.length - 1) : 0); }
    function Y(v) { return bot - (v - lo) / span * (bot - top); }
    c.strokeStyle = LINIE; c.lineWidth = 2; c.beginPath(); c.moveTo(x + 10, bot); c.lineTo(x + w - 10, bot); c.stroke();
    var arr = []; pts.forEach(function (v, i) { if (v === null || isNaN(v)) return; arr.push([X(i), Y(v)]); }); var pfad = glatt(arr);
    var ersterI = pts.findIndex(function (v) { return v !== null && !isNaN(v); }), letzterI = pts.length - 1;
    flaeche(c, pfad, X(ersterI), X(letzterI), top, bot, farbe || VERDE);
    c.save(); schatten(c); c.strokeStyle = farbe || VERDE; c.lineWidth = 6; c.lineJoin = "round"; c.lineCap = "round"; c.stroke(new Path2D(pfad)); c.restore();
    pts.forEach(function (v, i) { if (v === null || isNaN(v)) return; punkt(c, X(i), Y(v), 7, farbe || VERDE); });
    c.fillStyle = INK; c.font = "600 " + (w < 600 ? 19 : 22) + "px " + F; c.textAlign = "center";
    pts.forEach(function (v, i) { if (v === null || isNaN(v)) return; c.fillText(fmt(v), X(i), Y(v) - 36); });
    c.fillStyle = GRAU; c.font = "400 20px " + F;
    labels.forEach(function (l, i) { c.fillText(l, X(i), bot + 12); });
    c.textAlign = "left";
  }

  /* Kurslinie ueber viele Tage: nur Start, Ende, Hoch und Tief mit Wert, Datum etwa jede Woche */
  function kurslinie(c, x, y, w, h, kurs) {
    var werte = kurs.map(function (k) { return k[1]; }), n = werte.length;
    var lo = Math.min.apply(null, werte), hi = Math.max.apply(null, werte), span = (hi - lo) || hi * 0.01 || 1;
    var top = y + 40, bot = y + h - 80;
    function X(i) { return x + i * w / (n - 1); }
    function Y(v) { return bot - (v - lo) / span * (bot - top); }
    c.strokeStyle = LINIE; c.lineWidth = 2; c.beginPath(); c.moveTo(x, bot + 52); c.lineTo(x + w, bot + 52); c.stroke();
    var pfad = glatt(werte.map(function (v, i) { return [X(i), Y(v)]; }));
    flaeche(c, pfad, X(0), X(n - 1), top, bot + 52, VERDE);
    c.save(); schatten(c); c.strokeStyle = VERDE; c.lineWidth = 6; c.lineJoin = "round"; c.lineCap = "round"; c.stroke(new Path2D(pfad)); c.restore();
    var iHi = werte.indexOf(hi), iLo = werte.indexOf(lo), mark = {};
    [0, n - 1, iHi, iLo].forEach(function (i) { mark[i] = 1; });
    Object.keys(mark).forEach(function (k) { var i = +k; punkt(c, X(i), Y(werte[i]), 8, VERDE); });
    c.fillStyle = INK; c.font = "600 22px " + F; c.textBaseline = "top";
    Object.keys(mark).forEach(function (k) {
      var i = +k, v = werte[i], oben = (i === iHi) || (i !== iLo && Y(v) > (top + bot) / 2);
      c.textAlign = i === 0 ? "left" : i === n - 1 ? "right" : "center";
      var tx = X(i);
      c.fillText(de(v, 2) + " €", tx, oben ? Y(v) - 38 : Y(v) + 14);
    });
    c.fillStyle = GRAU; c.font = "400 20px " + F; c.textAlign = "center";
    var schritt = Math.max(1, Math.round((n - 1) / 4));
    for (var i = 0; i < n; i += schritt) { if (n - 1 - i < schritt / 2 && i !== n - 1) continue; c.textAlign = i === 0 ? "left" : "center"; c.fillText(kurs[i][0].slice(8, 10) + "." + kurs[i][0].slice(5, 7) + ".", X(i), bot + 62); }
    c.textAlign = "right"; c.fillText(kurs[n - 1][0].slice(8, 10) + "." + kurs[n - 1][0].slice(5, 7) + ".", X(n - 1), bot + 62);
    c.textAlign = "left";
  }

  /* Säulen für Dividende und Umsatz */
  function saeulen(c, x, y, w, h, titel, labels, werte, fmt, farbe) {
    c.fillStyle = INK; c.font = "700 28px " + F; c.textAlign = "left"; c.textBaseline = "top"; c.fillText(titel, x, y);
    var top = y + 56, bot = y + h - 36, ok = werte.filter(function (v) { return v !== null && !isNaN(v); });
    var hi = Math.max.apply(null, ok.concat([1])), n = werte.length, bw = (w - 40) / n * 0.55;
    c.strokeStyle = LINIE; c.lineWidth = 2; c.beginPath(); c.moveTo(x + 10, bot); c.lineTo(x + w - 10, bot); c.stroke();
    werte.forEach(function (v, i) {
      var cx = x + 20 + (i + 0.5) * (w - 40) / n;
      if (v === null || isNaN(v)) { c.fillStyle = GRAU; c.font = "400 20px " + F; c.textAlign = "center"; c.fillText("–", cx, bot - 30); return; }
      var bh = Math.max(4, v / hi * (bot - top - 60));
      var basis = farbe || VERDE, gr = c.createLinearGradient(0, bot - bh, 0, bot);
      gr.addColorStop(0, basis); gr.addColorStop(1, basis + "a6");
      c.save(); schatten(c); c.fillStyle = gr; balken(c, cx - bw / 2, bot - bh, bw, bh, 12); c.fill(); c.restore();
      c.fillStyle = INK; c.font = "600 20px " + F; c.textAlign = "center"; c.fillText(fmt(v), cx, bot - bh - 30);
    });
    c.fillStyle = GRAU; c.font = "400 20px " + F; c.textAlign = "center";
    labels.forEach(function (l, i) { c.fillText(l, x + 20 + (i + 0.5) * (w - 40) / n, bot + 12); });
    c.textAlign = "left";
  }

  function reihenAus(sec) {
    sec = sec || {};
    var jahre = {};
    function ein(liste, fn) { (liste || []).forEach(function (p) { var y = String(p.y); jahre[y] = jahre[y] || {}; fn(jahre[y], p); }); }
    ein(sec.inc, function (j, p) { j.umsatz = p.revenue; j.gewinn = p.netIncome; });
    ein(sec.cf, function (j, p) { j.fcf = p.freeCashFlow != null ? p.freeCashFlow : (p.operatingCashFlow != null && p.capitalExpenditure != null ? p.operatingCashFlow - Math.abs(p.capitalExpenditure) : null); });
    ein(sec.dy, function (j, p) { j.dividende = p.v; });
    var ys = Object.keys(jahre).sort().slice(-6);
    function g(y, k) { return jahre[y][k] == null ? null : jahre[y][k]; }
    return {
      labels: ys,
      umsatz: ys.map(function (y) { return g(y, "umsatz") == null ? null : g(y, "umsatz") / 1e9; }),
      marge: ys.map(function (y) { var j = jahre[y]; return j.umsatz && j.gewinn != null ? j.gewinn / j.umsatz * 100 : null; }),
      dividende: ys.map(function (y) { return g(y, "dividende"); }),
      fcf: ys.map(function (y) { return g(y, "fcf") == null ? null : g(y, "fcf") / 1e9; })
    };
  }

  /* Fair Value: Modelle aus den Hub-Modellwerten, je Modell eine Farbe wie auf der Firmenseite */
  var METHODEN = {
    "Dividenden-Diskontierung": { farbe: "#7c3aed", kurz: "Dividende mit Wachstum, abgezinst" },
    "Graham-Zahl": { farbe: "#d97706", kurz: "Wurzel aus 22,5 × Gewinn × Buchwert" },
    "Free-Cashflow-Rendite": { farbe: "#2563eb", kurz: "Free Cashflow bei 5 % Zielrendite" },
    "Gewinnwachstum": { farbe: "#1a7a45", kurz: "Gewinn × faires KGV aus dem Wachstum" },
    "FFO-Multiplikator": { farbe: "#0891b2", kurz: "FFO je Aktie × 16 (REIT)" },
    "Substanzwert": { farbe: "#6b7280", kurz: "Buchwert je Aktie (Bank oder Versicherer)" }
  };
  function fan(c, x, y, w, h, fv) {
    c.fillStyle = INK; c.font = "700 28px " + F; c.textAlign = "left"; c.textBaseline = "top";
    c.fillText("Fair Value nach Free-Cashflow-Rendite", x, y);
    var top = y + 56, bot = y + h - 16, xl1 = x + w * 0.40, x0 = x + w * 0.52, x1 = x + w - 170;
    var hist = (fv.verlauf || []).map(function (v) { return v[1]; });
    var all = (fv.modelle || []).map(function (m) { return m.wert; }).concat(hist, [fv.kurs]);
    var lo = Math.min.apply(null, all) * 0.92, hi = Math.max.apply(null, all) * 1.04, span = (hi - lo) || 1;
    function Y(v) { return bot - (v - lo) / span * (bot - top); }
    if (hist.length > 1) {
      c.strokeStyle = INK; c.lineWidth = 4; c.lineJoin = "round"; c.beginPath();
      hist.forEach(function (v, i) { var px = x + i * (xl1 - x) / (hist.length - 1); if (i) c.lineTo(px, Y(v)); else c.moveTo(px, Y(v)); });
      c.stroke();
    }
    var yk = Y(fv.kurs);
    fv.modelle.forEach(function (m0) {
      var m = METHODEN[m0.name] || { farbe: VERDE }, yy = Y(m0.wert);
      c.strokeStyle = m.farbe; c.lineWidth = 4; c.beginPath(); c.moveTo(x0, yk); c.lineTo(x1, yy); c.stroke();
      c.fillStyle = m.farbe; c.beginPath(); c.arc(x1, yy, 8, 0, Math.PI * 2); c.fill();
      c.textAlign = "left"; c.font = "700 26px " + F; c.fillText(de(m0.wert, 2), x1 + 16, yy - 14);
    });
    c.fillStyle = INK; c.beginPath(); c.arc(x0, yk, 9, 0, Math.PI * 2); c.fill();
    c.font = "600 22px " + F; c.textAlign = "center"; c.fillText("Heute " + de(fv.kurs, 2) + " " + (fv.waehrung || ""), x0, yk + 18);
    c.textAlign = "left";
  }

  function zeichnen(D, kurs, logo, bg, fv) {
    var cv = document.createElement("canvas"); cv.width = W; cv.height = H;
    var c = cv.getContext("2d"), kz = D.kz || {}, r = reihenAus(D.sec);
    c.fillStyle = "#ffffff"; c.fillRect(0, 0, W, H);
    if (bg) { c.drawImage(bg, 0, 0, W, H); }
    /* Kopf: Logo links, Name daneben (unter dem grünen Balken der Vorlage) */
    var lx = 60, ly = 232, ls = 100;
    if (logo) { c.drawImage(logo, lx, ly, ls, ls); }
    else { c.fillStyle = "#e7f3ec"; c.fillRect(lx, ly, ls, ls); c.fillStyle = VERDE; c.font = "700 54px " + F; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(String(D.name || D.sym || "?").slice(0, 1).toUpperCase(), lx + ls / 2, ly + ls / 2); }
    c.textAlign = "left"; c.textBaseline = "top";
    c.fillStyle = INK; c.font = "700 46px " + F; c.fillText(D.name || D.sym, lx + ls + 26, ly + 10);
    c.fillStyle = GRAU; c.font = "400 28px " + F; c.fillText(D.sym, lx + ls + 26, ly + 66);
    /* Kurs der letzten 30 Tage: Linie mit Start, Ende, Hoch und Tief beschriftet, Veraenderung in Prozent */
    var y = 690;
    c.fillStyle = INK; c.font = "700 32px " + F; c.fillText("Kursverlauf 1M", 60, y);
    var werte = kurs.map(function (k) { return k[1]; });
    if (werte.length >= 2) {
      var ch = (werte[werte.length - 1] / werte[0] - 1) * 100;
      c.font = "700 32px " + F; c.textAlign = "right"; c.fillStyle = ch >= 0 ? VERDE : "#b91c1c";
      c.fillText((ch >= 0 ? "+" : "−") + de(Math.abs(ch), 1) + " %", 1020, y); c.textAlign = "left";
      kurslinie(c, 60, y + 60, 960, 270, kurs);
    } else {
      c.fillStyle = GRAU; c.font = "400 26px " + F; c.fillText("Noch zu wenig eigene Kurse für ein Diagramm.", 60, y + 70);
    }
    /* Kennzahlen */
    y = 1055;
    var fw = kz.kgv_forward != null ? kz.kgv_forward : (kz.kgv_erw != null ? kz.kgv_erw : null);
    var zeilen = [
      ["KGV", kz.kgv != null ? de(kz.kgv, 1) + (fw != null ? "  (Forward " + de(fw, 1) + ")" : "") : "–"],
      ["Dividende je Aktie", kz.dividende != null ? de(kz.dividende, 2) + " €" + (kz.rendite != null ? "  (Rendite " + de(kz.rendite, 1) + " %)" : "") : "–"],
      ["Ausschüttung auf den Cashflow", kz.fcf_ausschuettung != null ? de(kz.fcf_ausschuettung, 1) + " %" : "–"]
    ];
    zeilen.forEach(function (z, i) {
      var yy = y + i * 70;
      c.strokeStyle = INK; c.lineWidth = 2; c.beginPath(); c.moveTo(60, yy); c.lineTo(1020, yy); c.stroke();
      c.fillStyle = "#262626"; c.font = "700 28px " + F; c.fillText(z[0], 60, yy + 32);
      c.fillStyle = INK; c.font = "400 32px " + F; c.textAlign = "right"; c.fillText(z[1], 1020, yy + 29); c.textAlign = "left";
    });
    c.strokeStyle = INK; c.lineWidth = 2; c.beginPath(); c.moveTo(60, y + 3 * 70); c.lineTo(1020, y + 3 * 70); c.stroke();
    /* Fair Value oben in voller Breite, darunter Legende mit den vier Methoden, unten drei Diagramme */
    if (fv && fv.modelle && fv.modelle.length) {
      fan(c, 60, 1280, 960, 290, fv);
      fv.modelle.forEach(function (m0, i) {
        var m = METHODEN[m0.name] || { farbe: VERDE, kurz: "" }, yy = 1590 + i * 34;
        c.fillStyle = m.farbe; c.fillRect(60, yy + 8, 18, 18);
        c.fillStyle = INK; c.font = "600 24px " + F; c.textAlign = "left"; c.textBaseline = "top";
        c.fillText(m0.name + ": " + de(m0.wert, 2) + " " + (fv.waehrung || "") + ", " + m.kurz, 92, yy + 4);
      });
    }
    var yB = 1745;
    saeulen(c, 40, yB, 320, 165, "Umsatz (Mrd. €)", r.labels, r.umsatz, function (v) { return de(v, 1); }, "#1e40af");
    saeulen(c, 380, yB, 320, 165, "Dividende (€)", r.labels, r.dividende, function (v) { return de(v, 2); }, "#8cc63f");
    linie(c, 720, yB, 320, 165, "Free Cashflow (Mrd. €)", r.labels, r.fcf, function (v) { return de(v, 2); }, "#2563eb");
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
    Promise.all([kurse30(D.isin), loadImg(ROOT + "assets/logos/hub/" + String(D.sym || "").toUpperCase() + ".png"), loadImg(ROOT + "assets/story-vorlagen/daten-fakten.png"), fetchJson(ROOT + "data/fair-value/" + encodeURIComponent(String(D.sym || "").toUpperCase()) + ".json")]).then(function (v) {
      return zeichnen(D, v[0], v[1], v[2], v[3]);
    }).then(function (blob) {
      if (!blob) return;
      img.src = URL.createObjectURL(blob);
      document.getElementById("fa-story-teilen").onclick = function () { teilen(blob, dateiname); };
    });
  }

  window.FirmaStory = { open: oeffnen };
})();
