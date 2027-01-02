/* Wirtschaftsdaten: Linien-, Stufen- und Säulendiagramme mit wählbarem Zeitraum. Werte stehen in #wd-daten. */
(function () {
  var q = document.getElementById("wd-daten"); if (!q) return;
  var D = JSON.parse(q.textContent), W = 700, MO = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"], STD = [["1 Jahr", 1], ["5 Jahre", 5], ["10 Jahre", 10]];
  function de(v, n) { return v.toLocaleString("de-DE", { minimumFractionDigits: n, maximumFractionDigits: n }).replace("-", "−"); }
  function ms(s) { return Date.parse(s + "T00:00:00Z"); }
  function nice(r) { var p = Math.pow(10, Math.floor(Math.log10(r / 4))), f = r / 4 / p; return (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * p; }
  function malen(c, jahre) {
    var s = window.innerWidth < 600, H = s ? 400 : 290, f = s ? 23 : 13, R = s ? 62 : 46, T = 14, B = s ? 44 : 28, tag = 864e5;
    var t1 = Math.max.apply(0, c.l.map(function (l) { return ms(l[2][l[2].length - 1][0]); })), t0 = t1 - jahre * 365.25 * tag;
    var L = c.l.map(function (l) {
      var p = l[2].map(function (x) { return [ms(x[0]), x[1]]; }), i = 0; while (i < p.length - 1 && p[i][0] < t0) i++;
      var v = p.slice(i); if (c.stufe && i) v.unshift([t0, p[i - 1][1]]); if (c.stufe) v.push([t1, v[v.length - 1][1]]); return { n: l[0], f: l[1], p: v };
    });
    if (c.balken) { L[0].p = L[0].p.slice(-12 * jahre); }
    t0 = Math.max(t0, Math.min.apply(0, L.map(function (l) { return l.p[0][0]; })));
    var w = []; L.forEach(function (l) { l.p.forEach(function (p) { w.push(p[1]); }); }); if (c.balken || c.stufe) w.push(0);
    var lo = Math.min.apply(0, w), hi = Math.max.apply(0, w), st = nice(hi - lo || 1); lo = Math.floor(lo / st) * st; hi = Math.ceil(hi / st) * st;
    var PB = W - R, n = L[0].p.length;
    function X(t) { return (t - t0) / (t1 - t0) * PB; } function Y(v) { return T + (hi - v) / (hi - lo) * (H - T - B); }
    function XB(i) { return PB * (i + .5) / n; }
    var g = "", i, k;
    for (i = 0; i <= Math.round((hi - lo) / st); i++) { k = lo + i * st; g += '<line x1="0" x2="' + PB + '" y1="' + Y(k) + '" y2="' + Y(k) + '" stroke="' + (c.balken && Math.abs(k) < 1e-9 ? "#14202b" : "#e3e9e5") + '"/><text x="' + W + '" y="' + (Y(k) + f / 3) + '" text-anchor="end" font-size="' + f + '" fill="#55635b">' + de(k, st < 1 ? 1 : 0) + "</text>"; }
    for (i = 0; i < 4; i++) {
      var ix = Math.round((n - 1) * i / 3), d = new Date(c.balken ? L[0].p[ix][0] : t0 + (t1 - t0) * i / 3);
      g += '<text x="' + (c.balken ? (i === 0 ? 0 : i === 3 ? PB : XB(ix)) : PB * i / 3) + '" y="' + (H - 6) + '" text-anchor="' + (i ? (i === 3 ? "end" : "middle") : "start") + '" font-size="' + f + '" fill="#55635b">' + (jahre > 3 ? d.getUTCFullYear() : MO[d.getUTCMonth()] + " " + String(d.getUTCFullYear()).slice(2)) + "</text>";
    }
    if (c.ziel) g += '<line x1="0" x2="' + PB + '" y1="' + Y(c.ziel) + '" y2="' + Y(c.ziel) + '" stroke="#14202b" stroke-dasharray="6 6" stroke-opacity=".55"/>';
    if (c.balken) L[0].p.forEach(function (p, i) { var b = PB / n * .7, y = Y(Math.max(p[1], 0)); g += '<rect data-i="' + i + '" x="' + (XB(i) - b / 2) + '" y="' + y + '" width="' + b + '" height="' + Math.max(Math.abs(Y(p[1]) - Y(0)), 1) + '" fill="' + (p[1] < 0 ? "#8fb0e6" : "#99e6b1") + '"/>'; });
    else L.forEach(function (l) {
      var a = l.p.map(function (p, i) { var x = X(p[0]).toFixed(1), y = Y(p[1]).toFixed(1); return (i && c.stufe ? "H" + x + "V" + y : (i ? "L" : "M") + x + " " + y); }).join("");
      g += '<path d="' + a + '" fill="none" stroke="' + l.f + '" stroke-width="' + (s ? 4 : 2.5) + '" stroke-linejoin="round"/>';
    });
    var box = document.getElementById(c.id), tip = document.getElementById(c.id + "-tip");
    box.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + c.l.map(function (l) { return l[0]; }).join(", ") + '">' + g + '<line class="x" y1="' + T + '" y2="' + (H - B) + '" stroke="#14202b" stroke-opacity="0"/></svg>';
    var svg = box.firstChild, li = svg.querySelector(".x");
    function wert(l, t) { var b = l.p[0]; l.p.forEach(function (p) { if (c.stufe ? p[0] <= t : Math.abs(p[0] - t) < Math.abs(b[0] - t)) b = p; }); return b; }
    function text(t, vorne) { tip.innerHTML = "<b>" + vorne + "</b> " + L.map(function (l) { return (L.length > 1 ? l.n.replace(/ \(.*/, "") + " " : "") + de(wert(l, t)[1], c.n) + c.e; }).join(" · "); }
    function dat(t) { var d = new Date(t); return (c.stufe || c.id === "erst" ? d.getUTCDate() + ". " : "") + MO[d.getUTCMonth()] + " " + d.getUTCFullYear() + ":"; }
    function ruhe() { li.setAttribute("stroke-opacity", 0); text(t1, "Zuletzt:"); }
    function zeige(e) {
      var r = svg.getBoundingClientRect(), x = Math.max(0, Math.min(PB, ((e.touches ? e.touches[0].clientX : e.clientX) - r.left) / r.width * W)), t;
      if (c.balken) { var i = Math.min(n - 1, Math.floor(x / PB * n)); t = L[0].p[i][0]; x = XB(i); } else { t = t0 + x / PB * (t1 - t0); if (!c.stufe) { t = wert(L[0], t)[0]; x = X(t); } }
      li.setAttribute("x1", x); li.setAttribute("x2", x); li.setAttribute("stroke-opacity", .35); text(t, dat(t));
    }
    svg.addEventListener("mousemove", zeige); svg.addEventListener("touchstart", zeige, { passive: true }); svg.addEventListener("touchmove", zeige, { passive: true }); svg.addEventListener("mouseleave", ruhe); ruhe();
  }
  D.forEach(function (c) {
    c.an = c.an || 5; var tb = document.querySelector('[data-fuer="' + c.id + '"]');
    (c.z || STD).forEach(function (z) {
      var b = document.createElement("button"); b.type = "button"; b.textContent = z[0]; b.setAttribute("aria-pressed", z[1] === c.an);
      b.onclick = function () { c.an = z[1]; Array.prototype.forEach.call(tb.children, function (x) { x.setAttribute("aria-pressed", x === b); }); malen(c, c.an); }; tb.appendChild(b);
    });
    malen(c, c.an);
  });
  var br = window.innerWidth; window.addEventListener("resize", function () { if (Math.abs(window.innerWidth - br) > 40) { br = window.innerWidth; D.forEach(function (c) { malen(c, c.an); }); } });
})();
