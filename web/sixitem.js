// SPDX-License-Identifier: MIT
// sixitem.js: browser port of the sixitem Python core (exact McNemar bounds from marginals).
// Mirrors python/src/sixitem/{_special,core,rounding,avgr,report}.py; parity is tested by
// web/tests/parity.test.mjs against fixtures generated from the Python package.
(function (root) {
  'use strict';

  var EXACT_D_MAX = 5000;
  var LN2 = Math.log(2);
  var LN_SQRT_2PI = 0.5 * Math.log(2 * Math.PI);

  // ---------------------------------------------------------------- special functions
  function bigToRatio(num, d) {
    // num / 2^d as a double, for BigInt num >= 0
    if (num === 0n) return 0;
    var bits = num.toString(2).length;
    var s = Math.max(0, bits - 62);
    var x = Number(num >> BigInt(s)), e = s - d;
    while (e < -1000) { x *= Math.pow(2, -1000); e += 1000; } // stay normal until the last step
    return x * Math.pow(2, e);
  }

  function cumsumBig(d, m) {
    // [sum_{j<=m} C(d,j), C(d,m)] as BigInt, 0 <= m < d
    var D = BigInt(d), c = 1n, total = 1n;
    for (var j = 1n; j <= BigInt(m); j++) {
      c = (c * (D - j + 1n)) / j;
      total += c;
    }
    return [total, c];
  }

  function lgamma(x) {
    // Lanczos approximation (g = 7, n = 9); relative error ~1e-15 for x > 0
    var g = 7;
    var c = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
      -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6,
      1.5056327351493116e-7];
    if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x);
    x -= 1;
    var a = c[0];
    var t = x + g + 0.5;
    for (var i = 1; i < g + 2; i++) a += c[i] / (x + i);
    return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a);
  }

  function stirlerr(n) {
    if (n <= 15) return lgamma(n + 1) - (n + 0.5) * Math.log(n) + n - LN_SQRT_2PI;
    var nn = n * n, s0 = 1 / 12, s1 = 1 / 360, s2 = 1 / 1260, s3 = 1 / 1680, s4 = 1 / 1188;
    if (n > 500) return (s0 - s1 / nn) / n;
    if (n > 80) return (s0 - (s1 - s2 / nn) / nn) / n;
    if (n > 35) return (s0 - (s1 - (s2 - s3 / nn) / nn) / nn) / n;
    return (s0 - (s1 - (s2 - (s3 - s4 / nn) / nn) / nn) / nn) / n;
  }

  function bd0(x, mu) {
    if (Math.abs(x - mu) < 0.1 * (x + mu)) {
      var v = (x - mu) / (x + mu), s = (x - mu) * v, ej = 2 * x * v, v2 = v * v;
      for (var j = 1; j < 1000; j++) {
        ej *= v2;
        var s1 = s + ej / (2 * j + 1);
        if (s1 === s) return s1;
        s = s1;
      }
      return s;
    }
    return x * Math.log(x / mu) + mu - x;
  }

  function logPmfHalf(d, j) {
    if (j < 0 || j > d) return -Infinity;
    if (j === 0 || j === d) return -d * LN2;
    var h = d / 2;
    return stirlerr(d) - stirlerr(j) - stirlerr(d - j) - bd0(j, h) - bd0(d - j, h) +
      0.5 * Math.log(d / (2 * Math.PI * j * (d - j)));
  }

  function logCdfHalf(d, m) {
    if (m < 0) return -Infinity;
    if (m >= d) return 0;
    if (2 * m >= d) return Math.log1p(-Math.exp(logCdfHalf(d, d - m - 1)));
    var top = logPmfHalf(d, m), total = 1, ratio = 1;
    for (var j = m; j > 0; j--) {
      ratio *= j / (d - j + 1);
      total += ratio;
      if (ratio < 1e-18 * total) break;
    }
    return top + Math.log(total);
  }

  function binomHalfCdf(d, m) {
    if (m < 0) return 0;
    if (m >= d) return 1;
    if (d <= EXACT_D_MAX) return bigToRatio(cumsumBig(d, m)[0], d);
    return Math.exp(logCdfHalf(d, m));
  }

  function binomHalfPmf(d, j) {
    if (j < 0 || j > d) return 0;
    if (d <= EXACT_D_MAX) {
      if (j === 0 || j === d) return Math.pow(2, -d);
      var jj = Math.min(j, d - j);
      return bigToRatio(cumsumBig(d, jj)[1], d);
    }
    return Math.exp(logPmfHalf(d, j));
  }

  function gammaQ(a, x) {
    // regularized upper incomplete gamma Q(a, x)
    if (x <= 0) return 1;
    var lnFront = -x + a * Math.log(x) - lgamma(a);
    if (x < a + 1) {
      var sum = 1 / a, del = sum, ap = a;
      for (var n = 0; n < 10000; n++) {
        ap += 1; del *= x / ap; sum += del;
        if (Math.abs(del) < Math.abs(sum) * 1e-17) break;
      }
      return 1 - sum * Math.exp(lnFront);
    }
    var tiny = 1e-300, b = x + 1 - a, c = 1 / tiny, dd = 1 / b, h = dd;
    for (var i = 1; i < 10000; i++) {
      var an = -i * (i - a);
      b += 2;
      dd = an * dd + b; if (Math.abs(dd) < tiny) dd = tiny;
      c = b + an / c; if (Math.abs(c) < tiny) c = tiny;
      dd = 1 / dd;
      var del2 = dd * c;
      h *= del2;
      if (Math.abs(del2 - 1) < 1e-16) break;
    }
    return Math.exp(lnFront) * h;
  }

  function chi2_1_sf(x) { return x <= 0 ? 1 : gammaQ(0.5, x / 2); }

  function erfc(x) { return x >= 0 ? gammaQ(0.5, x * x) : 2 - gammaQ(0.5, x * x); }

  function normalQuantile(p) {
    // Acklam's rational approximation plus one Halley refinement step
    var a = [-3.969683028665376e1, 2.209460984245205e2, -2.759285104469687e2, 1.38357751867269e2, -3.066479806614716e1, 2.506628277459239];
    var b = [-5.447609879822406e1, 1.615858368580409e2, -1.556989798598866e2, 6.680131188771972e1, -1.328068155288572e1];
    var c = [-7.784894002430293e-3, -3.223964580411365e-1, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
    var d = [7.784695709041462e-3, 3.224671290700398e-1, 2.445134137142996, 3.754408661907416];
    var q, r, x;
    if (p < 0.02425) {
      q = Math.sqrt(-2 * Math.log(p));
      x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
    } else if (p <= 1 - 0.02425) {
      q = p - 0.5; r = q * q;
      x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
    } else {
      q = Math.sqrt(-2 * Math.log(1 - p));
      x = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
    }
    for (var it = 0; it < 2; it++) {
      var e = 0.5 * erfc(-x / Math.SQRT2) - p;
      var u = e * Math.sqrt(2 * Math.PI) * Math.exp(x * x / 2);
      x = x - u / (1 + x * u / 2);
    }
    return x;
  }

  function betacf(a, b, x) {
    var tiny = 1e-300, qab = a + b, qap = a + 1, qam = a - 1, c = 1, d = 1 - qab * x / qap;
    if (Math.abs(d) < tiny) d = tiny;
    d = 1 / d;
    var h = d;
    for (var m = 1; m < 10000; m++) {
      var m2 = 2 * m, aa = m * (b - m) * x / ((qam + m2) * (a + m2));
      d = 1 + aa * d; if (Math.abs(d) < tiny) d = tiny;
      c = 1 + aa / c; if (Math.abs(c) < tiny) c = tiny;
      d = 1 / d; h *= d * c;
      aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
      d = 1 + aa * d; if (Math.abs(d) < tiny) d = tiny;
      c = 1 + aa / c; if (Math.abs(c) < tiny) c = tiny;
      d = 1 / d;
      var del = d * c;
      h *= del;
      if (Math.abs(del - 1) < 1e-16) break;
    }
    return h;
  }

  function betainc(a, b, x) {
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var front = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log1p(-x));
    if (x < (a + 1) / (a + b + 2)) return front * betacf(a, b, x) / a;
    return 1 - front * betacf(b, a, 1 - x) / b;
  }

  function tSf(t, df) {
    if (t === 0) return 0.5;
    var tail = 0.5 * betainc(df / 2, 0.5, df / (df + t * t));
    return t > 0 ? tail : 1 - tail;
  }

  function tQuantile(q, df) {
    if (q === 0.5) return 0;
    if (q < 0.5) return -tQuantile(1 - q, df);
    var target = 1 - q, lo = 0, hi = 1;
    while (tSf(hi, df) > target && hi < 1e12) { lo = hi; hi *= 2; }
    for (var i = 0; i < 200; i++) {
      var mid = 0.5 * (lo + hi);
      if (tSf(mid, df) > target) lo = mid; else hi = mid;
      if (hi - lo <= 1e-15 * Math.max(1, hi)) break;
    }
    return 0.5 * (lo + hi);
  }

  // ---------------------------------------------------------------- p-values and thresholds
  var TESTS = ['exact', 'midp', 'asymptotic', 'asymptotic-cc'];

  function pExact(k, m) {
    var d = k + 2 * m;
    if (d === 0) return 1;
    return Math.min(1, 2 * binomHalfCdf(d, m));
  }
  function pMidp(k, m) {
    var d = k + 2 * m;
    if (d === 0 || k === 0) return 1;
    return Math.max(0, pExact(k, m) - binomHalfPmf(d, m));
  }
  function pAsymptotic(k, m, cc) {
    var d = k + 2 * m;
    if (d === 0) return 1;
    if (cc && k <= 1) return 1;
    var num = cc ? (k - 1) * (k - 1) : k * k;
    return chi2_1_sf(num / d);
  }
  function pValue(k, m, test) {
    switch (test || 'exact') {
      case 'exact': return pExact(k, m);
      case 'midp': return pMidp(k, m);
      case 'asymptotic': return pAsymptotic(k, m, false);
      case 'asymptotic-cc': return pAsymptotic(k, m, true);
      default: throw new Error('unknown test ' + test);
    }
  }
  var mcritCache = {};
  function mCrit(k, alpha, test) {
    alpha = alpha === undefined ? 0.05 : alpha; test = test || 'exact';
    var key = k + '|' + alpha + '|' + test;
    if (key in mcritCache) return mcritCache[key];
    var res;
    if (k === 0 || pValue(k, 0, test) > alpha) res = -1;
    else {
      var lo = 0, hi = 1;
      while (pValue(k, hi, test) <= alpha) { lo = hi; hi *= 2; }
      while (hi - lo > 1) {
        var mid = Math.floor((lo + hi) / 2);
        if (pValue(k, mid, test) <= alpha) lo = mid; else hi = mid;
      }
      res = lo;
    }
    mcritCache[key] = res;
    return res;
  }
  function minK(alpha, test) {
    var k = 1;
    while (pValue(k, 0, test) > alpha) k++;
    return k;
  }
  function floors(alpha) {
    return { alpha: alpha, exact: minK(alpha, 'exact'), mid: minK(alpha, 'midp'), U: minK(alpha, 'asymptotic'), CC: minK(alpha, 'asymptotic-cc') };
  }

  function phi(N, a, b, m) {
    var den = a * (N - a) * b * (N - b);
    if (den <= 0) return null;
    return (b * (N - a) - N * m) / Math.sqrt(den);
  }

  function checkInputs(N, a, b, alpha) {
    [N, a, b].forEach(function (v) {
      if (!Number.isInteger(v) || v < 0) throw new Error('counts must be nonnegative integers');
    });
    if (N < 1) throw new Error('N must be at least 1');
    if (a > N || b > N) throw new Error('a count exceeds N');
    if (!(alpha > 0 && alpha < 1)) throw new Error('alpha must lie strictly between 0 and 1');
  }

  function verdictFromBounds(k, pl, pu, alpha) {
    if (k <= 0 || pl > alpha) return 'Impossible';
    if (pu <= alpha) return 'Guaranteed';
    return 'Undetermined';
  }

  function core(N, a, b, alpha, test) {
    var k = a - b, mmax = Math.min(b, N - a), notes = [], pl, pu, mc;
    if (k <= 0) { pl = pu = 1; mc = -1; }
    else { pl = pValue(k, 0, test); pu = pValue(k, mmax, test); mc = mCrit(k, alpha, test); }
    var verdict = verdictFromBounds(k, pl, pu, alpha);
    if (mmax === 0 && k >= 1) notes.push('Point-identified table (a = N or b = 0): p = 2^(1-k) exactly; item correlation is undefined (Remark 1).');
    if (k === 1 && (test === 'exact' || test === 'asymptotic-cc')) notes.push('k = 1: the exact and continuity-corrected p-values equal 1 for every table.');
    var se = null, wald = null;
    if (N >= 2) {
      var kk = Math.abs(k);
      var lo = Math.sqrt(Math.max(0, kk - kk * kk / N) / (N * (N - 1)));
      var hi = Math.sqrt(Math.max(0, kk + 2 * mmax - kk * kk / N) / (N * (N - 1)));
      se = [100 * lo, 100 * hi];
      var z = normalQuantile(1 - alpha / 2);
      wald = [2 * z * se[0], 2 * z * se[1]];
    }
    return {
      N: N, a: a, b: b, k: k, direction: 'A>B', m_max: mmax, p_lower: pl, p_upper: pu, verdict: verdict,
      m_crit: mc, phi_star: verdict === 'Undetermined' ? phi(N, a, b, mc) : null,
      phi_max: phi(N, a, b, 0), phi_min: phi(N, a, b, mmax), se_range_pp: se, wald_width_range_pp: wald,
      test: test, alpha: alpha, notes: notes, delta_pp: 100 * k / N
    };
  }

  function checkCounts(N, a, b, alpha, test) {
    alpha = alpha === undefined ? 0.05 : alpha; test = test || 'exact';
    checkInputs(N, a, b, alpha);
    if (TESTS.indexOf(test) < 0) throw new Error('unknown test ' + test);
    if (a >= b) return core(N, a, b, alpha, test);
    var rev = core(N, b, a, alpha, test), res = core(N, a, b, alpha, test);
    ['m_max', 'phi_max', 'phi_min', 'se_range_pp', 'wald_width_range_pp'].forEach(function (key) { res[key] = rev[key]; });
    res.notes.push('Scores favour B (k = ' + (a - b) + '). The claim A > B is Impossible; the reverse claim B > A is ' +
      rev.verdict + ' with exact p in [' + fmtG4(rev.p_lower) + ', ' + fmtG4(rev.p_upper) + '].');
    return res;
  }

  // ---------------------------------------------------------------- formatting (matches Python)
  function fmtFixed(x, f) {
    // Python-style fixed formatting: correctly rounded, ties to even.
    if (!isFinite(x)) return String(x);
    var neg = x < 0; var ax = Math.abs(x);
    var exact = ax.toFixed(Math.min(100, f + 40));
    var dot = exact.indexOf('.');
    var keep = exact.slice(0, dot + 1 + f).replace(/\.$/, '');
    var rest = exact.slice(dot + 1 + f);
    var digits = keep.replace('.', '');
    var up = false;
    if (rest.charAt(0) > '5') up = true;
    else if (rest.charAt(0) === '5') {
      if (/[1-9]/.test(rest.slice(1))) up = true;
      else up = (parseInt(digits.charAt(digits.length - 1), 10) % 2) === 1;
    }
    var n = BigInt(digits) + (up ? 1n : 0n);
    var s = n.toString();
    if (f > 0) {
      while (s.length <= f) s = '0' + s;
      s = s.slice(0, s.length - f) + '.' + s.slice(s.length - f);
    }
    return (neg && /[1-9]/.test(s) ? '-' : '') + s;
  }
  function fmtExp1(p) {
    // Python f"{p:.1e}" (e.g. 6.1e-05)
    var s = p.toExponential(1);
    var m = s.match(/^(-?[\d.]+)e([+-])(\d+)$/);
    var e = m[3].length < 2 ? '0' + m[3] : m[3];
    return m[1] + 'e' + m[2] + e;
  }
  function fmtP(p) {
    if (p >= 0.01) return fmtFixed(p, 3);
    if (p >= 0.001) return fmtFixed(p, 4);
    return fmtExp1(p);
  }
  function fmtG4(x) {
    // Python f"{x:.4g}" for the values used in notes (0 < x <= 1)
    if (x === 0) return '0';
    var e = Math.floor(Math.log10(Math.abs(x)));
    if (e < -4 || e >= 4) {
      var s = x.toExponential(3).replace(/\.?0+e/, 'e');
      return s.replace(/e([+-])(\d)$/, 'e$10$2');
    }
    var out = fmtFixed(x, Math.max(0, 3 - e));
    if (out.indexOf('.') >= 0) out = out.replace(/0+$/, '').replace(/\.$/, '');
    return out;
  }
  function fmtAlpha(a) { return String(a); }

  // ---------------------------------------------------------------- rounding (Proposition 5)
  function parsePercent(value, decimals) {
    var s = String(value).trim().replace(/%$/, '').trim();
    if (!/^\d+(\.\d+)?$/.test(s)) throw new Error('cannot parse percentage ' + JSON.stringify(value));
    var parts = s.split('.');
    var inferred = parts.length > 1 ? parts[1].length : 0;
    var dec = decimals === undefined || decimals === null ? inferred : decimals;
    var num = BigInt(parts[0] + (parts[1] || '')); // value * 10^inferred
    var scale = 10n ** BigInt(inferred);
    if (num > 100n * scale) throw new Error('percentage must lie in [0, 100]');
    return { num: num, scale: scale, dec: dec, s: s };
  }
  function ceilDiv(a, b) { return a >= 0n ? (a + b - 1n) / b : -((-a) / b); }
  function floorDiv(a, b) { return a >= 0n ? a / b : -((-a + b - 1n) / b); }

  function countBox(N, p) {
    // r = num / (100 * scale); h = 1 / (2 * 10^dec * 100)
    var NB = BigInt(N);
    var den = 200n * p.scale * 10n ** BigInt(p.dec);      // common denominator
    var r2 = 2n * p.num * 10n ** BigInt(p.dec);           // 2 r * den / 2 ... in units of 1/den
    var hU = p.scale;                                     // h in the same units
    var loNum = r2 - hU; if (loNum < 0n) loNum = 0n;
    var hiNum = r2 + hU; if (hiNum > den) hiNum = den;
    return [Number(ceilDiv(NB * loNum, den)), Number(floorDiv(NB * hiNum, den))];
  }
  function truncBox(N, p) {
    var NB = BigInt(N), den = 200n * p.scale * 10n ** BigInt(p.dec);
    var r2 = 2n * p.num * 10n ** BigInt(p.dec), hU = p.scale;
    var lo = Number(ceilDiv(NB * r2, den));
    var top = r2 + 2n * hU;
    var hi = top > den ? N : Number(ceilDiv(NB * top, den)) - 1;
    return [lo, Math.min(hi, N)];
  }
  function pctStr(p) {
    // value printed with p.dec decimals (Python _pct_str)
    var x = Number(p.num) / Number(p.scale);
    return fmtFixed(x, p.dec) + '%';
  }
  function itemsStr(N, p) {
    var num = BigInt(N) * p.num, den = 100n * p.scale;
    if (num % den === 0n) return (num / den).toString();
    var s = fmtFixed(Number(num) / Number(den), 3);
    return s.replace(/0+$/, '').replace(/\.$/, '');
  }

  function fromPercentages(N, rA, rB, decimals, alpha, test) {
    alpha = alpha === undefined ? 0.05 : alpha; test = test || 'exact';
    if (!Number.isInteger(N) || N < 1) throw new Error('N must be a positive integer');
    var pa = parsePercent(rA, decimals), pb = parsePercent(rB, decimals);
    var sa = pctStr(pa), sb = pctStr(pb), boxes = [], infeasible = [], notes = [], convention = 'round';
    [pa, pb].forEach(function (p) {
      var bx = countBox(N, p);
      if (bx[0] > bx[1]) {
        var tb = truncBox(N, p);
        if (tb[0] <= tb[1]) {
          bx = tb; convention = 'truncate';
          notes.push(pctStr(p) + ' on N = ' + N + ' is attainable only if the value was truncated, not rounded.');
        } else {
          infeasible.push(pctStr(p) + ' of ' + N + ' = ' + itemsStr(N, p) + ' items; not attainable under single-run binary scoring');
        }
      }
      boxes.push(bx);
    });
    var base = { N: N, rA: sa, rB: sb, decimals: [pa.dec, pb.dec], alpha: alpha, test: test, notes: notes };
    if (infeasible.length) {
      return Object.assign(base, {
        feasible: false, convention: null, box: null, pairs: [], verdict_set: [], verdict: 'Infeasible', robust: false,
        p_lower: null, p_upper: null, result: null,
        explanation: infeasible.join('; ') + '. The report may use a different denominator, an item subset, repeated runs, or a copied score (Proposition 5(0)).'
      });
    }
    var pairs = [], single = null;
    for (var a = boxes[0][0]; a <= boxes[0][1]; a++) {
      for (var b = boxes[1][0]; b <= boxes[1][1]; b++) {
        var r = checkCounts(N, a, b, alpha, test);
        pairs.push({ a: a, b: b, verdict: r.verdict, p_lower: r.p_lower, p_upper: r.p_upper });
        single = r;
      }
    }
    if (pairs.length !== 1) single = null;
    var vset = ['Impossible', 'Undetermined', 'Guaranteed'].filter(function (v) { return pairs.some(function (p) { return p.verdict === v; }); });
    var robust = vset.length === 1;
    var expl = pairs.length === 1
      ? sa + ' and ' + sb + ' of ' + N + ' correspond to exactly a = ' + boxes[0][0] + ', b = ' + boxes[1][0] + '.'
      : 'Printed values are compatible with a in [' + boxes[0][0] + ', ' + boxes[0][1] + '] and b in [' + boxes[1][0] + ', ' + boxes[1][1] + '] (' + pairs.length + ' integer pairs).';
    if (!robust) expl += ' The verdict depends on the unrounded counts (rounding-sensitive).';
    return Object.assign(base, {
      feasible: true, convention: convention, box: boxes, pairs: pairs, verdict_set: vset,
      verdict: robust ? vset[0] : 'Rounding-sensitive', robust: robust,
      p_lower: Math.min.apply(null, pairs.map(function (p) { return p.p_lower; })),
      p_upper: Math.max.apply(null, pairs.map(function (p) { return p.p_upper; })),
      result: single, explanation: expl
    });
  }

  // ---------------------------------------------------------------- avg@R (Theorem 2, Corollaries 4-5)
  function tCrit(N, alpha) { return tQuantile(1 - alpha / 2, N - 1); }
  function guaranteeThreshold(N, pbar, alpha) {
    alpha = alpha === undefined ? 0.05 : alpha;
    var c = tCrit(N, alpha);
    return 100 * c * Math.sqrt(2 * Math.min(pbar, 1 - pbar) / (N - 1 + c * c));
  }
  function signflipFloor(N, R, alpha) {
    var K = minK(alpha === undefined ? 0.05 : alpha, 'exact');
    return N < K ? { K: null, delta_pp: null } : { K: K, delta_pp: 100 * K / (N * R) };
  }
  function tGridFloor(N, R, alpha) {
    var c = tCrit(N, alpha === undefined ? 0.05 : alpha);
    var Kt = Math.ceil(c * c * N / (N - 1 + c * c) - 1e-12);
    return Kt >= N ? { K: null, delta_pp: null } : { K: Kt, delta_pp: 100 * Kt / (N * R) };
  }

  // ---------------------------------------------------------------- report (LaTeX sentence)
  var TEST_TEX = { exact: 'exact McNemar', midp: 'mid-$p$ McNemar', asymptotic: 'asymptotic McNemar', 'asymptotic-cc': 'continuity-corrected McNemar' };
  function pTex(p) {
    var s = fmtP(p);
    if (s.indexOf('e') >= 0) { var parts = s.split('e'); return parts[0] + '\\times 10^{' + parseInt(parts[1], 10) + '}'; }
    return s;
  }
  function latexSentence(claim, benchmark) {
    var rounded = claim.rA !== undefined;
    var r = rounded ? claim.result : claim;
    var alpha = fmtAlpha(claim.alpha), test = TEST_TEX[claim.test];
    var where = benchmark ? 'On ' + benchmark + ' ($N=' + claim.N + '$)' : 'On $N=' + claim.N + '$ common items';
    var sa = rounded ? claim.rA.replace('%', '\\%') : claim.a + '/' + claim.N;
    var sb = rounded ? claim.rB.replace('%', '\\%') : claim.b + '/' + claim.N;
    var head = where + ', $' + sa + '$ vs.\\ $' + sb + '$';
    var cite = '\\citep{sixitem}';
    if (claim.verdict === 'Infeasible') {
      return head + ' cannot be checked as a single-run paired comparison: ' + claim.explanation.split('. The report')[0].replace(/%/g, '\\%') + ' ' + cite + '.';
    }
    if (r) head += ' ($k=' + r.k + '$ net items)';
    var lo = pTex(claim.p_lower), hi = pTex(claim.p_upper), v = claim.verdict;
    if (v === 'Rounding-sensitive') {
      return head + ' is rounding-sensitive at $\\alpha=' + alpha + '$: the printed values are compatible with the verdicts ' +
        claim.verdict_set.join(', ') + ', and the ' + test + ' $p$ lies in $[' + lo + ', ' + hi + ']$ ' + cite + '.';
    }
    var tag = '\\textsc{' + v + '}';
    if (v === 'Impossible') {
      if (r && r.k <= 0) return head + ' gives \\textsc{Impossible} for the claim that the first system is better: it does not score higher ' + cite + '.';
      return head + ' is ' + tag + ' at $\\alpha=' + alpha + '$: no paired table compatible with these marginals reaches significance (the ' + test + ' $p$ is at least $' + lo + '$) ' + cite + '.';
    }
    if (v === 'Guaranteed') return head + ' is ' + tag + ' at $\\alpha=' + alpha + '$: every compatible paired table gives ' + test + ' $p\\le ' + hi + '$ ' + cite + '.';
    var tail = r && r.phi_star !== null ? ' and significance requires item-level correlation $\\widehat\\varphi\\ge ' + fmtFixed(r.phi_star, 3) + '$' : '';
    return head + ' is ' + tag + ' at $\\alpha=' + alpha + '$: the ' + test + ' $p$ lies in $[' + lo + ', ' + hi + ']$' + tail + ' ' + cite + '.';
  }

  // ---------------------------------------------------------------- design (mirrors design.py)
  function cellProbabilities(pa, pb, ph) {
    if (!(pa > 0 && pa < 1) || !(pb > 0 && pb < 1)) throw new Error('accuracies must lie strictly between 0 and 1');
    if (!(ph >= -1 && ph <= 1)) throw new Error('phi must lie in [-1, 1]');
    var sigma = Math.sqrt(pa * (1 - pa) * pb * (1 - pb)), p11 = pa * pb + ph * sigma;
    var lo = Math.max(0, pa + pb - 1), hi = Math.min(pa, pb);
    if (p11 < lo - 1e-12 || p11 > hi + 1e-12) {
      throw new Error('phi = ' + ph + ' is infeasible for these accuracies: the Frechet bounds allow phi in [' +
        fmtFixed((lo - pa * pb) / sigma, 4) + ', ' + fmtFixed((hi - pa * pb) / sigma, 4) + ']');
    }
    p11 = Math.min(Math.max(p11, lo), hi);
    return { p11: p11, p10: pa - p11, p01: pb - p11, p00: 1 - pa - pb + p11 };
  }
  function nRequiredFloor(deltaPp, alpha, R) {
    var K = minK(alpha === undefined ? 0.05 : alpha, 'exact');
    return Math.max(Math.ceil(100 * K / (deltaPp * (R || 1)) - 1e-9), K);
  }
  function nRequiredGuaranteed(deltaPp, pbar, alpha) {
    alpha = alpha === undefined ? 0.05 : alpha;
    var lo = 2, hi = 4;
    while (guaranteeThreshold(hi, pbar, alpha) > deltaPp) { lo = hi; hi *= 2; }
    while (hi - lo > 1) {
      var mid = Math.floor((lo + hi) / 2);
      if (guaranteeThreshold(mid, pbar, alpha) <= deltaPp) hi = mid; else lo = mid;
    }
    return guaranteeThreshold(lo, pbar, alpha) > deltaPp ? hi : lo;
  }
  var rCache = {};
  function pDesign(k, m) {
    var d = k + 2 * m;
    return d <= 1000 ? pExact(k, m) : Math.min(1, 2 * Math.exp(logCdfHalf(d, m)));
  }
  function rejectionBounds(N, alpha) {
    var key = String(alpha), out = rCache[key] || (rCache[key] = []);
    var r = out.length ? out[out.length - 1] : -1;
    for (var d = out.length; d <= N; d++) {
      var cand = r;
      while (cand + 1 <= Math.floor((d - 1) / 2) && pDesign(d - 2 * (cand + 1), cand + 1) <= alpha) cand++;
      out.push(cand);
      r = cand;
    }
    return out.slice(0, N + 1);
  }
  function logBinomPmf(n, k, q) {
    if (q <= 0) return k === 0 ? 0 : -Infinity;
    if (q >= 1) return k === n ? 0 : -Infinity;
    return lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + k * Math.log(q) + (n - k) * Math.log1p(-q);
  }
  function binomCdf(r, d, theta) {
    if (r < 0) return 0;
    if (r >= d || theta <= 0) return 1;
    if (theta >= 1) return 0;
    return betainc(d - r, r + 1, 1 - theta);
  }
  function mcnemarPower(N, pa, pb, ph, alpha) {
    alpha = alpha === undefined ? 0.05 : alpha;
    var c = cellProbabilities(pa, pb, ph), q = c.p10 + c.p01;
    if (q <= 0) return 0;
    var theta = c.p01 / q, r = rejectionBounds(N, alpha);
    var mode = Math.min(N, Math.max(0, Math.floor((N + 1) * q))), logMode = logBinomPmf(N, mode, q), total = 0;
    for (var d = 0; d <= N; d++) {
      if (r[d] < 0) continue;
      var lp = logBinomPmf(N, d, q);
      if (lp - logMode < -40) continue;
      total += Math.exp(lp) * binomCdf(r[d], d, theta);
    }
    return Math.min(1, total);
  }
  function nForPower(deltaPp, pb, ph, power, alpha, nMax) {
    alpha = alpha === undefined ? 0.05 : alpha; nMax = nMax || 200000;
    var pa = pb + deltaPp / 100;
    cellProbabilities(pa, pb, ph);
    var ok = function (n) { return mcnemarPower(n, pa, pb, ph, alpha) >= power; };
    var K = minK(alpha, 'exact'), lo = K - 1, hi = Math.max(16, K);
    while (!ok(hi)) { lo = hi; hi *= 2; if (hi > nMax) return null; }
    while (hi - lo > 1) { var mid = Math.floor((lo + hi) / 2); if (ok(mid)) hi = mid; else lo = mid; }
    var n = hi;
    for (var i = 0; i < 200; i++) { if (n - 1 >= 1 && ok(n - 1)) n--; else break; }
    return n;
  }

  var api = {
    cellProbabilities: cellProbabilities, nRequiredFloor: nRequiredFloor, nRequiredGuaranteed: nRequiredGuaranteed,
    mcnemarPower: mcnemarPower, nForPower: nForPower, rejectionBounds: rejectionBounds,
    version: '0.1.0', pExact: pExact, pMidp: pMidp, pAsymptotic: pAsymptotic, pValue: pValue, mCrit: mCrit, minK: minK,
    floors: floors, phi: phi, checkCounts: checkCounts, fromPercentages: fromPercentages, parsePercent: parsePercent,
    guaranteeThreshold: guaranteeThreshold, signflipFloor: signflipFloor, tGridFloor: tGridFloor, tQuantile: tQuantile,
    normalQuantile: normalQuantile, chi2_1_sf: chi2_1_sf, fmtP: fmtP, fmtFixed: fmtFixed, latexSentence: latexSentence,
    binomHalfCdf: binomHalfCdf
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Sixitem = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
