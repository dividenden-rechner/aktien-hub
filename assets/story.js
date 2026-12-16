/* Story-Bild (1080x1920) auf den Vorlagen aus assets/story-vorlagen. Wird von den Artikelseiten (Teilen) und der Werkstatt genutzt. */
(function () {
  var base = (document.currentScript && document.currentScript.src || "").replace(/story\.js.*$/, "");
  var fontsReady = null;
  function fonts() {
    if (fontsReady) return fontsReady;
    fontsReady = Promise.all([["400", "Inter-Regular.otf"], ["700", "Inter-Bold.otf"]].map(function (f) {
      try { var ff = new FontFace("InterS", "url(" + base + "fonts/" + f[1] + ")", { weight: f[0] }); return ff.load().then(function (x) { document.fonts.add(x); }); } catch (e) { return Promise.resolve(); }
    })).catch(function () {});
    return fontsReady;
  }
  function load(u) {
    return new Promise(function (res) { if (!u) return res(null); var i = new Image(); i.crossOrigin = "anonymous"; i.onload = function () { res(i); }; i.onerror = function () { res(null); }; i.src = u; });
  }
  function wrap(c, t, w, max) {
    var out = [], cur = "";
    String(t || "").replace(/\u202f/g, "\u00a0").split(/[ \t\r\n]+/).forEach(function (x) { if (!x) return; var y = cur ? cur + " " + x : x; if (c.measureText(y).width <= w) cur = y; else { out.push(cur); cur = x; } });
    if (cur) out.push(cur);
    if (max && out.length > max) { out = out.slice(0, max); out[max - 1] = out[max - 1].replace(/\s+\S*$/, "") + " …"; }
    return out;
  }
  function light(img) {
    try { var k = document.createElement("canvas"); k.width = k.height = 40; var x = k.getContext("2d"); x.drawImage(img, 0, 0, 40, 40); var d = x.getImageData(0, 0, 40, 40).data, n = 0, t = 0;
      for (var i = 0; i < d.length; i += 4) { if (d[i + 3] < 40) continue; n++; t += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]; }
      return n > 20 && t / n > 190; } catch (e) { return false; }
  }
  function rr(c, x, y, w, h, r) { c.beginPath(); if (c.roundRect) c.roundRect(x, y, w, h, r); else c.rect(x, y, w, h); }
  /* S: {tpl, title, cat, ct, lines:[], points:[], text, img, logo} */
  async function draw(S, withPhoto) {
    var W = 1080, H = 1920, cv = document.createElement("canvas"); cv.width = W; cv.height = H; var c = cv.getContext("2d"); c.imageSmoothingEnabled = true; c.imageSmoothingQuality = "high";
    /* Bild in Zielgroesse mit hoher Qualitaet verkleinern (schrittweise) und optional leicht schaerfen, damit Schrift in Screenshots lesbar bleibt */
    function hq(img, w, h, sharp) {
      var cw = Math.round(w), ch = Math.round(h), cur = img, sw = img.width, sh = img.height;
      while (sw / 2 > cw) { var t = document.createElement("canvas"); sw = Math.round(sw / 2); sh = Math.round(sh / 2); t.width = sw; t.height = sh; var tc = t.getContext("2d"); tc.imageSmoothingQuality = "high"; tc.drawImage(cur, 0, 0, sw, sh); cur = t; }
      var o = document.createElement("canvas"); o.width = cw; o.height = ch; var oc = o.getContext("2d"); oc.imageSmoothingQuality = "high"; oc.drawImage(cur, 0, 0, cw, ch);
      if (sharp) { try { var id = oc.getImageData(0, 0, cw, ch), sd = id.data, cp = new Uint8ClampedArray(sd), k = sharp;
        for (var yy = 1; yy < ch - 1; yy++) for (var xx = 1; xx < cw - 1; xx++) for (var q = 0; q < 3; q++) { var i = (yy * cw + xx) * 4 + q; var v = cp[i] * (1 + 4 * k) - k * (cp[i - 4] + cp[i + 4] + cp[i - cw * 4] + cp[i + cw * 4]); sd[i] = v; }
        oc.putImageData(id, 0, 0); } catch (e) {} }
      return o;
    }
    var tpl = await load(S.tpl), photo = withPhoto ? await load(S.img) : null, logo = await load(S.logo);
    /* Eigene Vorlage (gruene Balken mit Rubrik und Adresse); der Inhalt darin bleibt schlicht: weisser Grund, schwarze Schrift, keine Farbflaechen. */
    if (tpl) c.drawImage(tpl, 0, 0, W, H); else { c.fillStyle = "#fff"; c.fillRect(0, 0, W, H); c.fillStyle = "#99e6b1"; c.fillRect(0, 108, W, 86); c.fillRect(0, 1866, W, 54); }
    var F = 'InterS,Inter,"Segoe UI",Roboto,Helvetica,Arial,sans-serif', LIM = 1835 - ((S.chart && S.portrait) ? 560 : (S.chart ? 600 : (S.portrait ? 470 : 0))), G = "#111", D = "#111";
    c.textBaseline = "top";
    var pts = S.para ? [] : (S.points || []), lns = S.lines || [], ph = photo ? 470 : 0, fs = 30, fit = !!(photo && S.fit === "contain");
    var PW = fit ? 1040 : 960, PX = fit ? 20 : 60;
    if (fit) ph = Math.round(PW * photo.height / photo.width);
    /* Layout messen; passt der Text nicht, erst Foto verkleinern, dann Schrift (min. 26 px). Nie abschneiden. */
    function layout(draw, ph, fs) {
      var y = 232, lh = Math.round(fs * 1.32);
      function drawPhoto() {
        var r = fit ? Math.min(PW / photo.width, ph / photo.height) : Math.max(960 / photo.width, ph / photo.height), w = photo.width * r, h = photo.height * r;
        if (draw) { c.save(); rr(c, PX, y, PW, ph, 28); c.clip(); c.drawImage(fit ? hq(photo, w, h, 0.35) : photo, PX + (PW - w) / 2, y + (ph - h) / 2, w, h); c.restore(); }
        y += ph + (fit ? 52 : 30);
      }
      if (photo && !fit) drawPhoto();
      /* Logo wie auf den Uebersichtsseiten: Plakette oben links im Foto. Rubrik steht schon in der Vorlage. */
      var sz = 132, tag = tpl ? "" : (S.ct || "");
      function plaque(px, py) {
        c.save(); c.shadowColor = "rgba(0,0,0,.28)"; c.shadowBlur = 20; c.shadowOffsetY = 5; c.fillStyle = light(logo) ? "#14202b" : "#fff"; rr(c, px, py, sz, sz, 28); c.fill(); c.restore();
        var q = Math.min((sz - 34) / logo.width, (sz - 34) / logo.height); c.drawImage(logo, px + (sz - logo.width * q) / 2, py + (sz - logo.height * q) / 2, logo.width * q, logo.height * q);
      }
      function pill(px, py) {
        c.font = "700 34px " + F; var w = c.measureText(tag).width + 40; c.fillStyle = "rgba(0,0,0,.72)"; rr(c, px, py, w, 56, 28); c.fill(); c.fillStyle = "#fff"; c.fillText(tag, px + 20, py + 11);
      }
      if ((photo && fit) || S.para) {
        /* Folie/Grafik: Logo und Kennung ueber dem Bild, damit nichts davon verdeckt wird */
        sz = S.para ? 150 : 104;
        if (S.para && logo && !S.logo_bg && logo.width / logo.height < 1.4) sz = 120;
        var lw = sz, hdr = sz;
        if (S.para && logo && S.logo_bg) {
          /* Logo auf farbiger Platte (z. B. weisse Schrift): sichtbaren Bereich ausschneiden und auf die Platte setzen */
          var bb = (function () { try { var k = document.createElement("canvas"); k.width = logo.width; k.height = logo.height; var x = k.getContext("2d"); x.drawImage(logo, 0, 0); var d = x.getImageData(0, 0, k.width, k.height).data, x0 = k.width, y0 = k.height, x1 = 0, y1 = 0;
            for (var yy = 0; yy < k.height; yy++) for (var xx = 0; xx < k.width; xx++) if (d[(yy * k.width + xx) * 4 + 3] > 40) { if (xx < x0) x0 = xx; if (xx > x1) x1 = xx; if (yy < y0) y0 = yy; if (yy > y1) y1 = yy; }
            return x1 > x0 ? { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 } : null; } catch (e) { return null; } })() || { x: 0, y: 0, w: logo.width, h: logo.height };
          var pw = 290, pad = 22, q2 = (pw - 2 * pad) / bb.w, plh = Math.round(bb.h * q2 + 2 * pad);
          lw = pw; hdr = Math.max(sz, plh);
          if (draw) { var py2 = y + (sz - plh) / 2; c.fillStyle = S.logo_bg; rr(c, 60, py2, pw, plh, 18); c.fill(); c.drawImage(logo, bb.x, bb.y, bb.w, bb.h, 60 + pad, py2 + pad, bb.w * q2, bb.h * q2); }
        } else if (S.para && logo && (S.combo || !light(logo))) { lw = Math.min(260, logo.width * sz / logo.height); if (draw) c.drawImage(logo, 60, y, lw, logo.height * lw / logo.width); }
        else if (draw && logo) plaque(60, y);
        if (draw && tag) { c.fillStyle = G; c.font = "700 40px " + F; c.fillText(tag, logo ? 60 + sz + 24 : 60, y + (logo ? sz / 2 - 20 : 0)); }
        /* Kennzahlen (Umsatz, Gewinn) rechts neben dem Logo */
        var hl = (S.lines || []).slice(0, 2).map(function (t) { return t.replace(/\s*\((?:\u2014|\u2013|-)\)\s*$/, ""); });
        if (draw && hl.length) {
          var hx = logo ? 60 + lw + 32 : 60, hf = S.para ? 50 : 38, hh = Math.round(hf * 1.3), hy = y + (sz - hl.length * hh) / 2 + 2;
          /* Schrift verkleinern, bis die laengste Zeile neben das Logo passt */
          hl.forEach(function (t) { var i = t.indexOf(":"), k = i > 0 ? t.slice(0, i + 1) : ""; while (hf > 26) { c.font = "700 " + hf + "px " + F; var kw0 = k ? c.measureText(k + " ").width : 0; c.font = (S.para ? "700 " : "400 ") + hf + "px " + F; if (hx + kw0 + c.measureText(i > 0 ? t.slice(i + 1).trim() : t).width <= 1020) break; hf -= 1; } });
          /* Passt eine Zeile auch in kleinster Schrift nicht neben das Logo, wird sie weggelassen (nie ins Logo laufen lassen) */
          hl = hl.filter(function (t) { c.font = "700 " + hf + "px " + F; return (logo ? 60 + lw + 32 : 60) + c.measureText(t).width <= 1020; });
          hh = Math.round(hf * 1.3); hy = y + (sz - hl.length * hh) / 2 + 2;
          hl.forEach(function (t, n) {
            var i = t.indexOf(":"), k = i > 0 ? t.slice(0, i + 1) : "", v = i > 0 ? t.slice(i + 1).trim() : t;
            if (S.para) { c.font = "700 " + hf + "px " + F; c.fillStyle = D; c.textAlign = "right"; c.fillText(t, 1020, hy + n * hh); c.textAlign = "left"; return; }
            c.font = "700 " + hf + "px " + F; c.fillStyle = D; c.fillText(k, hx, hy + n * hh);
            var kw = k ? c.measureText(k + " ").width : 0; c.font = (S.para ? "700 " : "400 ") + hf + "px " + F; c.fillStyle = S.para ? D : "#262626"; c.fillText(v, hx + kw, hy + n * hh);
          });
        }
        if (logo || tag || hl.length) y += ((logo || hl.length) ? hdr : 44) + 38;
        drawTitle();
        if (photo) drawPhoto();
      } else if (photo) {
        if (draw && logo) plaque(60 + 24, 232 + 24);
        if (draw && tag) pill(60 + 24, 232 + ph - 80);
      } else if (logo || tag) {
        if (draw && logo) plaque(60, y);
        if (draw && tag) { c.fillStyle = G; c.font = "700 40px " + F; c.fillText(tag, logo ? 60 + sz + 28 : 60, y + (logo ? sz / 2 - 20 : 0)); }
        y += (logo ? sz : 44) + 26;
      }
      function drawTitle() { if (S.title) { c.font = "700 " + (fs + 16) + "px " + F; c.fillStyle = D; wrap(c, S.title, 960, 5).forEach(function (l) { if (draw) c.fillText(l, 60, y); y += Math.round((fs + 16) * 1.2); }); y += (photo && fit) ? 34 : 16; } }
      if (!(photo && fit)) drawTitle();
      if (lns.length || pts.length) {
        /* Kasten "Kurz gesagt" wie im Artikel: heller Untergrund, Kennzahlen mit fettem Stichwort, nummerierte Punkte */
        var bx = 60, bw = 960, ix = 100, iw = 892, by0 = y, tc = "#262626", bare = !!((photo && fit) || S.para); if (bare) { ix = 60; iw = 960; lns = []; }
        function kv(t, x, w, fsz, num, doDraw, yy) {
          var i = t.indexOf(":"), k = (i > 0 && i < 30) ? t.slice(0, i + 1) : "", v = k ? t.slice(i + 1).trim() : t;
          c.font = "700 " + fsz + "px " + F; var kw = k ? c.measureText(k + " ").width : 0;
          c.font = "400 " + fsz + "px " + F;
          var ls = [], cur = "", lim = w - kw;
          v.replace(/\u202f/g, "\u00a0").split(/[ \t\r\n]+/).forEach(function (wd) {
            if (!wd) return; var t2 = cur ? cur + " " + wd : wd;
            if (c.measureText(t2).width <= lim || !cur) cur = t2; else { ls.push(cur); cur = wd; lim = w; }
          });
          if (cur) ls.push(cur);
          var lhh = Math.round(fsz * 1.34);
          if (doDraw) {
            if (num) { c.fillStyle = G; c.font = "700 " + fsz + "px " + F; c.fillText(num, ix, yy); }
            if (k) { c.fillStyle = D; c.font = "700 " + fsz + "px " + F; c.fillText(k, x, yy); }
            c.fillStyle = tc; c.font = "400 " + fsz + "px " + F;
            ls.forEach(function (l, n) { c.fillText(l, n === 0 ? x + kw : x, yy + n * lhh); });
          }
          return ls.length * lhh;
        }
        if (draw && layout.bh && !bare) {
          c.save(); rr(c, bx, by0, bw, layout.bh, 24); c.fillStyle = "#fafafa"; c.fill(); c.lineWidth = 2; c.strokeStyle = "#dbdbdb"; c.stroke(); c.restore();
        }
        y += bare ? 0 : 28;
        if (S.box && !bare) { if (draw) { c.fillStyle = G; c.font = "700 " + (fs - 8) + "px " + F; c.fillText(S.box.toUpperCase(), ix, y); } y += Math.round((fs - 8) * 1.6) + 6; }
        lns.forEach(function (l) { y += kv(l, ix, iw, fs, "", draw, y) + 12; });
        pts.forEach(function (t, n) { y += kv(t, ix + 48, iw - 48, fs, String(n + 1) + ".", draw, y) + 12; });
        y += bare ? 0 : 16; layout.bh = y - by0; y += bare ? 0 : 24;
      }
      if (S.text) { c.font = (S.para ? "700 " + (fs + 6) : "400 " + fs) + "px " + F; if (S.para) c.letterSpacing = "-0.6px"; String(S.text).split(/\n+/).forEach(function (p) { wrap(c, p, 960, 0).forEach(function () { y += Math.round((fs + (S.para ? 6 : 0)) * (S.para ? 1.5 : 1.35)); }); y += (S.para ? 22 : 14); }); c.letterSpacing = "0px"; }
      return y;
    }
    while (photo && ph > (fit ? 400 : 300) && layout(false, ph, fs) > LIM) ph -= 30;
    while (fs > 22 && layout(false, ph, fs) > LIM) fs -= 1;
    while (photo && ph > 200 && layout(false, ph, fs) > LIM) ph -= 20;
    while (photo && !fit && ph < 620 && layout(false, ph + 20, fs) <= LIM - 20) ph += 20;
    /* Ohne Foto (Kurzmeldungen) die Schrift vergroessern, damit die Story die Flaeche fuellt. */
    while (!photo && fs < 38 && layout(false, ph, fs + 1) <= LIM - 140) fs += 1;
    layout(false, ph, fs);
    var yy = layout(true, ph, fs);
    if (S.text) {
      var lh2 = Math.round((fs + (S.para ? 6 : 0)) * (S.para ? 1.5 : 1.35)), pg = S.para ? 22 : 14; c.fillStyle = S.para ? D : "#262626"; c.font = (S.para ? "700 " + (fs + 6) : "400 " + fs) + "px " + F; if (S.para) c.letterSpacing = "-0.6px";
      yy -= String(S.text).split(/\n+/).reduce(function (a, p) { return a + wrap(c, p, 960, 0).length * lh2 + pg; }, 0);
      String(S.text).split(/\n+/).forEach(function (p) { wrap(c, p, 960, 0).forEach(function (l) { c.fillText(l, 60, yy); yy += lh2; }); yy += pg; });
      c.letterSpacing = "0px";
    }
    /* Platzierung des Freistellers (Archiv: seite/schnitt): steht auf der Seite, zu der die Person gehoert; seitlich abgeschnitten = buendig am Bildrand */
    var pSide = S.portrait_side === "links" ? "links" : (S.portrait_side === "rechts" ? "rechts" : ""), pCut = S.portrait_cut || "";
    if (pCut === "links") pSide = "links"; else if (pCut === "rechts") pSide = "rechts";
    if (S.chart && S.portrait) {
      /* Kursbild und Portrait sitzen beide unten auf dem gruenen Balken; der Name steht klein neben der Person */
      var kc = await load(S.chart), kp = await load(S.portrait), bar = 1866, onLeft = pSide === "links";
      var kph = kp ? Math.min(520, Math.round(540 * kp.height / kp.width)) : 520, kpw = kp ? Math.round(kph * kp.width / kp.height) : 0;
      var kpx = onLeft ? (pCut === "links" ? 0 : 24) : (pCut === "rechts" ? 1080 : 1056) - kpw;
      /* Kursbild komplett zeigen (mit Preisachse rechts): Breite so, dass es neben dem Portrait endet */
      var kpx0 = kp ? (onLeft ? 1056 - (kpx + kpw) : kpx) : 1056, kcx = onLeft ? kpx + kpw - 30 : 24;
      if (kc) { var kw2 = onLeft ? Math.min(880, 1056 - kcx) : (S.para ? Math.min(880, kpx0 - 24 + (kc.height / kc.width > 0.95 ? 190 : 130)) : Math.min(880, kpx0 - 24 + 50)), kh2 = Math.round(kw2 * kc.height / kc.width); c.drawImage(hq(kc, kw2, kh2, 0.45), kcx, bar - kh2, kw2, kh2); }
      if (kp) {
        c.drawImage(kp, kpx, bar - kph, kpw, kph);
        if (S.quote_by && !S.para) {
          var nm = S.quote_by.split("|"); c.textAlign = onLeft ? "left" : "right"; c.textBaseline = "alphabetic"; c.fillStyle = "#111"; var nx = onLeft ? kpx + kpw + 14 : kpx - 14;
          c.font = "700 30px " + F; c.fillText(nm[0].trim(), nx, bar - 380);
          if (nm[1]) { c.font = "400 25px " + F; c.fillStyle = "#262626"; c.fillText(nm[1].trim(), nx, bar - 342); }
          c.textAlign = "left"; c.textBaseline = "top";
        }
      }
    } else if (S.portrait) {
      /* Freigestelltes Portrait unten links (steht auf dem unteren Balken), daneben das Zitat */
      var pt = await load(S.portrait);
      if (pt) {
        var phh = S.para ? 520 : 450, pww = Math.round(phh * pt.width / pt.height), pyy = 1866 - phh;
        var ptx = (S.quote && !S.para) ? 60 : pSide === "links" ? (pCut === "links" ? 0 : 60) : (pSide === "rechts" ? (pCut === "rechts" ? 1080 : 1056) - pww : (S.para ? 1056 - pww : 60)); c.drawImage(pt, ptx, pyy, pww, phh);
        if (S.quote) {
          var qx = 60 + pww + 36, qw = 1020 - qx, qf = 33;
          c.fillStyle = "#111"; c.font = "400 " + qf + "px " + F; c.textBaseline = "top";
          var ql = wrap(c, "\u201e" + S.quote + "\u201c", qw, 8), qh = ql.length * Math.round(qf * 1.35), by = S.quote_by ? 70 : 0;
          var qy = Math.max(yy + 30, pyy + (phh - qh - by) / 2 - 30);
          ql.forEach(function (l, n) { c.fillText(l, qx, qy + n * Math.round(qf * 1.35)); });
          if (S.quote_by) { c.font = "700 28px " + F; wrap(c, S.quote_by, qw, 2).forEach(function (l, n) { c.fillText(l, qx, qy + qh + 22 + n * 36); }); }
        }
      }
    }
    if (S.kz && S.kz.rows && S.kz.rows.length) {
      /* Kennzahlen-Block: schlichte Tabelle, nur vorhandene Werte */
      var ky = yy + 40; c.textBaseline = "top"; c.textAlign = "left";
      S.kz.rows.forEach(function (r) {
        c.strokeStyle = "#111"; c.lineWidth = 2; c.beginPath(); c.moveTo(60, ky); c.lineTo(1020, ky); c.stroke();
        c.fillStyle = "#262626"; c.font = "400 38px " + F; c.fillText(r[0], 60, ky + 18);
        c.fillStyle = "#111"; c.font = "700 48px " + F; c.textAlign = "right"; c.fillText(r[1], 1020, ky + 10); c.textAlign = "left"; ky += 78;
      });
      c.strokeStyle = "#111"; c.lineWidth = 2; c.beginPath(); c.moveTo(60, ky); c.lineTo(1020, ky); c.stroke();
      c.fillStyle = "#666"; c.font = "400 24px " + F; c.fillText(S.kz.stand || "", 60, ky + 12); yy = ky + 40;
    }
    if (S.chart && !S.portrait) {
      var ch = await load(S.chart);
      if (ch) { var top = yy + 30, bot = 1835, r2 = Math.min(960 / ch.width, (bot - top) / ch.height), cw = ch.width * r2, chh = ch.height * r2; c.drawImage(ch, 60 + (960 - cw) / 2, top, cw, chh); }
    }
    return new Promise(function (res) { cv.toBlob(res, "image/png"); });
  }
  /* Quartals-Story (S.quartal): oben links Logo, rechts daneben Gewinn und darunter Umsatz mit Veraenderung in Klammern,
     darunter Bild oder Kennzahlen-Tabelle, optional Chart, unten rechts der CEO. Platz links unten fuer eigenen Text (Zwischenablage). */
  async function drawQuartal(S) {
    var W = 1080, H = 1920, cv = document.createElement("canvas"); cv.width = W; cv.height = H; var c = cv.getContext("2d");
    c.imageSmoothingEnabled = true; c.imageSmoothingQuality = "high"; c.textBaseline = "top";
    var F = 'InterS,Inter,"Segoe UI",Roboto,Helvetica,Arial,sans-serif', D = "#111", GRUEN = "#1a7f3c", ROT = "#c62828";
    var tpl = await load(S.tpl), logo = await load(S.logo), q = S.quartal || {};
    if (tpl) c.drawImage(tpl, 0, 0, W, H); else { c.fillStyle = "#fff"; c.fillRect(0, 0, W, H); c.fillStyle = "#99e6b1"; c.fillRect(0, 108, W, 86); c.fillRect(0, 1866, W, 54); }
    /* Oben links: Logo auf weisser Karte mit feinem Rand (ohne schwarzen Rahmen) */
    var sz = 200, lx = 60, ly = 230;
    if (logo) {
      c.fillStyle = "#fff"; c.strokeStyle = "#dfe5ec"; c.lineWidth = 2; rr(c, lx, ly, sz, sz, 24); c.fill(); c.stroke();
      var lq = Math.min((sz - 36) / logo.width, (sz - 36) / logo.height);
      c.drawImage(logo, lx + (sz - logo.width * lq) / 2, ly + (sz - logo.height * lq) / 2, logo.width * lq, logo.height * lq);
    }
    /* Rechts daneben: Gewinn, darunter Umsatz, eng untereinander und in einer gemeinsamen Schriftgroesse;
       Veraenderung in Klammern, gruen bei Plus, rot bei Minus. Schrift wie in Instagram-Stories: schlichte Grotesk, Wert fett */
    var tx = 300, rows = [["Gewinn", q.gewinn], ["Umsatz", q.umsatz], ["Kurs", q.kurs]].filter(function (r) { return r[1]; });
    var fs = 52;
    rows.forEach(function (r) {
      var t = (r[1].label || r[0]) + ": " + String(r[1].wert || "") + (r[1].pct ? " (" + String(r[1].pct) + ")" : "");
      c.font = "700 52px " + F; var w = c.measureText(t).width; if (w > 740) fs = Math.min(fs, Math.max(30, Math.floor(52 * 740 / w)));
    });
    var gap = Math.round(fs * 1.3), y0 = ly + (sz - (fs + gap * (rows.length - 1))) / 2;
    rows.forEach(function (r, i) {
      var y = y0 + i * gap, lab = (r[1].label || r[0]) + ": ", wert = String(r[1].wert || ""), pct = String(r[1].pct || "");
      c.font = "400 " + fs + "px " + F; c.fillStyle = D; c.fillText(lab, tx, y); var w1 = c.measureText(lab).width;
      var farbe = /^\s*[-−–]/.test(pct || wert) ? ROT : GRUEN;
      c.font = "700 " + fs + "px " + F; c.fillStyle = pct ? D : farbe; c.fillText(wert, tx + w1, y); var w2 = c.measureText(wert + " ").width;
      if (pct) { c.fillStyle = farbe; c.fillText("(" + pct + ")", tx + w1 + w2, y); }
    });
    /* Die Mitte bleibt frei: dort setzt Divi den Text in Instagram selbst ein.
       Unten: Kursbild (oder, wenn keins da ist, die Folie) auf dem gruenen Balken, auf der einen Seite;
       der CEO auf der anderen Seite, etwas hoeher und leicht ueber dem Bild, damit er davor sitzt. */
    var BAR = 1866;
    var grafik = S.chart ? await load(S.chart) : (S.img ? await load(S.img) : null);
    var pt = S.portrait ? await load(S.portrait) : null;
    var links = String(S.portrait_side || "rechts") !== "links"; /* CEO rechts, Grafik links (Standard) */
    /* sichtbarer Bereich des Freistellers (ohne durchsichtigen Rand) */
    function sichtbar(img) {
      try {
        var k = Math.min(1, 300 / Math.max(img.width, img.height)), w = Math.max(1, Math.round(img.width * k)), h = Math.max(1, Math.round(img.height * k));
        var t = document.createElement("canvas"); t.width = w; t.height = h; var g = t.getContext("2d"); g.drawImage(img, 0, 0, w, h);
        var d = g.getImageData(0, 0, w, h).data, x0 = w, x1 = -1;
        for (var yy = 0; yy < h; yy++) for (var xx = 0; xx < w; xx++) if (d[(yy * w + xx) * 4 + 3] > 40) { if (xx < x0) x0 = xx; if (xx > x1) x1 = xx; }
        if (x1 < 0) return [0, img.width];
        return [x0 / k, (x1 + 1) / k];
      } catch (e) { return [0, img.width]; }
    }
    var ceo = null;
    if (pt) {
      var ph = grafik ? 600 : 640, s = ph / pt.height, vb = sichtbar(pt), vis = (vb[1] - vb[0]) * s;
      /* Person zum Rand hin, bei einer Grafik daneben darf die aeussere Schulter bis zu einem Fuenftel angeschnitten sein */
      var cut = grafik ? Math.round(vis * 0.2) : 30, vx = links ? 1080 - vis + cut : -cut, px = vx - vb[0] * s;
      ceo = { img: pt, x: px, y: BAR - ph, w: pt.width * s, h: ph, vl: vx, vr: vx + vis };
    }
    if (grafik) {
      /* Grafik so gross wie moeglich, aber hoechstens 60 px vom CEO verdeckt (beim Kursbild nur die Achsenbeschriftung) */
      var maxW = ceo ? (links ? ceo.vl + 60 - 40 : 1040 - (ceo.vr - 60)) : 1000, maxH = ceo ? 520 : 640;
      var r2 = Math.min(maxW / grafik.width, maxH / grafik.height), gw = grafik.width * r2, gh = grafik.height * r2;
      var gx = ceo ? (links ? 40 : 1040 - gw) : (1080 - gw) / 2, gy = BAR - gh;
      c.fillStyle = "#fff"; c.fillRect(gx, gy, gw, gh); c.drawImage(grafik, gx, gy, gw, gh);
      if (ceo) ceo.nameY = gy - 52;
    } else if (!ceo && q.tabelle && q.tabelle.length) {
      q.tabelle.forEach(function (row, n) {
        var y = 1200 + n * 128;
        c.fillStyle = "#f3f6f8"; rr(c, 60, y, 960, 110, 16); c.fill();
        c.fillStyle = D; c.font = "400 36px " + F; c.fillText(row[0], 92, y + 36);
        c.font = "700 42px " + F; c.textAlign = "right"; c.fillText(row[1], 988, y + 34); c.textAlign = "left";
      });
    }
    if (ceo) {
      c.drawImage(ceo.img, ceo.x, ceo.y, ceo.w, ceo.h);
      /* Name klein neben der Person, ueber der Grafik */
      if (S.quote_by) {
        var nm = String(S.quote_by).split("|")[0].trim(); c.font = "700 30px " + F; c.fillStyle = D;
        var ny = ceo.nameY || (BAR - 70);
        if (links) { c.textAlign = "right"; c.fillText(nm, ceo.vl - 12, ny); } else { c.textAlign = "left"; c.fillText(nm, ceo.vr + 12, ny); }
        c.textAlign = "left";
      }
    }
    return new Promise(function (res) { cv.toBlob(res, "image/png"); });
  }
  window.StoryRender = async function (S) {
    if (S && S.quartal) { await fonts(); try { return await drawQuartal(S); } catch (e) { return null; } }
    await fonts(); var bl = null;
    try { bl = await draw(S, true); } catch (e) { bl = null; }
    if (!bl) { try { bl = await draw(S, false); } catch (e) {} }
    return bl;
  };
  /* Teilen: Android/iOS oeffnen das Teilen-Menue (Instagram, Story) nur direkt nach dem Antippen.
     Darum wird das Bild vorab im Hintergrund gebaut (StoryPrepare) und beim Tippen sofort geteilt. */
  var CACHE = {};
  function prep(S) {
    var txt = "";
    if (S && S.para && S.text) { txt = String(S.text).split(/\n+/).join("\n\n"); S = Object.assign({}, S, { text: "" }); }
    var key = JSON.stringify(S || {});
    return { S: S, txt: txt, key: key };
  }
  function bauen(P) {
    if (!CACHE[P.key]) {
      var e = CACHE[P.key] = { file: null };
      e.p = window.StoryRender(P.S).then(function (bl) { if (bl) e.file = new File([bl], "story.png", { type: "image/png" }); return e.file; }).catch(function () { return null; });
    }
    return CACHE[P.key];
  }
  window.StoryPrepare = function (S) { try { bauen(prep(S)); } catch (e) {} };
  function kopieren(txt) {
    if (!txt) return Promise.resolve(false);
    try {
      return navigator.clipboard.writeText(txt).then(function () { return true; }, function () { return alt(); });
    } catch (e) { return Promise.resolve(alt()); }
    function alt() {
      try { var ta = document.createElement("textarea"); ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta); ta.select(); var ok = document.execCommand("copy"); ta.remove(); return ok; } catch (e2) { return false; }
    }
  }
  function kannTeilen(f) { try { return !!(navigator.canShare && navigator.canShare({ files: [f] })); } catch (e) { return false; } }
  function speichern(f, m, note) {
    var a = document.createElement("a"); a.href = URL.createObjectURL(f); a.download = "story.png"; document.body.appendChild(a); a.click(); a.remove();
    if (m) m.textContent = "Bild gespeichert. In Instagram: Story → Bild aus der Galerie wählen. " + note;
  }
  window.StoryShare = function (S, msgEl) {
    var m = msgEl, P = prep(S), e = bauen(P);
    var kopiert = kopieren(P.txt);   /* sofort starten, nicht abwarten: das Antippen bleibt fuer das Teilen gueltig */
    var note = P.txt ? "Text ist in der Zwischenablage – in Instagram einfach einfügen." : "";
    function teilen(f) {
      return navigator.share({ files: [f] }).then(function () { if (m) m.textContent = note; }, function (err) {
        if (err && err.name === "AbortError") { if (m) m.textContent = note; return; }
        if (err && err.name === "NotAllowedError") return knopf(f);
        speichern(f, m, note);
      });
    }
    function knopf(f) {      /* Bild war noch nicht fertig: ein zweites Antippen oeffnet das Teilen-Menue */
      if (!m) return speichern(f, m, note);
      m.textContent = "";
      var b = document.createElement("button"); b.type = "button"; b.className = "sharebtn"; b.style.width = "auto"; b.style.padding = "0 12px";
      b.textContent = "Jetzt in Instagram teilen"; b.onclick = function () { b.remove(); teilen(f); };
      m.appendChild(b); if (note) m.appendChild(document.createTextNode(" " + note));
    }
    if (e.file) {           /* vorbereitet: sofort teilen */
      if (kannTeilen(e.file)) return teilen(e.file);
      return speichern(e.file, m, note);
    }
    if (m) m.textContent = "Story-Bild wird erstellt …";
    return e.p.then(function (f) {
      if (!f) { if (m) m.textContent = "Das Story-Bild konnte nicht erstellt werden."; return; }
      if (!kannTeilen(f)) return speichern(f, m, note);
      return teilen(f);
    });
  };
})();
