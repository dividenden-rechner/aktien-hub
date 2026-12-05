/* Rohstoffe: Klick auf eine Zeile öffnet darunter den Verlauf (Daten aus daten/<id>.json), Zeitraum wählbar, Werte beim Darüberfahren oder Antippen. */
(function () {
  var Z = [["1 Monat", 31], ["3 Monate", 92], ["1 Jahr", 366], ["5 Jahre", 1830], ["10 Jahre", 3660]];
  var cache = {};
  function de(v, dez) { return v.toLocaleString("de-DE", { minimumFractionDigits: dez, maximumFractionDigits: dez }); }
  function dez(v) { return Math.abs(v) >= 1000 ? 0 : (Math.abs(v) >= 100 ? 1 : 2); }
  function dat(s) { var p = s.split("-"); return p[2] + "." + p[1] + "." + p[0]; }
  function laden(id) {
    if (!cache[id]) cache[id] = fetch("daten/" + id + ".json").then(function (r) { return r.json(); });
    return cache[id];
  }
  function zeichne(box, d, tage) {
    var pts = d.d, ende = new Date(pts[pts.length - 1][0] + "T00:00:00Z");
    var von = new Date(ende.getTime() - tage * 86400000).toISOString().slice(0, 10);
    var v = pts.filter(function (p) { return p[0] >= von; });
    if (v.length < 2) v = pts.slice(-2);
    var lo = Infinity, hi = -Infinity;
    v.forEach(function (p) { if (p[1] < lo) lo = p[1]; if (p[1] > hi) hi = p[1]; });
    var pad = (hi - lo) * .08 || 1; lo -= pad; hi += pad;
    var W = 720, H = 280, L = 56, R = 10, T = 10, B = 26, n = v.length;
    var t0 = new Date(v[0][0] + "T00:00:00Z").getTime(), t1 = new Date(v[n - 1][0] + "T00:00:00Z").getTime() || t0 + 1;
    function X(s) { return L + (new Date(s + "T00:00:00Z").getTime() - t0) / ((t1 - t0) || 1) * (W - L - R); }
    function Y(x) { return T + (hi - x) / (hi - lo) * (H - T - B); }
    var g = "", i;
    for (i = 0; i < 5; i++) {
      var yv = lo + (hi - lo) * i / 4, yy = Y(yv);
      g += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + yy.toFixed(1) + '" y2="' + yy.toFixed(1) + '" stroke="currentColor" stroke-opacity=".12"/>' +
        '<text x="' + (L - 6) + '" y="' + (yy + 4).toFixed(1) + '" text-anchor="end" font-size="11" fill="currentColor" fill-opacity=".65">' + de(yv, dez(hi)) + "</text>";
    }
    var spann = tage, last = "";
    for (i = 0; i <= 5; i++) {
      var tt = t0 + (t1 - t0) * i / 5, dd = new Date(tt), lab;
      lab = spann > 800 ? String(dd.getUTCFullYear()) : (spann > 120 ? ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"][dd.getUTCMonth()] + " " + String(dd.getUTCFullYear()).slice(2) : dd.getUTCDate() + "." + (dd.getUTCMonth() + 1) + ".");
      if (lab === last) continue; last = lab;
      g += '<text x="' + (L + (W - L - R) * i / 5).toFixed(1) + '" y="' + (H - 7) + '" text-anchor="' + (i === 0 ? "start" : (i === 5 ? "end" : "middle")) + '" font-size="11" fill="currentColor" fill-opacity=".65">' + lab + "</text>";
    }
    var xy = v.map(function (p) { return X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1); }).join(" L");
    var flaeche = "M" + X(v[0][0]).toFixed(1) + "," + (H - B) + " L" + xy + " L" + X(v[n - 1][0]).toFixed(1) + "," + (H - B) + "Z";
    box.querySelector(".cv").innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Verlauf ' + d.name + '">' + g +
      '<path d="' + flaeche + '" fill="#2f9e5b" fill-opacity=".08"/><path d="M' + xy + '" fill="none" stroke="#2f9e5b" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>' +
      '<line class="ch" y1="' + T + '" y2="' + (H - B) + '" stroke="#14202b" stroke-opacity=".4" visibility="hidden"/><circle class="dot" r="4" fill="#2f9e5b" stroke="#fff" stroke-width="2" visibility="hidden"/></svg>';
    var a = v[0][1], b = v[n - 1][1], p = (b / a - 1) * 100, mx = Math.max.apply(null, v.map(function (q) { return q[1]; })), mn = Math.min.apply(null, v.map(function (q) { return q[1]; }));
    var dz = dez(b);
    box.querySelector(".zf").textContent = "Veränderung im Zeitraum: " + (p >= 0 ? "▲ " : "▼ ") + de(Math.abs(p), 1) + " % · Hoch " + de(mx, dz) + " · Tief " + de(mn, dz) + " · " + d.einheit;
    var tip = box.querySelector(".tip"); tip.textContent = "Letzter Stand " + dat(v[n - 1][0]) + ": " + de(b, dz);
    var svg = box.querySelector("svg"), ch = svg.querySelector(".ch"), dot = svg.querySelector(".dot");
    function zeige(ev) {
      var r = svg.getBoundingClientRect(), cx = (ev.touches ? ev.touches[0].clientX : ev.clientX);
      var px = (cx - r.left) / r.width * W, best = 0, bd = 1e9;
      for (var k = 0; k < n; k++) { var dx = Math.abs(X(v[k][0]) - px); if (dx < bd) { bd = dx; best = k; } }
      var q = v[best], x = X(q[0]), y = Y(q[1]);
      ch.setAttribute("x1", x); ch.setAttribute("x2", x); ch.setAttribute("visibility", "visible");
      dot.setAttribute("cx", x); dot.setAttribute("cy", y); dot.setAttribute("visibility", "visible");
      tip.textContent = dat(q[0]) + ": " + de(q[1], dz);
    }
    svg.addEventListener("mousemove", zeige); svg.addEventListener("touchstart", zeige, { passive: true }); svg.addEventListener("touchmove", zeige, { passive: true });
    svg.addEventListener("mouseleave", function () { ch.setAttribute("visibility", "hidden"); dot.setAttribute("visibility", "hidden"); tip.textContent = "Letzter Stand " + dat(v[n - 1][0]) + ": " + de(b, dz); });
  }
  function oeffne(tr) {
    var id = tr.getAttribute("data-id"), nxt = tr.nextElementSibling;
    if (nxt && nxt.classList.contains("cr")) { nxt.parentNode.removeChild(nxt); tr.setAttribute("aria-expanded", "false"); return; }
    var neu = document.createElement("tr"); neu.className = "cr";
    var td = document.createElement("td"); td.colSpan = tr.children.length; neu.appendChild(td);
    td.innerHTML = '<div class="rc"><div class="bt" role="group" aria-label="Zeitraum"></div><div class="zf"></div><div class="cv">Lade Verlauf …</div><div class="tip" aria-live="polite"></div><div class="hint">Mit der Maus über die Grafik fahren oder sie antippen, um einzelne Tageswerte zu sehen.</div></div>';
    tr.parentNode.insertBefore(neu, tr.nextSibling); tr.setAttribute("aria-expanded", "true");
    var box = td.firstChild, bt = box.querySelector(".bt");
    laden(id).then(function (d) {
      var gewaehlt = 366;
      Z.forEach(function (z) {
        var b = document.createElement("button"); b.type = "button"; b.textContent = z[0];
        if (z[1] === gewaehlt) b.className = "on";
        b.addEventListener("click", function () { Array.prototype.forEach.call(bt.children, function (c) { c.className = ""; }); b.className = "on"; zeichne(box, d, z[1]); });
        bt.appendChild(b);
      });
      zeichne(box, d, gewaehlt);
    }).catch(function () { box.querySelector(".cv").textContent = "Der Verlauf konnte nicht geladen werden."; });
  }
  document.addEventListener("click", function (e) { var tr = e.target.closest && e.target.closest("tr.rz"); if (tr) oeffne(tr); });
  document.addEventListener("keydown", function (e) { if ((e.key === "Enter" || e.key === " ") && e.target.classList && e.target.classList.contains("rz")) { e.preventDefault(); oeffne(e.target); } });
})();
