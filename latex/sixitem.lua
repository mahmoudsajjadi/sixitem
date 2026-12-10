-- SPDX-License-Identifier: MIT
-- sixitem.lua: computation behind sixitem.sty (LuaLaTeX). Port of the sixitem Python core:
-- exact McNemar bounds from marginals, m_crit, phi*, rounding box, LaTeX sentence.
-- Exact big-integer binomial sums for d <= 2000; log-space (Loader saddle point) above.
local M = {}

local EXACT_D_MAX = 2000
local BASE = 10000000            -- big integers: little-endian limbs in base 1e7
local LN2 = math.log(2)

-- ------------------------------------------------------------------ big integers
local function big(n) return {n} end
local function big_add(a, b)
  local r, carry = {}, 0
  for i = 1, math.max(#a, #b) do
    local s = (a[i] or 0) + (b[i] or 0) + carry
    r[i] = s % BASE; carry = s // BASE
  end
  if carry > 0 then r[#r + 1] = carry end
  return r
end
local function big_mul_small(a, m)
  local r, carry = {}, 0
  for i = 1, #a do
    local s = a[i] * m + carry
    r[i] = s % BASE; carry = s // BASE
  end
  while carry > 0 do r[#r + 1] = carry % BASE; carry = carry // BASE end
  return r
end
local function big_div_small(a, m)  -- exact division expected
  local r, rem = {}, 0
  for i = #a, 1, -1 do
    local cur = rem * BASE + a[i]
    r[i] = cur // m; rem = cur % m
  end
  while #r > 1 and r[#r] == 0 do r[#r] = nil end
  return r
end
local function big_log(a)       -- natural log of a big integer (> 0)
  local n = #a
  local top = a[n] + 0.0          -- float: three limbs can exceed the 64-bit integer range
  if n >= 2 then top = top * BASE + a[n - 1] end
  if n >= 3 then top = top * BASE + a[n - 2] end
  local used = math.min(n, 3)
  return math.log(top) + (n - used) * math.log(BASE)
end

-- sum_{j<=m} C(d, j) and C(d, m) as big integers (0 <= m < d)
local function cumsum(d, m)
  local c, total = big(1), big(1)
  for j = 1, m do
    c = big_div_small(big_mul_small(c, d - j + 1), j)
    total = big_add(total, c)
  end
  return total, c
end

-- ------------------------------------------------------------------ special functions
local function lgamma(x)  -- Lanczos (g = 7, n = 9)
  local c = {0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
    -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7}
  if x < 0.5 then return math.log(math.pi / math.abs(math.sin(math.pi * x))) - lgamma(1 - x) end
  x = x - 1
  local a, t = c[1], x + 7.5
  for i = 2, 9 do a = a + c[i] / (x + i - 1) end
  return 0.5 * math.log(2 * math.pi) + (x + 0.5) * math.log(t) - t + math.log(a)
end
local function stirlerr(n)
  if n <= 15 then return lgamma(n + 1) - (n + 0.5) * math.log(n) + n - 0.5 * math.log(2 * math.pi) end
  local nn = n * n
  local s0, s1, s2, s3, s4 = 1/12, 1/360, 1/1260, 1/1680, 1/1188
  if n > 500 then return (s0 - s1 / nn) / n end
  if n > 80 then return (s0 - (s1 - s2 / nn) / nn) / n end
  if n > 35 then return (s0 - (s1 - (s2 - s3 / nn) / nn) / nn) / n end
  return (s0 - (s1 - (s2 - (s3 - s4 / nn) / nn) / nn) / nn) / n
end
local function bd0(x, mu)
  if math.abs(x - mu) < 0.1 * (x + mu) then
    local v = (x - mu) / (x + mu)
    local s, ej, v2 = (x - mu) * v, 2 * x * v, v * v
    for j = 1, 999 do
      ej = ej * v2
      local s1 = s + ej / (2 * j + 1)
      if s1 == s then return s1 end
      s = s1
    end
    return s
  end
  return x * math.log(x / mu) + mu - x
end
local function log_pmf_half(d, j)
  if j < 0 or j > d then return -math.huge end
  if j == 0 or j == d then return -d * LN2 end
  local h = d / 2
  return stirlerr(d) - stirlerr(j) - stirlerr(d - j) - bd0(j, h) - bd0(d - j, h)
    + 0.5 * math.log(d / (2 * math.pi * j * (d - j)))
end
local function log_cdf_half(d, m)
  if m < 0 then return -math.huge end
  if m >= d then return 0 end
  if 2 * m >= d then return math.log(1 - math.exp(log_cdf_half(d, d - m - 1))) end
  local total, ratio = 1, 1
  for j = m, 1, -1 do
    ratio = ratio * j / (d - j + 1)
    total = total + ratio
    if ratio < 1e-18 * total then break end
  end
  return log_pmf_half(d, m) + math.log(total)
end

-- ------------------------------------------------------------------ McNemar
function M.p_exact(k, m)
  local d = k + 2 * m
  if d == 0 then return 1 end
  if m >= d then return 1 end
  local lp
  if d <= EXACT_D_MAX then
    local total = cumsum(d, m)
    lp = big_log(total) - d * LN2
  else
    lp = log_cdf_half(d, m)
  end
  return math.min(1, 2 * math.exp(lp))
end

function M.m_crit(k, alpha)
  if k <= 0 or M.p_exact(k, 0) > alpha then return -1 end
  local lo, hi = 0, 1
  while M.p_exact(k, hi) <= alpha do lo, hi = hi, hi * 2 end
  while hi - lo > 1 do
    local mid = (lo + hi) // 2
    if M.p_exact(k, mid) <= alpha then lo = mid else hi = mid end
  end
  return lo
end

local function phi(N, a, b, m)
  local den = a * (N - a) * b * (N - b)
  if den <= 0 then return nil end
  return (b * (N - a) - N * m) / math.sqrt(den)
end

function M.check_counts(N, a, b, alpha)
  local hi, lo = math.max(a, b), math.min(a, b)
  local k = a - b
  local mmax = math.min(lo, N - hi)
  local r = {N = N, a = a, b = b, k = k, m_max = mmax, alpha = alpha}
  if k <= 0 then
    r.p_lower, r.p_upper, r.m_crit, r.verdict = 1, 1, -1, "Impossible"
  else
    r.p_lower, r.p_upper = M.p_exact(k, 0), M.p_exact(k, mmax)
    r.m_crit = M.m_crit(k, alpha)
    if r.p_lower > alpha then r.verdict = "Impossible"
    elseif r.p_upper <= alpha then r.verdict = "Guaranteed"
    else r.verdict = "Undetermined" end
  end
  if r.verdict == "Undetermined" then r.phi_star = phi(N, a, b, r.m_crit) end
  return r
end

-- ------------------------------------------------------------------ printed percentages
local function parse_pct(s)
  s = tostring(s):gsub("%%", ""):gsub("^%s+", ""):gsub("%s+$", "")
  local ip, fp = s:match("^(%d+)%.?(%d*)$")
  if not ip then error("sixitem: cannot parse percentage " .. s) end
  local dec = #fp
  return {num = tonumber(ip .. fp), dec = dec, s = s}
end
local function ceil_div(a, b) return -((-a) // b) end
local function count_box(N, p)
  local den = 200 * 10 ^ p.dec * 10 ^ p.dec
  den = math.tointeger(den)
  local r2 = math.tointeger(2 * p.num * 10 ^ p.dec)
  local hU = math.tointeger(10 ^ p.dec)
  local lo_num = math.max(0, r2 - hU)
  local hi_num = math.min(den, r2 + hU)
  return ceil_div(N * lo_num, den), (N * hi_num) // den, den, r2, hU
end
local function trunc_box(N, p)
  local _, _, den, r2, hU = count_box(N, p)
  local lo = ceil_div(N * r2, den)
  local top = r2 + 2 * hU
  local hi
  if top > den then hi = N else hi = ceil_div(N * top, den) - 1 end
  return lo, math.min(hi, N)
end
local function fmt_fixed(x, f) return string.format("%." .. f .. "f", x) end
local function pct_str(p) return fmt_fixed(p.num / 10 ^ p.dec, p.dec) .. "%" end
local function items_str(N, p)
  local num, den = N * p.num, math.tointeger(100 * 10 ^ p.dec)
  if num % den == 0 then return tostring(num // den) end
  local s = fmt_fixed(num / den, 3):gsub("0+$", ""):gsub("%.$", "")
  return s
end

function M.from_percentages(N, ra, rb, alpha)
  local pa, pb = parse_pct(ra), parse_pct(rb)
  local res = {N = N, rA = pct_str(pa), rB = pct_str(pb), alpha = alpha, rounded = true}
  local boxes, infeasible = {}, {}
  for _, p in ipairs({pa, pb}) do
    local lo, hi = count_box(N, p)
    if lo > hi then
      local tlo, thi = trunc_box(N, p)
      if tlo <= thi then lo, hi = tlo, thi
      else infeasible[#infeasible + 1] = pct_str(p) .. " of " .. N .. " = " .. items_str(N, p)
        .. " items; not attainable under single-run binary scoring" end
    end
    boxes[#boxes + 1] = {lo, hi}
  end
  if #infeasible > 0 then
    res.verdict = "Infeasible"
    res.explanation = table.concat(infeasible, "; ")
    return res
  end
  local seen, n, single = {}, 0, nil
  res.p_lower, res.p_upper = 1, 0
  for a = boxes[1][1], boxes[1][2] do
    for b = boxes[2][1], boxes[2][2] do
      local r = M.check_counts(N, a, b, alpha)
      seen[r.verdict] = true
      res.p_lower = math.min(res.p_lower, r.p_lower)
      res.p_upper = math.max(res.p_upper, r.p_upper)
      n = n + 1; single = r
    end
  end
  local vset = {}
  for _, v in ipairs({"Impossible", "Undetermined", "Guaranteed"}) do if seen[v] then vset[#vset + 1] = v end end
  res.verdict_set = vset
  res.verdict = (#vset == 1) and vset[1] or "Rounding-sensitive"
  if n == 1 then res.result = single end
  return res
end

-- the single-table result: the claim itself for counts, the unique box pair (or nil) for percentages
local function core_of(c)
  if c.rounded then return c.result end
  return c
end

-- ------------------------------------------------------------------ formatting (as in Python)
function M.fmt_p(p)
  if p >= 0.01 then return fmt_fixed(p, 3) end
  if p >= 0.001 then return fmt_fixed(p, 4) end
  local s = string.format("%.1e", p)
  return s
end
local function p_tex(p)
  local s = M.fmt_p(p)
  local mant, ex = s:match("^(.-)e(.*)$")
  if mant then return mant .. "\\times 10^{" .. tostring(math.tointeger(tonumber(ex))) .. "}" end
  return s
end
local function alpha_str(a) local s = string.format("%g", a); return s end

function M.sentence(c, bench, citecmd)
  local r = core_of(c)
  local where = bench and bench ~= "" and ("On " .. bench .. " ($N=" .. c.N .. "$)") or ("On $N=" .. c.N .. "$ common items")
  local sa, sb
  if c.rounded then sa, sb = c.rA:gsub("%%", "\\%%"), c.rB:gsub("%%", "\\%%")
  else sa, sb = c.a .. "/" .. c.N, c.b .. "/" .. c.N end
  local head = where .. ", $" .. sa .. "$ vs.\\ $" .. sb .. "$"
  local cite = "\\" .. (citecmd or "citep") .. "{sixitem}"
  local alpha, test = alpha_str(c.alpha), "exact McNemar"
  if c.verdict == "Infeasible" then
    return head .. " cannot be checked as a single-run paired comparison: " .. c.explanation:gsub("%%", "\\%%") .. " " .. cite .. "."
  end
  if r then head = head .. " ($k=" .. r.k .. "$ net items)" end
  local lo, hi, v = p_tex(c.p_lower), p_tex(c.p_upper), c.verdict
  if v == "Rounding-sensitive" then
    return head .. " is rounding-sensitive at $\\alpha=" .. alpha .. "$: the printed values are compatible with the verdicts "
      .. table.concat(c.verdict_set, ", ") .. ", and the " .. test .. " $p$ lies in $[" .. lo .. ", " .. hi .. "]$ " .. cite .. "."
  end
  local tag = "\\textsc{" .. v .. "}"
  if v == "Impossible" then
    if r and r.k <= 0 then
      return head .. " gives \\textsc{Impossible} for the claim that the first system is better: it does not score higher " .. cite .. "."
    end
    return head .. " is " .. tag .. " at $\\alpha=" .. alpha .. "$: no paired table compatible with these marginals reaches significance (the "
      .. test .. " $p$ is at least $" .. lo .. "$) " .. cite .. "."
  end
  if v == "Guaranteed" then
    return head .. " is " .. tag .. " at $\\alpha=" .. alpha .. "$: every compatible paired table gives " .. test .. " $p\\le " .. hi .. "$ " .. cite .. "."
  end
  local tail = ""
  if r and r.phi_star then tail = " and significance requires item-level correlation $\\widehat\\varphi\\ge " .. fmt_fixed(r.phi_star, 3) .. "$" end
  return head .. " is " .. tag .. " at $\\alpha=" .. alpha .. "$: the " .. test .. " $p$ lies in $[" .. lo .. ", " .. hi .. "]$" .. tail .. " " .. cite .. "."
end

-- ------------------------------------------------------------------ TeX interface
M.last = nil
function M.tex_check(N, a, b, alpha, pct, bench)
  N, alpha = tonumber(N), tonumber(alpha)
  if pct then M.last = M.from_percentages(N, a, b, alpha) else M.last = M.check_counts(N, tonumber(a), tonumber(b), alpha) end
  M.last.bench = bench
end
local function out(s) tex.sprint(-2, s) end   -- catcode 12 (verbatim characters)
function M.tex_verdict() out(M.last.verdict) end
function M.tex_pL() out(M.last.p_lower and M.fmt_p(M.last.p_lower) or "--") end
function M.tex_pU() out(M.last.p_upper and M.fmt_p(M.last.p_upper) or "--") end
function M.tex_phistar()
  local r = core_of(M.last)
  out((r and r.phi_star) and fmt_fixed(r.phi_star, 3) or "--")
end
function M.tex_k()
  local r = core_of(M.last)
  out(r and tostring(r.k) or "--")
end
function M.tex_mcrit()
  local r = core_of(M.last)
  out(r and tostring(r.m_crit) or "--")
end
function M.tex_sentence(citecmd) tex.sprint(M.sentence(M.last, M.last.bench, citecmd)) end
function M.sentence_string(citecmd) return M.sentence(M.last, M.last.bench, citecmd) end

return M
