/* Energiemarkt: Ölpreis mit wählbarem Zeitraum und Gasspeicher nach Speicherjahr. Daten stehen in #ew-daten. */
(function () {
  var q = document.getElementById("ew-daten"); if (!q) return;
  var D = JSON.parse(q.textContent), W = 700, MO = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"];
  function de(v, n) { return v.toLocaleString("de-DE", { minimumFractionDigits: n, maximumFractionDigits: n }); }
  function ms(s) { return Date.parse(s + "T00:00:00Z"); }
  function dat(s) { var p = s.split("-"); return +p[2] + ". " + MO[p[1] - 1] + " " + p[0]; }
  function schritt(r) { var p = Math.pow(10, Math.floor(Math.log10(r / 4))), f = r / 4 / p; return (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * p; }
  var schmal = function () { return window.innerWidth < 600; };

  function oel(tage) {
    var box = document.getElementById("oel"), tip = document.getElementById("oel-tip"), alle = D.brent, ende = ms(alle[alle.length - 1][0]);
    var v = alle.filter(function (p) { return ms(p[0]) >= ende - tage * 864e5; }); if (v.length < 2) v = alle.slice(-2);
    var s = schmal(), H = s ? 430 : 300, f = s ? 23 : 13, R = s ? 62 : 44, T = 14, B = s ? 44 : 28;
    var w = v.map(function (p) { return p[1]; }), lo = Math.min.apply(0, w), hi = Math.max.apply(0, w), st = schritt(hi - lo || 1);
    lo = Math.floor(lo / st) * st; hi = Math.ceil(hi / st) * st;
    var t0 = ms(v[0][0]), t1 = ms(v[v.length - 1][0]);
    function X(d) { return (ms(d) - t0) / (t1 - t0) * (W - R); } function Y(x) { return T + (hi - x) / (hi - lo) * (H - T - B); }
    var g = "", i, y;
    for (y = lo; y <= hi + st / 9; y += st) g += '<line x1="0" x2="' + (W - R) + '" y1="' + Y(y) + '" y2="' + Y(y) + '" stroke="#e3e9e5"/><text x="' + W + '" y="' + (Y(y) + f / 3) + '" text-anchor="end" font-size="' + f + '" fill="#55635b">' + de(y, st < 1 ? 1 : 0) + "</text>";
    for (i = 0; i < 4; i++) {
      var d = new Date(t0 + (t1 - t0) * i / 3), l = tage > 120 ? MO[d.getUTCMonth()] + " " + String(d.getUTCFullYear()).slice(2) : d.getUTCDate() + ". " + MO[d.getUTCMonth()];
      g += '<text x="' + (W - R) * i / 3 + '" y="' + (H - 6) + '" text-anchor="' + (i ? (i === 3 ? "end" : "middle") : "start") + '" font-size="' + f + '" fill="#55635b">' + l + "</text>";
    }
    var L = v.map(function (p) { return X(p[0]).toFixed(1) + " " + Y(p[1]).toFixed(1); }).join("L"), z = v[v.length - 1];
    box.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Ölpreis Brent, ' + de(v[0][1], 2) + " auf " + de(z[1], 2) + ' Dollar">' + g + '<path d="M0 ' + Y(lo) + "L" + L + "L" + X(z[0]) + " " + Y(lo) + 'Z" fill="#99e6b1" fill-opacity=".35"/><path d="M' + L + '" fill="none" stroke="#17693a" stroke-width="' + (s ? 4 : 2.5) + '" stroke-linejoin="round"/>' +
      '<line y1="' + T + '" y2="' + (H - B) + '" stroke="#14202b" stroke-opacity="0"/><circle r="' + (s ? 8 : 5) + '" cx="' + X(z[0]) + '" cy="' + Y(z[1]) + '" fill="#17693a" stroke="#fff" stroke-width="2"/></svg>';
    var svg = box.firstChild, li = svg.querySelectorAll("line"), lin = li[li.length - 1], pu = svg.querySelector("circle");
    function ruhe() { lin.setAttribute("stroke-opacity", 0); pu.setAttribute("cx", X(z[0])); pu.setAttribute("cy", Y(z[1])); var p = (z[1] / v[0][1] - 1) * 100; tip.textContent = "Seit " + dat(v[0][0]) + ": " + (p < 0 ? "−" : "+") + de(Math.abs(p), 1) + " %"; }
    function zeige(e) {
      var r = svg.getBoundingClientRect(), x = ((e.touches ? e.touches[0].clientX : e.clientX) - r.left) / r.width * W, b = v[0];
      v.forEach(function (p) { if (Math.abs(X(p[0]) - x) < Math.abs(X(b[0]) - x)) b = p; });
      lin.setAttribute("x1", X(b[0])); lin.setAttribute("x2", X(b[0])); lin.setAttribute("stroke-opacity", .35); pu.setAttribute("cx", X(b[0])); pu.setAttribute("cy", Y(b[1]));
      tip.textContent = dat(b[0]) + ": " + de(b[1], 2) + " Dollar";
    }
    svg.addEventListener("mousemove", zeige); svg.addEventListener("touchstart", zeige, { passive: true }); svg.addEventListener("touchmove", zeige, { passive: true }); svg.addEventListener("mouseleave", ruhe); ruhe();
  }
  function gas() {
    var box = document.getElementById("gas"); if (!box || !D.gas) return;
    var s = schmal(), H = s ? 430 : 360, f = s ? 23 : 19, R = s ? 62 : 54, T = 12, B = s ? 44 : 38, F = ["#b9c6be", "#8fb0e6", "#17693a"].slice(-D.gas.length), g = "";
    function X(d) { return d / 365 * (W - R); } function Y(x) { return T + (100 - x) / 100 * (H - T - B); }
    [0, 25, 50, 75, 100].forEach(function (y) { g += '<line x1="0" x2="' + (W - R) + '" y1="' + Y(y) + '" y2="' + Y(y) + '" stroke="#e3e9e5"/><text x="' + W + '" y="' + (Y(y) + f / 3) + '" text-anchor="end" font-size="' + f + '" fill="#55635b">' + y + "</text>"; });
    [["Jul", 0], ["Okt", 92], ["Jan", 184], ["Apr", 274]].forEach(function (m) { g += '<text x="' + X(m[1]) + '" y="' + (H - 6) + '" font-size="' + f + '" fill="#55635b">' + m[0] + "</text>"; });
    D.gas.forEach(function (j, i) {
      var l = i === D.gas.length - 1, z = j[1][j[1].length - 1];
      g += '<path d="M' + j[1].map(function (p) { return X(p[0]).toFixed(1) + " " + Y(p[1]).toFixed(1); }).join("L") + '" fill="none" stroke="' + F[i] + '" stroke-width="' + (l ? 5 : 3) + '" stroke-linejoin="round"/>' + (l ? '<circle r="8" cx="' + X(z[0]) + '" cy="' + Y(z[1]) + '" fill="' + F[i] + '" stroke="#fff" stroke-width="2"/>' : "");
    });
    box.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Füllstand der deutschen Gasspeicher im Vergleich der Winter">' + g + "</svg>";
    document.getElementById("gas-lg").innerHTML = D.gas.map(function (j, i) { return '<span><i style="background:' + F[i] + '"></i>Winter ' + j[0] + "</span>"; }).reverse().join("");
  }
  var Z = [["1 Monat", 31], ["3 Monate", 92], ["1 Jahr", 365], ["3 Jahre", 1096]], tb = document.getElementById("oel-tabs"), an = 365;
  Z.forEach(function (z) {
    var b = document.createElement("button"); b.type = "button"; b.textContent = z[0]; b.setAttribute("aria-pressed", z[1] === an);
    b.onclick = function () { an = z[1]; Array.prototype.forEach.call(tb.children, function (c) { c.setAttribute("aria-pressed", c === b); }); oel(an); }; tb.appendChild(b);
  });
  var we = document.getElementById("oel-we"); if (we && Date.now() >= Date.parse(we.getAttribute("data-bis"))) we.hidden = true;
  oel(an); gas();
  var br = window.innerWidth; window.addEventListener("resize", function () { if (Math.abs(window.innerWidth - br) > 40) { br = window.innerWidth; oel(an); gas(); } });
})();
