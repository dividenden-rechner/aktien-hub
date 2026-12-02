(function () {
  var el = document.getElementById('lv-data');
  if (!el) return;
  var D = JSON.parse(el.textContent), tab = document.getElementById('lv-tab'), ctl = document.getElementById('lv-ctl');
  var box = document.getElementById('lv-chart'), ct = document.getElementById('lv-ct'), cd = box.querySelector('.chart');
  var farbe = {}, name = {}, order = [];
  D.sp.forEach(function (s) { name[s[0]] = s[1]; farbe[s[0]] = s[2]; order.push(s[0]); });
  var st = { o: window.innerWidth < 760 ? 'links' : 'oben', g: 0, chart: null };
  function de(v, d) { return v.toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function dd(s) { var a = s.split('-'); return a.length === 3 ? a[2] + '.' + a[1] + '.' + a[0] : (s.indexOf('S') > -1 ? s.slice(-1) + '. Halbjahr ' + s.slice(0, 4) : s); }
  function zelle(v, f, d) {
    if (v === undefined || v === null) return null;
    if (f === 'pct') return (v > 0.05 ? '+' : v < -0.05 ? '−' : '±') + (Math.abs(v) >= 0.05 ? de(Math.abs(v), 1) + ' %' : '0 %');
    if (f === 'pp') return (v > 0.05 ? '+' : v < -0.05 ? '−' : '±') + (Math.abs(v) >= 0.05 ? de(Math.abs(v), 1) : '0');
    return de(v, d);
  }
  function td(g, col, cc, extra) {
    var v = col.v[cc];
    return v === undefined ? '<td class="v na">–</td>' : '<td class="v' + (extra || '') + '" title="Stand ' + dd(col.s[cc]) + '">' + zelle(v, col.f, g.d) + '</td>';
  }
  function selMark(gi, ci) { return st.chart && st.chart.gi === gi && st.chart.ci === ci ? ' sel' : ''; }

  function renderOben() {
    var h = '<thead><tr><th scope="col">Kennzahl</th>' + order.map(function (c) { return '<th scope="col">' + name[c] + '</th>'; }).join('') + '</tr></thead><tbody>';
    D.g.forEach(function (g, gi) {
      h += '<tr class="gh"><th colspan="' + (order.length + 1) + '">' + g.t + ' <span class="u">' + g.u + '</span> <button type="button" class="bt" data-act="line" data-g="' + gi + '" style="margin-left:8px;font:600 .72rem/1 inherit;border:1px solid #2f9e5b;background:#fff;color:#2f9e5b;border-radius:4px;padding:5px 8px;cursor:pointer">Verlauf</button></th></tr>';
      g.cols.forEach(function (col, ci) {
        h += '<tr><th scope="row" class="lh kk' + selMark(gi, ci) + '" data-act="bar" data-g="' + gi + '" data-c="' + ci + '">' + col.t + '</th>' +
          order.map(function (cc) { return td(g, col, cc, selMark(gi, ci)); }).join('') + '</tr>';
      });
    });
    tab.innerHTML = h + '</tbody>';
  }
  function renderLinks() {
    var g = D.g[st.g];
    var h = '<thead><tr><th scope="col">Land</th>' + g.cols.map(function (c, ci) { return '<th scope="col" class="kk' + selMark(st.g, ci) + '" data-act="bar" data-g="' + st.g + '" data-c="' + ci + '">' + c.t + '</th>'; }).join('') + '</tr></thead><tbody>';
    order.forEach(function (cc) {
      if (!g.cols.some(function (c) { return c.v[cc] !== undefined; })) return;
      h += '<tr><th scope="row" class="lh"' + (cc === 'DE' ? ' style="font-weight:700"' : '') + '>' + name[cc] + '</th>' + g.cols.map(function (c, ci) { return td(g, c, cc, selMark(st.g, ci)); }).join('') + '</tr>';
    });
    tab.innerHTML = h + '</tbody>';
  }
  function renderCtl() {
    var h = '<button type="button" data-act="orient">' + (st.o === 'oben' ? 'Tabelle drehen: Länder untereinander' : 'Tabelle drehen: Länder nebeneinander') + '</button>';
    if (st.o === 'links') {
      D.g.forEach(function (g, gi) { h += '<button type="button" data-act="grp" data-g="' + gi + '"' + (gi === st.g ? ' class="on"' : '') + '>' + g.t + '</button>'; });
      h += '<button type="button" data-act="line" data-g="' + st.g + '">Verlauf als Grafik</button>';
    }
    ctl.innerHTML = h + '<span class="hint" style="flex-basis:100%">' + (st.o === 'links' ? 'Spaltenkopf antippen: Rangfolge als Balkengrafik.' : 'Zeile antippen: Rangfolge als Balkengrafik. „Verlauf“ zeigt die Entwicklung.') + '</span>';
    ctl.hidden = false;
  }
  function render() { (st.o === 'oben' ? renderOben : renderLinks)(); renderCtl(); }

  function bar(g, col) {
    var ks = Object.keys(col.v).sort(function (a, b) { return col.v[b] - col.v[a]; });
    var mx = Math.max.apply(null, ks.map(function (k) { return Math.abs(col.v[k]); })) || 1, W = 640, L = 176, RR = 110, H = ks.length * 36 + 10, h = '';
    ks.forEach(function (k, i) {
      var y = 5 + i * 36, w = Math.max(2, (W - L - RR) * Math.abs(col.v[k]) / mx);
      h += '<text x="' + (L - 8) + '" y="' + (y + 20) + '" text-anchor="end" font-size="18" fill="#14202b"' + (k === 'DE' ? ' font-weight="700"' : '') + '>' + name[k] + '</text>' +
        '<rect x="' + L + '" y="' + y + '" width="' + w.toFixed(1) + '" height="26" rx="3" fill="' + (k === 'DE' ? '#2f9e5b' : k === 'US' ? '#3a6ea5' : k === 'EU' ? '#14202b' : '#b8c4bd') + '"/>' +
        '<text x="' + (L + w + 6).toFixed(1) + '" y="' + (y + 20) + '" font-size="18" fill="#14202b">' + zelle(col.v[k], col.f, g.d) + '</text>';
    });
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + g.t + ' ' + col.t + ': Rangfolge der Länder">' + h + '</svg>';
  }
  function tx(s) { return new Date(s.length === 7 ? s + '-01' : s.indexOf('S') > -1 ? s.slice(0, 4) + (s.slice(-1) === '1' ? '-01-01' : '-07-01') : s).getTime(); }
  function line(g) {
    var ks = order.filter(function (k) { return g.h[k] && g.h[k].length > 1; }), all = [];
    ks.forEach(function (k) { g.h[k].forEach(function (p) { all.push(p[1]); }); });
    if (!all.length) return '<p class="hint">Kein Verlauf vorhanden.</p>';
    var lo = Math.min(0, Math.min.apply(null, all)), hi = Math.max.apply(null, all), W = 640, H = 240, L = 56, R = 8, T = 10, B = 22, h = '';
    for (var i = 0; i <= 4; i++) {
      var y = T + (H - T - B) * i / 4, v = hi - (hi - lo) * i / 4;
      h += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y + '" y2="' + y + '" stroke="#dfe5ea"/><text x="' + (L - 6) + '" y="' + (y + 5) + '" text-anchor="end" font-size="16" fill="#5d6b78">' + de(v, hi > 100 ? 0 : 1) + '</text>';
    }
    var d0 = '9999', d1 = '0000';
    ks.forEach(function (k) { g.h[k].forEach(function (p) { if (p[0] < d0) d0 = p[0]; if (p[0] > d1) d1 = p[0]; }); });
    var t0 = tx(d0), span = (tx(d1) - t0) || 1;
    ks.forEach(function (k) {
      var pts = g.h[k].map(function (q) { return (L + (W - L - R) * (tx(q[0]) - t0) / span).toFixed(1) + ',' + (T + (H - T - B) * (hi - q[1]) / ((hi - lo) || 1)).toFixed(1); }).join(' ');
      h += '<polyline fill="none" stroke="' + farbe[k] + '" stroke-width="' + (k === 'DE' ? 2.8 : 1.7) + '" stroke-linejoin="round" points="' + pts + '"/>';
    });
    var lg = ks.map(function (k) { return '<span><i style="background:' + farbe[k] + '"></i>' + name[k] + '</span>'; }).join('');
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + g.t + ': Verlauf">' + h + '</svg><div class="lg">' + lg + '</div><p class="ft">' + dd(d0) + ' bis ' + dd(d1) + '</p>';
  }
  function show(title, html) { ct.textContent = title; cd.innerHTML = html; box.hidden = false; box.scrollIntoView({ behavior: 'smooth', block: 'nearest' }); }

  function onClick(e) {
    var b = e.target.closest('[data-act]');
    if (!b) return;
    var act = b.dataset.act, gi = +b.dataset.g, ci = +b.dataset.c;
    if (act === 'orient') { st.o = st.o === 'oben' ? 'links' : 'oben'; st.chart = null; box.hidden = true; render(); return; }
    if (act === 'grp') { st.g = gi; st.chart = null; box.hidden = true; render(); return; }
    if (act === 'bar') { var g = D.g[gi], col = g.cols[ci]; st.chart = { gi: gi, ci: ci }; render(); show(g.t + ': ' + col.t + ' (' + (col.f === 'pct' ? 'Prozent' : col.f === 'pp' ? 'Prozentpunkte' : g.u) + ')', bar(g, col)); return; }
    if (act === 'line') { st.chart = null; render(); show(D.g[gi].t + ': Verlauf (' + D.g[gi].u + ')', line(D.g[gi])); }
  }
  tab.addEventListener('click', onClick);
  ctl.addEventListener('click', onClick);
  render();
})();
