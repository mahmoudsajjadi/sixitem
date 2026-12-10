// SPDX-License-Identifier: MIT
// JS <-> Python parity. Run: node web/tests/parity.test.mjs   (no dependencies)
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const S = require(join(here, '..', 'sixitem.js'));
const fx = JSON.parse(readFileSync(join(here, 'fixtures.json'), 'utf8'));

let pass = 0;
const failures = [];
const TOL = 1e-9;

function close(a, b) {
  if (a === null || b === null) return a === b;
  if (a === b) return true;
  return Math.abs(a - b) <= TOL * Math.max(1, Math.abs(b));
}
function cmp(label, got, exp) {
  let ok;
  if (Array.isArray(exp)) ok = Array.isArray(got) && got.length === exp.length && exp.every((v, i) => cmpVal(got[i], v));
  else ok = cmpVal(got, exp);
  if (ok) pass++; else failures.push(`${label}: got ${JSON.stringify(got)} expected ${JSON.stringify(exp)}`);
}
function cmpVal(got, exp) {
  if (Array.isArray(exp)) return Array.isArray(got) && exp.every((v, i) => cmpVal(got[i], v));
  if (typeof exp === 'number') return Number.isInteger(exp) && Number.isInteger(got) && Math.abs(exp) < 1e15 ? got === exp : close(got, exp);
  return got === exp;
}

for (const c of fx.cases) {
  const id = `${c.kind}(${c.args.join(',')})`;
  if (c.kind === 'counts') {
    const [N, a, b, alpha, test] = c.args;
    const r = S.checkCounts(N, a, b, alpha, test);
    for (const [k, v] of Object.entries(c.expect)) cmp(`${id}.${k}`, r[k], v);
    cmp(`${id}.latex`, S.latexSentence(r, c.bench), c.latex);
  } else {
    const [N, ra, rb, dec, alpha, test] = c.args;
    const r = S.fromPercentages(N, ra, rb, dec, alpha, test);
    for (const [k, v] of Object.entries(c.expect)) {
      if (k === 'result') { for (const [kk, vv] of Object.entries(v)) cmp(`${id}.result.${kk}`, r.result[kk], vv); }
      else cmp(`${id}.${k}`, r[k], v);
    }
    cmp(`${id}.latex`, S.latexSentence(r, c.bench), c.latex);
  }
}
for (const [N, p, a, v] of fx.scalars.guarantee) cmp(`guarantee(${N},${p},${a})`, S.guaranteeThreshold(N, p, a), v);
for (const [q, df, v] of fx.scalars.tquantile) cmp(`tq(${q},${df})`, S.tQuantile(q, df), v);
for (const [a, f] of fx.scalars.floors) { const g = S.floors(a); for (const k of ['exact', 'mid', 'U', 'CC']) cmp(`floors(${a}).${k}`, g[k], f[k]); }
for (const [p, s] of fx.scalars.fmt_p) cmp(`fmtP(${p})`, S.fmtP(p), s);
for (const [N, K] of fx.scalars.tgrid) cmp(`tgrid(${N})`, S.tGridFloor(N, 1).K, K);

const dz = fx.scalars.design;
if (dz) {
  for (const [N, pa, pb, phi, v] of dz.power) cmp(`power(${N},${pa},${pb},${phi})`, S.mcnemarPower(N, pa, pb, phi), v);
  for (const [d, R, v] of dz.n_floor) cmp(`nFloor(${d},${R})`, S.nRequiredFloor(d, 0.05, R), v);
  for (const [d, pb, v] of dz.n_guar) cmp(`nGuar(${d},${pb})`, S.nRequiredGuaranteed(d, pb), v);
  for (const [d, pb, f, v] of dz.n_power) cmp(`nPower(${d},${pb},${f})`, S.nForPower(d, pb, f, 0.8), v);
  cmp('rejectionBounds(600)', S.rejectionBounds(600, 0.05), dz.r_bounds_600);
}

// Atlas: recompute every cell in JS and compare with the table generated in Python (web/atlas.js)
{
  const src = readFileSync(join(here, '..', 'atlas.js'), 'utf8');
  const A = JSON.parse(src.slice(src.indexOf('{'), src.lastIndexOf('}') + 1));
  const halfUp = (num, den) => { // exact fraction rounded half up to 2 decimals
    const q = (BigInt(num) * 1000n) / BigInt(den); // three decimals, truncated
    const r = (q + 5n) / 10n;
    const s = r.toString().padStart(3, '0');
    return s.slice(0, -2) + '.' + s.slice(-2);
  };
  const minGain = (N) => {
    const ok = (t) => { try { return S.mcnemarPower(N, 0.7 + t / 1000, 0.7, 0.47) >= 0.8; } catch (e) { return false; } };
    let hi = 250;
    while (hi > 1) { try { S.cellProbabilities(0.7 + hi / 1000, 0.7, 0.47); break; } catch (e) { hi--; } }
    if (!ok(hi)) return 'n/a';
    let lo = 0;
    while (hi - lo > 1) { const mid = Math.floor((lo + hi) / 2); if (ok(mid)) hi = mid; else lo = mid; }
    return (hi / 10).toFixed(1);
  };
  const need = [1, 2, 5].map((d) => S.nForPower(d, 0.7, 0.47, 0.8));
  for (const row of A.rows) {
    const N = +row[2];
    const exp = [halfUp(600, N), halfUp(500, N), halfUp(900, N), halfUp(600, 16 * N),
      S.fmtFixed(S.guaranteeThreshold(N, 0.5), 2), S.fmtFixed(S.guaranteeThreshold(N, 0.8), 2), S.fmtFixed(S.guaranteeThreshold(N, 0.9), 2),
      minGain(N), ...need.map((n) => (N >= n ? 'yes' : 'no'))];
    cmp(`atlas(${row[0]})`, row.slice(3), exp);
  }
}

console.log(`${pass} checks passed, ${failures.length} failed (${fx.cases.length} cases, tolerance ${TOL})`);
if (failures.length) { console.log(failures.slice(0, 30).join('\n')); process.exit(1); }
