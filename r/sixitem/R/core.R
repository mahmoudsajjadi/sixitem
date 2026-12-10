# SPDX-License-Identifier: MIT
# Exact, mid-p and asymptotic McNemar bounds from marginal accuracies (port of the Python package).

#' Two-sided exact McNemar p-value p_E(k, m)
#'
#' \eqn{2 P(Bin(k + 2m, 1/2) \le m)}, capped at 1 (paper, eq. 2).
#' @param k Net gain (n10 - n01), a nonnegative integer.
#' @param m Reverse wins n01, a nonnegative integer.
#' @return The p-value.
#' @examples
#' p_exact(10, 0)   # 2^-9
#' @export
p_exact <- function(k, m) {
  d <- k + 2 * m
  if (d == 0) return(1)
  min(1, 2 * stats::pbinom(m, d, 0.5))
}

#' Two-sided mid-p McNemar value
#' @inheritParams p_exact
#' @return The mid-p value \eqn{p_E(k, m) - P(Bin(k+2m, 1/2) = m)}.
#' @export
p_midp <- function(k, m) {
  d <- k + 2 * m
  if (d == 0 || k == 0) return(1)
  max(0, p_exact(k, m) - stats::dbinom(m, d, 0.5))
}

#' Asymptotic McNemar p-value (chi-square with one degree of freedom)
#' @inheritParams p_exact
#' @param cc Use the continuity correction.
#' @return The p-value.
#' @export
p_asymptotic <- function(k, m, cc = FALSE) {
  d <- k + 2 * m
  if (d == 0) return(1)
  if (cc && k <= 1) return(1)
  num <- if (cc) (k - 1)^2 else k^2
  stats::pchisq(num / d, df = 1, lower.tail = FALSE)
}

p_value <- function(k, m, test = "exact") {
  switch(test,
    "exact" = p_exact(k, m),
    "midp" = p_midp(k, m),
    "asymptotic" = p_asymptotic(k, m, FALSE),
    "asymptotic-cc" = p_asymptotic(k, m, TRUE),
    stop("test must be one of exact, midp, asymptotic, asymptotic-cc", call. = FALSE)
  )
}

#' Maximum allowable reverse wins m_crit(k, alpha)
#'
#' The largest m with p(k, m) <= alpha, or -1 if none (paper, Proposition 2). Exponential
#' bracketing and bisection, valid by monotonicity (Lemma 1).
#' @inheritParams p_exact
#' @param alpha Two-sided level.
#' @param test One of "exact", "midp", "asymptotic", "asymptotic-cc".
#' @return An integer.
#' @export
m_crit <- function(k, alpha = 0.05, test = "exact") {
  if (k <= 0 || p_value(k, 0, test) > alpha) return(-1L)
  lo <- 0
  hi <- 1
  while (p_value(k, hi, test) <= alpha) {
    lo <- hi
    hi <- hi * 2
  }
  while (hi - lo > 1) {
    mid <- (lo + hi) %/% 2
    if (p_value(k, mid, test) <= alpha) lo <- mid else hi <- mid
  }
  as.integer(lo)
}

#' Smallest net gain with p(k, 0) <= alpha
#' @inheritParams m_crit
#' @return An integer.
#' @export
min_k <- function(alpha = 0.05, test = "exact") {
  k <- 1
  while (p_value(k, 0, test) > alpha) k <- k + 1
  as.integer(k)
}

#' Impossibility floors of Theorem 1
#' @param alpha Two-sided level.
#' @return A named integer vector: exact, mid, U, CC (6, 5, 4, 6 at alpha = 0.05).
#' @examples
#' floors(0.05)
#' @export
floors <- function(alpha = 0.05) {
  c(exact = min_k(alpha, "exact"), mid = min_k(alpha, "midp"),
    U = min_k(alpha, "asymptotic"), CC = min_k(alpha, "asymptotic-cc"))
}

phi_of <- function(N, a, b, m) {
  den <- a * (N - a) * b * (N - b)
  if (den <= 0) return(NA_real_)
  (b * (N - a) - N * m) / sqrt(den)
}

check_inputs <- function(N, a, b, alpha) {
  ok <- function(x) is.numeric(x) && length(x) == 1 && !is.na(x) && x == round(x) && x >= 0
  if (!ok(N) || !ok(a) || !ok(b) || N < 1) stop("N, a and b must be nonnegative whole numbers (N >= 1)", call. = FALSE)
  if (a > N || b > N) stop("a and b cannot exceed N; pass counts, or use from_percentages()", call. = FALSE)
  if (!(alpha > 0 && alpha < 1)) stop("alpha must lie strictly between 0 and 1", call. = FALSE)
}

core_result <- function(N, a, b, alpha, test) {
  k <- a - b
  mmax <- min(b, N - a)
  if (k <= 0) {
    pl <- 1; pu <- 1; mc <- -1L
  } else {
    pl <- p_value(k, 0, test); pu <- p_value(k, mmax, test); mc <- m_crit(k, alpha, test)
  }
  verdict <- if (k <= 0 || pl > alpha) "Impossible" else if (pu <= alpha) "Guaranteed" else "Undetermined"
  se <- c(NA_real_, NA_real_)
  if (N >= 2) {
    kk <- abs(k)
    se <- 100 * c(sqrt(max(0, kk - kk^2 / N) / (N * (N - 1))), sqrt(max(0, kk + 2 * mmax - kk^2 / N) / (N * (N - 1))))
  }
  structure(list(
    N = N, a = a, b = b, k = k, m_max = mmax, p_lower = pl, p_upper = pu, verdict = verdict,
    m_crit = mc, phi_star = if (verdict == "Undetermined") phi_of(N, a, b, mc) else NA_real_,
    phi_max = phi_of(N, a, b, 0), phi_min = phi_of(N, a, b, mmax), se_range_pp = se,
    test = test, alpha = alpha
  ), class = "sixitem_result")
}

#' Classify "A outperforms B" from item counts
#'
#' Sharp exact McNemar bounds over every paired table compatible with (N, a, b), the verdict
#' (Impossible, Undetermined, Guaranteed), m_crit, phi* and the paired SE range
#' (paper: Corollary 2, Definition 1, Proposition 2, Corollary 6).
#' @param N Number of common items.
#' @param a,b Items solved by A and B.
#' @param alpha Two-sided level.
#' @param test McNemar variant.
#' @return An object of class \code{sixitem_result}.
#' @examples
#' r <- check_counts(500, 360, 350)
#' r$verdict; r$m_crit; round(r$phi_star, 3)
#' @export
check_counts <- function(N, a, b, alpha = 0.05, test = "exact") {
  check_inputs(N, a, b, alpha)
  if (a >= b) return(core_result(N, a, b, alpha, test))
  rev <- core_result(N, b, a, alpha, test)
  res <- core_result(N, a, b, alpha, test)
  for (key in c("m_max", "phi_max", "phi_min", "se_range_pp")) res[[key]] <- rev[[key]]
  res
}

#' @export
print.sixitem_result <- function(x, ...) {
  cat(sprintf("%s  (%s McNemar, alpha = %g)\n", x$verdict, x$test, x$alpha))
  cat(sprintf("  N = %d, a = %d, b = %d, k = %d net items\n", as.integer(x$N), as.integer(x$a), as.integer(x$b), as.integer(x$k)))
  cat(sprintf("  p in [%s, %s]\n", fmt_p(x$p_lower), fmt_p(x$p_upper)))
  if (x$verdict == "Undetermined") {
    cat(sprintf("  Significant iff A loses at most m_crit = %d items to B (phi >= %.3f)\n", x$m_crit, x$phi_star))
  }
  cat("Cite: citation(\"sixitem\")\n")
  invisible(x)
}

#' Format a p-value at the paper's display precision
#' @param p A p-value.
#' @return A string (0.597, 0.0020, 6.1e-05).
#' @export
fmt_p <- function(p) {
  if (p >= 0.01) return(sprintf("%.3f", p))
  if (p >= 0.001) return(sprintf("%.4f", p))
  sprintf("%.1e", p)
}
