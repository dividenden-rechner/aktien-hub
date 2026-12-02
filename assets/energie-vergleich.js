(function () {
  var el = document.getElementById('lv-data');
  if (!el) return;
  var D = JSON.parse(el.textContent), tab = document.getElementById('lv-tab');
  var farbe = {}, name = {};
  D.sp.forEach(function (s) { name[s[0]] = s[1]; farbe[s[0]] = s[2]; });
  function de(v, d) { return v.toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function dd(s) { var a = s.split('-'); return a.length === 3 ? a[2] + '.' + a[1] + '.' + a[0] : s; }
  function row(id) { return D.rows.filter(function (r) { return r.id === id; })[0]; }
  function bar(r) {
    var ks = Object.keys(r.v).sort(function (a, b) { return r.v[b] - r.v[a]; });
    var max = Math.max.apply(null, ks.map(function (k) { return r.v[k]; })) || 1, W = 640, L = 176, RR = 96, H = ks.length * 36 + 10, h = '';
    ks.forEach(function (k, i) {
      var y = 5 + i * 36, w = Math.max(2, (W - L - RR) * Math.max(r.v[k], 0) / max);
      h += '<text x="' + (L - 8) + '" y="' + (y + 20) + '" text-anchor="end" font-size="18" fill="#14202b"' + (k === 'DE' ? ' font-weight="700"' : '') + '>' + name[k] + '</text>' +
           '<rect x="' + L + '" y="' + y + '" width="' + w.toFixed(1) + '" height="26" rx="3" fill="' + (k === 'DE' ? '#2f9e5b' : k === 'US' ? '#3a6ea5' : k === 'EU' ? '#14202b' : '#b8c4bd') + '"/>' +
           '<text x="' + (L + w + 6).toFixed(1) + '" y="' + (y + 19) + '" font-size="18" fill="#14202b">' + de(r.v[k], r.d) + '</text>';
    });
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + r.t + ': Rangfolge der Länder">' + h + '</svg>';
  }
  function line(r) {
    var ks = Object.keys(r.h).filter(function (k) { return r.h[k].length > 1; }), all = [];
    ks.forEach(function (k) { r.h[k].forEach(function (p) { all.push(p[1]); }); });
    if (!all.length) return '<p class="qu">Kein Verlauf vorhanden.</p>';
    var lo = Math.min(0, Math.min.apply(null, all)), hi = Math.max.apply(null, all), W = 640, H = 240, L = 56, R = 8, T = 10, B = 22, h = '';
    for (var g = 0; g <= 4; g++) {
      var y = T + (H - T - B) * g / 4, v = hi - (hi - lo) * g / 4;
      h += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y + '" y2="' + y + '" stroke="#dfe5ea"/><text x="' + (L - 6) + '" y="' + (y + 5) + '" text-anchor="end" font-size="16" fill="#5d6b78">' + de(v, hi > 100 ? 0 : 1) + '</text>';
    }
    var d0 = '9999', d1 = '0000';
    ks.forEach(function (k) { r.h[k].forEach(function (p) { if (p[0] < d0) d0 = p[0]; if (p[0] > d1) d1 = p[0]; }); });
    var t0 = new Date(d0.length === 7 ? d0 + '-01' : d0.indexOf('S') > -1 ? d0.slice(0, 4) + (d0.slice(-1) === '1' ? '-01-01' : '-07-01') : d0).getTime();
    function tx(s) { var t = new Date(s.length === 7 ? s + '-01' : s.indexOf('S') > -1 ? s.slice(0, 4) + (s.slice(-1) === '1' ? '-01-01' : '-07-01') : s).getTime(); return t; }
    var t1 = tx(d1), span = (t1 - t0) || 1;
    ks.forEach(function (k) {
      var pts = r.h[k].map(function (q) { return (L + (W - L - R) * (tx(q[0]) - t0) / span).toFixed(1) + ',' + (T + (H - T - B) * (hi - q[1]) / ((hi - lo) || 1)).toFixed(1); }).join(' ');
      h += '<polyline fill="none" stroke="' + farbe[k] + '" stroke-width="' + (k === 'DE' ? 2.8 : 1.7) + '" stroke-linejoin="round" points="' + pts + '"/>';
    });
    var lg = ks.map(function (k) { return '<span><i style="background:' + farbe[k] + '"></i>' + name[k] + '</span>'; }).join('');
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + r.t + ': Verlauf">' + h + '</svg><div class="lg">' + lg + '</div><p class="ft">' + dd(d0) + ' bis ' + dd(d1) + '</p>';
  }
  var box = document.getElementById('lv-chart'), ct = document.getElementById('lv-ct'), cd = box.querySelector('.chart');
  tab.addEventListener('click', function (e) {
    var b = e.target.closest('button[data-m]');
    if (!b) return;
    var tr = b.closest('tr.zl'), r = row(tr.dataset.r), m = b.dataset.m, on = b.classList.contains('on');
    [].forEach.call(tab.querySelectorAll('button'), function (x) { x.classList.remove('on'); });
    if (on) { box.hidden = true; return; }
    b.classList.add('on');
    ct.textContent = r.t + (m === 'bar' ? ': Rangfolge' : ': Verlauf') + ' (' + r.u + ')';
    cd.innerHTML = m === 'bar' ? bar(r) : line(r);
    box.hidden = false;
    box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  });
})();
