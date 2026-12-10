# SPDX-License-Identifier: MIT
# Correlation, rounding, multiplicity, avg@R and design functions (port of the Python package).

#' Item-level correlation at m reverse wins (paper, eq. 12)
#' @param N,a,b Items and counts.
#' @param m Reverse wins.
#' @return The correlation, or NA for degenerate margins.
#' @export
phi_of_m <- function(N, a, b, m) phi_of(N, a, b, m)

#' Smallest net gain significant under a correlation cap (Proposition 3)
#'
#' Uses b = round(N * p_B) with round-half-even, as Python's \code{round} in the paper's code.
#' @param N Items.
#' @param p_B Baseline accuracy.
#' @param phi_cap Upper bound on the item correlation.
#' @param alpha Two-sided level.
#' @return The smallest k, or NA.
#' @export
min_k_under_cap <- function(N, p_B, phi_cap, alpha = 0.05) {
  b <- round(N * p_B)  # R's round() also rounds half to even
  for (k in min_k(alpha):(N - b)) {
    a <- b + k
    mmax <- min(b, N - a)
    den <- a * (N - a) * b * (N - b)
    if (mmax == 0 || den == 0) {
      if (p_exact(k, 0) <= alpha) return(k) else next
    }
    m_lo <- max(0, ceiling((b * (N - a) - phi_cap * sqrt(den)) / N - 1e-12))
    m_hi <- min(mmax, floor((b * (N - a) + sqrt(den)) / N + 1e-12))
    if (m_lo <= m_hi && p_exact(k, m_lo) <= alpha) return(k)
  }
  NA_integer_
}

#' Bonferroni floor ceil(log2(2J / alpha)) (Theorem 1, eq. 9)
#' @param J Number of comparisons.
#' @param alpha Familywise level.
#' @return An integer (9 for J = 10).
#' @export
bonferroni_floor <- function(J, alpha = 0.05) min_k(alpha / J, "exact")

#' Holm step-r floor (eq. 10)
#' @param J Number of comparisons.
#' @param r Step (rank of the true p-value).
#' @param alpha Familywise level.
#' @return An integer.
#' @export
holm_floor <- function(J, r, alpha = 0.05) {
  if (r < 1 || r > J) stop("r must be between 1 and J", call. = FALSE)
  min_k(alpha / (J - r + 1), "exact")
}

#' Minimum benchmark size for a single-run gain delta (Corollary 3)
#' @param delta Gain as a proportion (0.05 = 5 percentage points).
#' @param alpha Two-sided level.
#' @return ceil(K* / delta).
#' @export
n_min <- function(delta, alpha = 0.05) as.integer(ceiling(min_k(alpha) / delta - 1e-9))

#' R-invariant paired-t guarantee in percentage points (Theorem 2b)
#' @param N Items.
#' @param pbar Pooled mean accuracy.
#' @param alpha Two-sided level.
#' @return Delta^t_guar(N, pbar) in pp.
#' @export
guarantee_threshold <- function(N, pbar, alpha = 0.05) {
  cc <- stats::qt(1 - alpha / 2, N - 1)
  100 * cc * sqrt(2 * min(pbar, 1 - pbar) / (N - 1 + cc^2))
}

#' Exact sign-flip floor K*/(N R) in pp (Corollary 4)
#' @param N Items.
#' @param R Runs per item.
#' @param alpha Two-sided level.
#' @return The floor in pp, or NA if N < K*.
#' @export
signflip_floor <- function(N, R = 1, alpha = 0.05) {
  K <- min_k(alpha)
  if (N < K) NA_real_ else 100 * K / (N * R)
}

#' Paired-t grid floor K_t(N, alpha) (Theorem 2a)
#' @param N Items.
#' @param alpha Two-sided level.
#' @return K_t (4 for every N >= 5 at alpha = 0.05), or NA when K >= N.
#' @export
t_grid_floor <- function(N, alpha = 0.05) {
  cc <- stats::qt(1 - alpha / 2, N - 1)
  Kt <- ceiling(cc^2 * N / (N - 1 + cc^2) - 1e-12)
  if (Kt >= N) NA_integer_ else as.integer(Kt)
}

# ------------------------------------------------------------------ printed percentages
parse_pct <- function(s) {
  s <- trimws(sub("%$", "", as.character(s)))
  if (!grepl("^[0-9]+(\\.[0-9]+)?$", s)) stop("cannot parse percentage ", s, call. = FALSE)
  parts <- strsplit(s, ".", fixed = TRUE)[[1]]
  dec <- if (length(parts) > 1) nchar(parts[2]) else 0
  list(num = as.numeric(paste0(parts, collapse = "")), dec = dec)
}
ceil_div <- function(a, b) -((-a) %/% b)

#' Classify a claim from printed percentages (Proposition 5)
#'
#' Builds the rounding box (eq. 18) with exact integer arithmetic, applies the feasibility check
#' including truncation, and classifies every integer pair in the box.
#' @param N Items.
#' @param rA,rB Printed percentages as strings (keep decimals, e.g. "72.0").
#' @param alpha Two-sided level.
#' @return A list with verdict, verdict_set, p_lower, p_upper, box and, for a single pair, result.
#' @examples
#' from_percentages(500, "72.0", "70.0")$verdict
#' @export
from_percentages <- function(N, rA, rB, alpha = 0.05) {
  boxes <- list()
  infeasible <- character(0)
  for (s in list(rA, rB)) {
    p <- parse_pct(s)
    den <- 200 * 10^(2 * p$dec)
    r2 <- 2 * p$num * 10^p$dec
    hU <- 10^p$dec
    lo <- ceil_div(N * max(0, r2 - hU), den)
    hi <- (N * min(den, r2 + hU)) %/% den
    if (lo > hi) {
      tlo <- ceil_div(N * r2, den)
      thi <- if (r2 + 2 * hU > den) N else ceil_div(N * (r2 + 2 * hU), den) - 1
      if (tlo <= min(thi, N)) {
        lo <- tlo; hi <- min(thi, N)
      } else {
        infeasible <- c(infeasible, s)
      }
    }
    boxes[[length(boxes) + 1]] <- c(lo, hi)
  }
  if (length(infeasible)) {
    return(list(N = N, verdict = "Infeasible", feasible = FALSE, infeasible = infeasible,
                p_lower = NA_real_, p_upper = NA_real_))
  }
  verdicts <- character(0); pl <- 1; pu <- 0; n <- 0; single <- NULL
  for (a in boxes[[1]][1]:boxes[[1]][2]) for (b in boxes[[2]][1]:boxes[[2]][2]) {
    r <- check_counts(N, a, b, alpha)
    verdicts <- c(verdicts, r$verdict)
    pl <- min(pl, r$p_lower); pu <- max(pu, r$p_upper); n <- n + 1; single <- r
  }
  vset <- intersect(c("Impossible", "Undetermined", "Guaranteed"), verdicts)
  list(N = N, feasible = TRUE, box = boxes, verdict_set = vset,
       verdict = if (length(vset) == 1) vset else "Rounding-sensitive",
       p_lower = pl, p_upper = pu, result = if (n == 1) single else NULL)
}

# ------------------------------------------------------------------ design
#' Cell probabilities from accuracies and item correlation (inverse of eq. 12)
#' @param p_a,p_b Accuracies of A and B.
#' @param phi Item correlation.
#' @return Named vector p11, p10, p01, p00; error outside the Frechet bounds.
#' @export
cell_probabilities <- function(p_a, p_b, phi) {
  sigma <- sqrt(p_a * (1 - p_a) * p_b * (1 - p_b))
  p11 <- p_a * p_b + phi * sigma
  lo <- max(0, p_a + p_b - 1); hi <- min(p_a, p_b)
  if (p11 < lo - 1e-12 || p11 > hi + 1e-12) stop("phi is infeasible for these accuracies (Frechet bounds)", call. = FALSE)
  p11 <- min(max(p11, lo), hi)
  c(p11 = p11, p10 = p_a - p11, p01 = p_b - p11, p00 = 1 - p_a - p_b + p11)
}

rejection_bounds <- function(N, alpha = 0.05) {
  out <- integer(N + 1)
  r <- -1
  for (d in 0:N) {
    cand <- r
    while (cand + 1 <= (d - 1) %/% 2 && p_exact(d - 2 * (cand + 1), cand + 1) <= alpha) cand <- cand + 1
    out[d + 1] <- cand
    r <- cand
  }
  out
}

#' Exact power of the exact McNemar test for "A > B"
#' @param N Items.
#' @param p_a,p_b True accuracies.
#' @param phi Item correlation.
#' @param alpha Two-sided level.
#' @return The power.
#' @export
mcnemar_power <- function(N, p_a, p_b, phi, alpha = 0.05) {
  cp <- cell_probabilities(p_a, p_b, phi)
  q <- cp[["p10"]] + cp[["p01"]]
  if (q <= 0) return(0)
  theta <- cp[["p01"]] / q
  r <- rejection_bounds(N, alpha)
  d <- 0:N
  keep <- r >= 0
  min(1, sum(stats::dbinom(d[keep], N, q) * stats::pbinom(r[keep], d[keep], theta)))
}

#' Smallest N with power >= target (bisection, checked downward)
#' @param delta_pp Target gain in percentage points.
#' @param p_b Baseline accuracy.
#' @param phi Item correlation.
#' @param power Target power.
#' @param alpha Two-sided level.
#' @return An integer N.
#' @export
n_for_power <- function(delta_pp, p_b, phi, power = 0.8, alpha = 0.05) {
  p_a <- p_b + delta_pp / 100
  ok <- function(n) mcnemar_power(n, p_a, p_b, phi, alpha) >= power
  lo <- min_k(alpha) - 1; hi <- max(16, min_k(alpha))
  while (!ok(hi)) { lo <- hi; hi <- hi * 2 }
  while (hi - lo > 1) { mid <- (lo + hi) %/% 2; if (ok(mid)) hi <- mid else lo <- mid }
  n <- hi
  for (i in 1:200) if (n - 1 >= 1 && ok(n - 1)) n <- n - 1 else break
  as.integer(n)
}
