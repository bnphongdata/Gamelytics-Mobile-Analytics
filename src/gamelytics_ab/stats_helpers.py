"""Veteran-grade statistical helper functions for A/B testing & revenue forensics.

Author: Bùi Nhất Phong (bnphongdata)
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from math import sqrt

import numpy as np
from scipy import stats


def robust_summary(values: Sequence[float] | np.ndarray) -> dict[str, float]:
    """Compute parametric and non-parametric distribution diagnostics."""
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0:
        raise ValueError("Input array contains no non-NaN values.")

    q25, median, q75, p90, p99 = np.percentile(arr, [25, 50, 75, 90, 99])
    winsorized = stats.mstats.winsorize(arr, limits=(0.05, 0.05))
    return {
        "n": int(arr.size),
        "sum": float(np.sum(arr)),
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
        "min": float(np.min(arr)),
        "p25": float(q25),
        "median": float(median),
        "p75": float(q75),
        "iqr": float(q75 - q25),
        "p90": float(p90),
        "p99": float(p99),
        "max": float(np.max(arr)),
        "skewness": float(stats.skew(arr, bias=False)) if arr.size > 2 else 0.0,
        "winsorized_mean_5pct": float(np.mean(winsorized)),
    }


def mad_modified_zscore(
    values: Sequence[float] | np.ndarray, threshold: float = 3.5
) -> tuple[np.ndarray, np.ndarray]:
    """Return (modified_z_scores, is_outlier_mask) using Median Absolute Deviation."""
    arr = np.asarray(values, dtype=float)
    med = np.nanmedian(arr)
    mad = np.nanmedian(np.abs(arr - med))
    if mad == 0:
        z = np.zeros_like(arr, dtype=float)
        return z, np.zeros_like(arr, dtype=bool)
    mod_z = 0.6745 * (arr - med) / mad
    return mod_z, np.abs(mod_z) > threshold


def gini_coefficient(values: Sequence[float] | np.ndarray) -> float:
    """Compute Gini concentration index (0 = equality, 1 = total concentration)."""
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0 or np.all(arr == 0):
        return 0.0
    if np.any(arr < 0):
        arr = arr - np.min(arr)
    arr = np.sort(arr)
    n = arr.size
    index = np.arange(1, n + 1, dtype=float)
    return float((2.0 * np.sum(index * arr)) / (n * np.sum(arr)) - (n + 1.0) / n)


def top_share(values: Sequence[float] | np.ndarray, top_pct: float) -> float:
    """Return share of total sum held by top `top_pct` (0..1) of sorted positive values."""
    arr = np.sort(np.asarray(values, dtype=float))[::-1]
    total = float(np.sum(arr))
    if arr.size == 0 or total == 0:
        return 0.0
    k = max(1, int(np.ceil(arr.size * top_pct)))
    return float(np.sum(arr[:k]) / total)


def mann_whitney_with_effect(
    x: Sequence[float] | np.ndarray, y: Sequence[float] | np.ndarray
) -> dict[str, float | str]:
    """Run Mann-Whitney U test paired with Cliff's Delta effect size (x vs y)."""
    a = np.asarray(x, dtype=float)
    b = np.asarray(y, dtype=float)
    a = a[~np.isnan(a)]
    b = b[~np.isnan(b)]
    u_stat, p_val = stats.mannwhitneyu(a, b, alternative="two-sided")
    # Cliff's Delta: P(x > y) - P(x < y)
    delta = float((2.0 * u_stat) / (a.size * b.size) - 1.0)
    abs_d = abs(delta)
    if abs_d < 0.147:
        mag = "negligible"
    elif abs_d < 0.33:
        mag = "small"
    elif abs_d < 0.474:
        mag = "medium"
    else:
        mag = "large"
    return {
        "u_statistic": float(u_stat),
        "p_value": float(p_val),
        "cliffs_delta": delta,
        "effect_magnitude": mag,
    }


def welch_t_with_effect(
    x: Sequence[float] | np.ndarray, y: Sequence[float] | np.ndarray
) -> dict[str, float]:
    """Run Welch's two-sample t-test with Cohen's d and 95% CI for (mean_y - mean_x)."""
    a = np.asarray(x, dtype=float)
    b = np.asarray(y, dtype=float)
    a = a[~np.isnan(a)]
    b = b[~np.isnan(b)]
    n1, n2 = a.size, b.size
    m1, m2 = float(np.mean(a)), float(np.mean(b))
    v1, v2 = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))

    diff = m2 - m1
    se = sqrt(v1 / n1 + v2 / n2)
    t_stat, p_val = stats.ttest_ind(b, a, equal_var=False, alternative="two-sided")

    # Welch-Satterthwaite degrees of freedom
    num = (v1 / n1 + v2 / n2) ** 2
    den = ((v1 / n1) ** 2) / (n1 - 1) + ((v2 / n2) ** 2) / (n2 - 1)
    df = num / den if den > 0 else float(n1 + n2 - 2)
    t_crit = float(stats.t.ppf(0.975, df))

    pooled_sd = sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    cohens_d = diff / pooled_sd if pooled_sd > 0 else 0.0

    return {
        "mean_a": m1,
        "mean_b": m2,
        "diff_b_minus_a": diff,
        "rel_lift_pct": (diff / m1 * 100.0) if m1 != 0 else 0.0,
        "t_statistic": float(t_stat),
        "df": float(df),
        "p_value": float(p_val),
        "ci_low": diff - t_crit * se,
        "ci_high": diff + t_crit * se,
        "cohens_d": float(cohens_d),
    }


def wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float, float]:
    """Compute (rate, lower, upper) Wilson score confidence interval for proportions."""
    if total <= 0:
        return 0.0, 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z**2) / total
    center = (p + (z**2) / (2.0 * total)) / denom
    half_width = (z * sqrt((p * (1.0 - p) + (z**2) / (4.0 * total)) / total)) / denom
    return p, max(0.0, center - half_width), min(1.0, center + half_width)


def two_proportion_test(k_a: int, n_a: int, k_b: int, n_b: int) -> dict[str, float]:
    """Compare conversion rates between Group A and Group B with Wilson CIs & Cramér's V."""
    p_a, lo_a, hi_a = wilson_ci(k_a, n_a)
    p_b, lo_b, hi_b = wilson_ci(k_b, n_b)
    diff = p_b - p_a

    p_pool = (k_a + k_b) / (n_a + n_b)
    se_pool = sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
    z_stat = diff / se_pool if se_pool > 0 else 0.0
    p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(z_stat))))

    se_unpooled = sqrt(p_a * (1.0 - p_a) / n_a + p_b * (1.0 - p_b) / n_b)
    ci_low = diff - 1.96 * se_unpooled
    ci_high = diff + 1.96 * se_unpooled

    table = np.array([[k_a, n_a - k_a], [k_b, n_b - k_b]])
    chi2, _, _, _ = stats.chi2_contingency(table, correction=False)
    cramers_v = sqrt(chi2 / (n_a + n_b))

    return {
        "rate_a": p_a,
        "rate_a_ci_low": lo_a,
        "rate_a_ci_high": hi_a,
        "rate_b": p_b,
        "rate_b_ci_low": lo_b,
        "rate_b_ci_high": hi_b,
        "diff_pp": diff * 100.0,
        "diff_pp_ci_low": ci_low * 100.0,
        "diff_pp_ci_high": ci_high * 100.0,
        "relative_lift_pct": (diff / p_a * 100.0) if p_a > 0 else 0.0,
        "relative_risk": (p_b / p_a) if p_a > 0 else 0.0,
        "z_statistic": float(z_stat),
        "p_value": p_val,
        "cramers_v": float(cramers_v),
    }


def srm_chi_square(
    counts: Sequence[int], expected_probs: Sequence[float] | None = None
) -> dict[str, float | bool]:
    """Run Sample Ratio Mismatch (SRM) Chi-square goodness-of-fit test (pass if p > 0.01)."""
    obs = np.asarray(counts, dtype=float)
    total = float(np.sum(obs))
    if expected_probs is None:
        probs = np.full(obs.size, 1.0 / obs.size, dtype=float)
    else:
        probs = np.asarray(expected_probs, dtype=float)
        probs = probs / np.sum(probs)
    expected = total * probs
    chi2_stat, p_val = stats.chisquare(f_obs=obs, f_exp=expected)
    return {
        "total": int(total),
        "chi2_statistic": float(chi2_stat),
        "p_value": float(p_val),
        "srm_passed": bool(p_val > 0.01),
    }


def bootstrap_mean_diff_ci(
    x_a: Sequence[float] | np.ndarray,
    x_b: Sequence[float] | np.ndarray,
    n_boot: int = 5000,
    ci: float = 0.95,
    seed: int = 42,
) -> dict[str, float]:
    """Vectorized fast bootstrap 95% CI for mean(B) - mean(A) using Poisson/multinomial weights or batching."""
    a = np.asarray(x_a, dtype=float)
    b = np.asarray(x_b, dtype=float)
    a = a[~np.isnan(a)]
    b = b[~np.isnan(b)]
    rng = np.random.default_rng(seed)

    # Batch resampling for memory efficiency on 200k+ arrays
    diffs = np.empty(n_boot, dtype=float)
    batch_size = 50
    for start in range(0, n_boot, batch_size):
        end = min(start + batch_size, n_boot)
        m = end - start
        idx_a = rng.integers(0, a.size, size=(m, a.size))
        idx_b = rng.integers(0, b.size, size=(m, b.size))
        means_a = np.mean(a[idx_a], axis=1)
        means_b = np.mean(b[idx_b], axis=1)
        diffs[start:end] = means_b - means_a

    alpha = (1.0 - ci) / 2.0
    low, high = np.percentile(diffs, [100 * alpha, 100 * (1.0 - alpha)])
    observed = float(np.mean(b) - np.mean(a))
    prob_b_gt_a = float(np.mean(diffs > 0))
    return {
        "observed_diff_b_minus_a": observed,
        "ci_low": float(low),
        "ci_high": float(high),
        "prob_b_gt_a": prob_b_gt_a,
    }


def bootstrap_stat_diff_ci(
    x_a: Sequence[float] | np.ndarray,
    x_b: Sequence[float] | np.ndarray,
    stat_fn: Callable[[np.ndarray], float] = np.median,
    n_boot: int = 5000,
    ci: float = 0.95,
    seed: int = 42,
) -> dict[str, float]:
    """Compute bootstrap CI for stat_fn(B) - stat_fn(A) on moderate-size arrays (e.g. payers)."""
    a = np.asarray(x_a, dtype=float)
    b = np.asarray(x_b, dtype=float)
    a = a[~np.isnan(a)]
    b = b[~np.isnan(b)]
    rng = np.random.default_rng(seed)
    diffs = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        boot_a = rng.choice(a, size=a.size, replace=True)
        boot_b = rng.choice(b, size=b.size, replace=True)
        diffs[i] = float(stat_fn(boot_b)) - float(stat_fn(boot_a))
    alpha = (1.0 - ci) / 2.0
    low, high = np.percentile(diffs, [100 * alpha, 100 * (1.0 - alpha)])
    observed = float(stat_fn(b)) - float(stat_fn(a))
    return {
        "observed_diff_b_minus_a": observed,
        "ci_low": float(low),
        "ci_high": float(high),
    }


def benjamini_hochberg_fdr(
    p_values: Sequence[float], alpha: float = 0.05
) -> tuple[np.ndarray, np.ndarray]:
    """Return (adjusted_q_values, rejected_null_mask) via Benjamini-Hochberg FDR."""
    p = np.asarray(p_values, dtype=float)
    m = p.size
    if m == 0:
        return np.array([]), np.array([], dtype=bool)
    order = np.argsort(p)
    ranked_p = p[order]
    ranks = np.arange(1, m + 1, dtype=float)
    q_sorted = np.minimum.accumulate((ranked_p * m / ranks)[::-1])[::-1]
    q_sorted = np.clip(q_sorted, 0.0, 1.0)
    q_vals = np.empty_like(q_sorted)
    q_vals[order] = q_sorted
    return q_vals, q_vals <= alpha
