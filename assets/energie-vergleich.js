(function () {
  var el = document.getElementById('lv-data');
  if (!el) return;
  var D = JSON.parse(el.textContent);
  var box = document.getElementById('lv-box'), svg = document.getElementById('lv-svg'), leg = document.getElementById('lv-ax');
  function fmt(v) { return Math.round(v).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
  function dd(s) { var a = s.split('-'); return a[2] + '.' + a[1] + '.' + a[0]; }
  function draw() {
    var ids = [].slice.call(box.querySelectorAll('input:checked')).map(function (i) { return i.value; });
    var all = [];
    ids.forEach(function (k) { D[k].p.forEach(function (p) { all.push(p[1]); }); });
    if (!all.length) { svg.innerHTML = ''; leg.textContent = 'Land auswählen'; return; }
    var lo = Math.min(0, Math.min.apply(null, all)), hi = Math.max.apply(null, all);
    var W = 640, H = 240, L = 44, R = 8, T = 10, B = 22, h = '';
    for (var g = 0; g <= 4; g++) {
      var y = T + (H - T - B) * g / 4, v = hi - (hi - lo) * g / 4;
      h += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y + '" y2="' + y + '" stroke="#dfe5ea"/>' +
           '<text x="' + (L - 6) + '" y="' + (y + 4) + '" text-anchor="end" font-size="11" fill="#5d6b78">' + fmt(v) + '</text>';
    }
    var first = D[ids[0]].p;
    ids.forEach(function (k) {
      var p = D[k].p, n = p.length;
      var pts = p.map(function (q, i) {
        return (L + (W - L - R) * i / (n - 1)).toFixed(1) + ',' + (T + (H - T - B) * (hi - q[1]) / ((hi - lo) || 1)).toFixed(1);
      }).join(' ');
      h += '<polyline fill="none" stroke="' + D[k].c + '" stroke-width="' + (k === 'strom-de' ? 2.6 : 1.8) + '" stroke-linejoin="round" points="' + pts + '"/>';
    });
    svg.innerHTML = h;
    leg.textContent = dd(first[0][0]) + ' bis ' + dd(first[first.length - 1][0]);
  }
  box.addEventListener('change', draw);
  draw();
  var tb = document.getElementById('lv-tab');
  [].forEach.call(tb.querySelectorAll('th'), function (th, ci) {
    th.style.cursor = 'pointer';
    th.addEventListener('click', function () {
      var rows = [].slice.call(tb.tBodies[0].rows), asc = th.dataset.a !== '1';
      [].forEach.call(tb.querySelectorAll('th'), function (x) { x.dataset.a = ''; });
      th.dataset.a = asc ? '1' : '';
      rows.sort(function (a, b) {
        if (ci === 0) return asc ? a.textContent.localeCompare(b.textContent, 'de') : b.textContent.localeCompare(a.textContent, 'de');
        var x = parseFloat(a.cells[ci].dataset.v), y = parseFloat(b.cells[ci].dataset.v);
        return asc ? x - y : y - x;
      });
      rows.forEach(function (r) { tb.tBodies[0].appendChild(r); });
    });
  });
})();
