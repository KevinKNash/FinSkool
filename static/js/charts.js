(function (window) {
  function mul(a) {
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function renderChartSvg(seed, kind, fg, bg, W, H, accent) {
    var R = mul(Number(seed) * 7919 + 13);
    var px = W * 0.06;
    var lime = accent || '#B4F03D';
    var o =
      '<svg viewBox="0 0 ' +
      W +
      ' ' +
      H +
      '" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid slice" aria-hidden="true">';

    function X(i, n) {
      return px + ((W - 2 * px) * i) / Math.max(1, n - 1);
    }
    function walk(n, tr, vol) {
      var y = 50;
      var a = [];
      for (var i = 0; i < n; i++) {
        y += (R() - 0.5) * vol + tr;
        a.push(y);
      }
      return a;
    }
    function sc(a, y0, y1, lo, hi) {
      lo = lo === undefined ? Math.min.apply(null, a) : lo;
      hi = hi === undefined ? Math.max.apply(null, a) : hi;
      var d = hi - lo || 1;
      return a.map(function (v) {
        return y1 - ((v - lo) / d) * (y1 - y0);
      });
    }
    function pl(ys) {
      return ys
        .map(function (y, i) {
          return X(i, ys.length).toFixed(1) + ',' + y.toFixed(1);
        })
        .join(' ');
    }
    function line(ys, w, op, dash, strokeColor) {
      return (
        '<polyline points="' +
        pl(ys) +
        '" fill="none" stroke="' +
        (strokeColor || fg) +
        '" stroke-width="' +
        w +
        '" stroke-opacity="' +
        op +
        '" stroke-linejoin="round" stroke-linecap="round"' +
        (dash ? ' stroke-dasharray="' + dash + '"' : '') +
        '/>'
      );
    }
    function area(ys, base, op) {
      return (
        '<polygon points="' +
        X(0, ys.length) +
        ',' +
        base +
        ' ' +
        pl(ys) +
        ' ' +
        X(ys.length - 1, ys.length) +
        ',' +
        base +
        '" fill="' +
        fg +
        '" fill-opacity="' +
        op +
        '"/>'
      );
    }
    function hl(y, op, dash) {
      return (
        '<line x1="' +
        px +
        '" x2="' +
        (W - px) +
        '" y1="' +
        y +
        '" y2="' +
        y +
        '" stroke="' +
        fg +
        '" stroke-opacity="' +
        op +
        '" stroke-width="1" stroke-dasharray="' +
        (dash || '3 3') +
        '"/>'
      );
    }

    for (var k = 1; k < 4; k++) {
      o += hl(((H * k) / 4).toFixed(1), 0.16, '');
    }

    var top = H * 0.14;
    var bot = H * 0.86;
    var sw = Math.max(1.2, W / 110);
    kind = Number(kind) % 9;

    if (kind === 0 || kind === 8) {
      var n = Math.round(W / 10.5);
      var c = walk(n + 1, kind === 8 ? 1.2 : -0.2, 16);
      var cd = [];
      var lo = 1e9;
      var hi = -1e9;
      for (var i = 0; i < n; i++) {
        var op = c[i];
        var cl = c[i + 1];
        var h = Math.max(op, cl) + R() * 6;
        var l = Math.min(op, cl) - R() * 6;
        cd.push([op, cl, h, l]);
        lo = Math.min(lo, l);
        hi = Math.max(hi, h);
      }
      function Y(v) {
        return bot - ((v - lo) / (hi - lo || 1)) * (bot - top);
      }
      var bw = ((W - 2 * px) / n) * 0.58;
      cd.forEach(function (q, idx) {
        var x = X(idx, n);
        var up = q[1] >= q[0];
        var y1 = Y(Math.max(q[0], q[1]));
        var y2 = Y(Math.min(q[0], q[1]));
        o +=
          '<line x1="' +
          x +
          '" x2="' +
          x +
          '" y1="' +
          Y(q[2]) +
          '" y2="' +
          Y(q[3]) +
          '" stroke="' +
          (up ? lime : fg) +
          '" stroke-width="' +
          sw * 0.7 +
          '"/>';
        o +=
          '<rect x="' +
          (x - bw / 2) +
          '" y="' +
          y1 +
          '" width="' +
          bw +
          '" height="' +
          Math.max(2, y2 - y1) +
          '" fill="' +
          (up ? lime : bg) +
          '" stroke="' +
          (up ? lime : fg) +
          '" stroke-width="' +
          sw * 0.7 +
          '"/>';
      });
      if (kind === 8 || W > 200) {
        var cls = cd.map(function (q) {
          return Y(q[1]);
        });
        var ma = cls.map(function (_, idx2) {
          var a = 0;
          var m = 0;
          for (var j = Math.max(0, idx2 - 4); j <= idx2; j++) {
            a += cls[j];
            m++;
          }
          return a / m;
        });
        o += line(ma, sw * 1.2, 0.9, '5 3', fg);
      }
    } else if (kind === 1) {
      var ys = sc(walk(30, 0.9, 12), top, bot);
      o +=
        area(ys, H * 0.9, 0.22) +
        line(ys, sw * 1.4, 1, null, fg) +
        '<circle cx="' +
        X(29, 30) +
        '" cy="' +
        ys[29] +
        '" r="' +
        sw * 1.8 +
        '" fill="' +
        lime +
        '"/>';
    } else if (kind === 2) {
      var n2 = 13;
      var b = sc(walk(n2, 0.4, 18), H * 0.3, H * 0.88, 0);
      var bw2 = ((W - 2 * px) / n2) * 0.62;
      b.forEach(function (y, idx) {
        o +=
          '<rect x="' +
          (X(idx, n2) - bw2 / 2) +
          '" y="' +
          y +
          '" width="' +
          bw2 +
          '" height="' +
          (H * 0.9 - y) +
          '" fill="' +
          (idx % 3 === 0 ? lime : fg) +
          '" fill-opacity="' +
          (idx % 3 === 0 ? 0.95 : 0.55) +
          '"/>';
      });
      o += line(sc(walk(n2, 0.5, 10), top, H * 0.5), sw * 1.2, 1, null, fg);
    } else if (kind === 3) {
      var p = walk(34, 0.5, 14);
      var ys3 = sc(p, top, bot);
      var m3 = p.map(function (_, idx) {
        var a = 0;
        var c2 = 0;
        for (var j = Math.max(0, idx - 6); j <= idx; j++) {
          a += p[j];
          c2++;
        }
        return a / c2;
      });
      var ms = sc(m3, top, bot, Math.min.apply(null, p), Math.max.apply(null, p));
      o += line(ys3, sw * 1.1, 0.85, null, fg) + line(ms, sw * 1.8, 1, '6 3', lime);
    } else if (kind === 4) {
      var pp = walk(32, 0.4, 14);
      var ya = sc(pp, H * 0.1, H * 0.5);
      var rs = sc(walk(32, 0, 26), H * 0.62, H * 0.9, 0, 100);
      o +=
        line(ya, sw * 1.4, 1, null, fg) +
        hl(H * 0.67, 0.5) +
        hl(H * 0.85, 0.5) +
        line(rs, sw * 1.2, 1, null, lime) +
        '<line x1="' +
        px +
        '" x2="' +
        (W - px) +
        '" y1="' +
        H * 0.55 +
        '" y2="' +
        H * 0.55 +
        '" stroke="' +
        fg +
        '" stroke-opacity=".4"/>';
    } else if (kind === 5) {
      var pm = sc(walk(32, 0.5, 14), H * 0.1, H * 0.5);
      var hs = walk(32, 0, 22).map(function (v) {
        return v - 50;
      });
      var bw5 = ((W - 2 * px) / 32) * 0.6;
      var mid = H * 0.76;
      hs.forEach(function (v, idx) {
        var h5 = Math.max(-1, Math.min(1, v / 30)) * H * 0.15;
        o +=
          '<rect x="' +
          (X(idx, 32) - bw5 / 2) +
          '" y="' +
          (h5 >= 0 ? mid - h5 : mid) +
          '" width="' +
          bw5 +
          '" height="' +
          Math.max(1.5, Math.abs(h5)) +
          '" fill="' +
          (h5 >= 0 ? lime : fg) +
          '" fill-opacity="' +
          (h5 >= 0 ? 0.95 : 0.45) +
          '"/>';
      });
      o += line(pm, sw * 1.4, 1, null, fg) + hl(mid, 0.45, '');
    } else if (kind === 6) {
      var p6 = walk(30, 0, 13);
      var y6 = sc(p6, H * 0.28, H * 0.72, Math.min.apply(null, p6) - 6, Math.max.apply(null, p6) + 6);
      o +=
        hl(H * 0.22, 0.9, '6 4') +
        hl(H * 0.78, 0.9, '6 4') +
        line(y6, sw * 1.4, 1, null, fg) +
        '<circle cx="' +
        X(12, 30) +
        '" cy="' +
        H * 0.22 +
        '" r="' +
        sw * 1.8 +
        '" fill="' +
        lime +
        '" stroke="' +
        fg +
        '" stroke-width="' +
        sw * 0.7 +
        '"/>';
    } else {
      var d = [];
      var v = 0;
      var pk = 0;
      for (var i7 = 0; i7 < 34; i7++) {
        v += (R() - 0.42) * 9;
        pk = Math.max(pk, v);
        d.push(v - pk);
      }
      var y7 = sc(d, H * 0.2, H * 0.9, Math.min.apply(null, d), 0);
      o += hl(H * 0.2, 0.5, '') + area(y7, H * 0.2, 0.28) + line(y7, sw * 1.4, 1, null, lime);
    }

    return o + '</svg>';
  }

  function hydrate(root) {
    var scope = root || document;
    var nodes = scope.querySelectorAll('[data-chart-seed]');
    nodes.forEach(function (el) {
      if (el.dataset.chartRendered === '1') return;
      var seed = el.dataset.chartSeed || '1';
      var kind = el.dataset.chartKind || '0';
      var w = Number(el.dataset.chartW || 160);
      var h = Number(el.dataset.chartH || 90);
      el.innerHTML = renderChartSvg(seed, kind, '#FFFFFF', '#0E7770', w, h, '#B4F03D');
      el.dataset.chartRendered = '1';
    });
  }

  window.FinSkoolCharts = {
    render: renderChartSvg,
    hydrate: hydrate,
  };

  document.addEventListener('DOMContentLoaded', function () {
    hydrate(document);
  });
})(window);
