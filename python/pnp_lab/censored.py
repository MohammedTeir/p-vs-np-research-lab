"""Censoring-aware, outcome-unconditional scaling statistics (Phase 8).

Audit finding A-06: the Phase 5 analysis split instances by outcome
(SAT/UNSAT), which selects on a property of the random formula itself, and
dropped decision-budget UNKNOWN runs, which biases medians downwards. This
module estimates solver work per (family, ratio, n) cell over *all*
instances. An UNKNOWN run is a right-censored observation: its true work is at
least the recorded value.

All results are descriptive statistics of finite samples from one
implementation. None of them is an asymptotic complexity statement.
"""
from __future__ import annotations

import math
import random
from statistics import mean

from .complexity import fit_log_linear_scaling, fit_log_log_scaling


def _ordered(values, censored):
    """Sort observations with every censored value after every observed value.

    This is valid when each censored value is >= every uncensored value (true
    for a decision budget: a completed run never exceeds the budget, and a
    censored run has reached it). Otherwise ValueError is raised.
    """
    values = [float(v) for v in values]
    censored = [bool(c) for c in censored]
    if len(values) != len(censored):
        raise ValueError("values and censored flags must have equal lengths")
    if not values:
        raise ValueError("at least one observation is required")
    observed = sorted(v for v, c in zip(values, censored) if not c)
    lower_bounds = sorted(v for v, c in zip(values, censored) if c)
    if observed and lower_bounds and lower_bounds[0] < observed[-1]:
        raise ValueError("a censored value lies below an observed value; ordering is not identified")
    return [(v, False) for v in observed] + [(v, True) for v in lower_bounds]


def censored_median(values, censored):
    """Sample median, or None if it falls on a censored observation.

    With m of n observations censored (all of them above every observed
    value), the sample median is identified iff the middle order
    statistic(s) are observed, i.e. iff m < n/2 for odd n and m < n/2 for even
    n (both middle values must be observed).
    """
    ordered = _ordered(values, censored)
    n = len(ordered)
    middle = [n // 2] if n % 2 else [n // 2 - 1, n // 2]
    if any(ordered[i][1] for i in middle):
        return None
    return sum(ordered[i][0] for i in middle) / len(middle)


def binomial_cdf(k: int, n: int) -> float:
    """P(B <= k) for B ~ Binomial(n, 1/2), computed exactly."""
    if k < 0:
        return 0.0
    k = min(k, n)
    return sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n


def median_ci_ranks(n: int, confidence: float = 0.95):
    """1-based ranks (l, u) of the distribution-free order-statistic CI.

    For i.i.d. continuous observations, P(X_(l) <= median <= X_(u)) >=
    1 - 2*P(B <= l-1) with B ~ Bin(n, 1/2) and u = n - l + 1. With ties
    (integer work counts) the interval is conservative for the population
    median. Returns None if no l >= 1 achieves the requested confidence.
    """
    if not 0 < confidence < 1:
        raise ValueError("confidence must lie strictly between zero and one")
    alpha = 1 - confidence
    best = None
    for l in range(1, n // 2 + 1):
        if binomial_cdf(l - 1, n) <= alpha / 2:
            best = l
        else:
            break
    if best is None:
        return None
    return best, n - best + 1, 1 - 2 * binomial_cdf(best - 1, n)


def median_ci(values, censored, confidence: float = 0.95) -> dict:
    """Order-statistic CI for the median; an endpoint on a censored value is None."""
    ordered = _ordered(values, censored)
    ranks = median_ci_ranks(len(ordered), confidence)
    if ranks is None:
        return {"low": None, "high": None, "coverage": None, "low_rank": None, "high_rank": None}
    l, u, coverage = ranks
    low, low_c = ordered[l - 1]
    high, high_c = ordered[u - 1]
    return {"low": None if low_c else low, "high": None if high_c else high,
            "coverage": coverage, "low_rank": l, "high_rank": u}


def summarize_cells(rows, metric: str = "decisions", confidence: float = 0.95) -> list[dict]:
    """Per (family, ratio, n) cell: outcome counts, censored median, order-statistic CI.

    Only ``decisions`` is supported. The budget censors the decision counter,
    so an UNKNOWN run's decision count (= budget) is >= every completed run's.
    No such ordering holds for propagations, so treating an UNKNOWN run's
    propagation count as a lower bound above all observed values is invalid.
    """
    if metric != "decisions":
        raise ValueError("only the budget-censored 'decisions' metric has a valid censoring order")
    cells = {}
    for row in rows:
        key = (str(row["family"]), str(row["ratio"]), int(row["variables"]))
        cells.setdefault(key, []).append(row)
    out = []
    for (family, ratio, n_vars), group in sorted(cells.items()):
        values = [float(r[metric]) for r in group]
        flags = [str(r["status"]) == "UNKNOWN" for r in group]
        ci = median_ci(values, flags, confidence)
        out.append({
            "family": family, "ratio": ratio, "variables": n_vars, "metric": metric,
            "instances": len(group),
            "sat": sum(str(r["status"]) == "SAT" for r in group),
            "unsat": sum(str(r["status"]) == "UNSAT" for r in group),
            "censored": sum(flags),
            "median": censored_median(values, flags),
            "ci_low": ci["low"], "ci_high": ci["high"], "ci_coverage": ci["coverage"],
        })
    return out


def _rmse(residuals):
    return math.sqrt(mean(r * r for r in residuals))


def bootstrap_scaling_fit(cells: dict, *, resamples: int = 2000, seed: int = 0,
                          confidence: float = 0.95) -> dict:
    """Fit log(median work) against n (power law and exponential) with a bootstrap.

    *cells* maps n -> list of (value, censored). The point estimate uses the
    observed censored medians. Each bootstrap replicate resamples instances
    with replacement *within* each n (instances are independent; sizes are
    fixed by design) and refits. Replicates in which some median is not
    identified are counted and excluded; that fraction is reported, because a
    large value means the CI is conditional on an unusual event.

    Leave-largest-out: both models are refitted without the largest n and
    used to predict log(median) there. This is a descriptive extrapolation
    check, not a model-selection theorem.
    """
    sizes = sorted(cells)
    if len(sizes) < 3:
        raise ValueError("at least three sizes are required")

    def medians(sample_cells):
        meds = []
        for n in sizes:
            obs = sample_cells[n]
            m = censored_median([v for v, _ in obs], [c for _, c in obs])
            if m is None or m <= 0:
                return None
            meds.append(m)
        return meds

    point = medians(cells)
    if point is None:
        return {"fit_status": "median_not_identified_or_nonpositive", "sizes": sizes}
    power = fit_log_log_scaling(sizes, point)
    expo = fit_log_linear_scaling(sizes, point)

    rng = random.Random(seed)
    slopes, rates, failed = [], [], 0
    for _ in range(resamples):
        sample = {n: [cells[n][rng.randrange(len(cells[n]))] for _ in cells[n]] for n in sizes}
        meds = medians(sample)
        if meds is None:
            failed += 1
            continue
        slopes.append(fit_log_log_scaling(sizes, meds)["slope"])
        rates.append(fit_log_linear_scaling(sizes, meds)["rate"])

    def pct(values, p):
        values = sorted(values)
        pos = (len(values) - 1) * p
        lo, hi = math.floor(pos), math.ceil(pos)
        return values[lo] if lo == hi else values[lo] * (hi - pos) + values[hi] * (pos - lo)

    alpha = 1 - confidence
    result = {
        "fit_status": "descriptive_fit", "sizes": sizes, "medians": point,
        "power_slope": power["slope"], "power_intercept": power["intercept"],
        "power_rmse_log": _rmse(power["residuals_log_space"]),
        "exp_rate": expo["rate"], "exp_intercept": expo["intercept"],
        "exp_rmse_log": _rmse(expo["residuals_log_space"]),
        "bootstrap_resamples": resamples, "bootstrap_unidentified": failed,
        "power_slope_ci": (pct(slopes, alpha / 2), pct(slopes, 1 - alpha / 2)) if slopes else None,
        "exp_rate_ci": (pct(rates, alpha / 2), pct(rates, 1 - alpha / 2)) if rates else None,
    }
    if len(sizes) >= 4:
        train, target = sizes[:-1], sizes[-1]
        p_fit = fit_log_log_scaling(train, point[:-1])
        e_fit = fit_log_linear_scaling(train, point[:-1])
        actual = math.log(point[-1])
        result["holdout_size"] = target
        result["power_holdout_error_log"] = p_fit["intercept"] + p_fit["slope"] * math.log(target) - actual
        result["exp_holdout_error_log"] = e_fit["intercept"] + e_fit["rate"] * target - actual
    return result


def cells_from_rows(rows, family: str, ratio: str, metric: str = "decisions") -> dict:
    """Collect {n: [(value, censored), ...]} for one (family, ratio) stratum, all outcomes."""
    cells = {}
    for row in rows:
        if str(row["family"]) == family and str(row["ratio"]) == ratio:
            cells.setdefault(int(row["variables"]), []).append(
                (float(row[metric]), str(row["status"]) == "UNKNOWN"))
    return cells


def bootstrap_median_log_ratio(a, b, *, resamples: int = 2000, seed: int = 0,
                               confidence: float = 0.95) -> dict:
    """Percentile-bootstrap CI for log(median(a) / median(b)); a, b are [(value, censored)].

    The two samples are independent (different formulas), so each is
    resampled separately. Replicates with an unidentified or non-positive
    median are counted and excluded.
    """
    def med(obs):
        m = censored_median([v for v, _ in obs], [c for _, c in obs])
        return m if m is not None and m > 0 else None

    ma, mb = med(a), med(b)
    if ma is None or mb is None:
        return {"status": "median_not_identified_or_nonpositive"}
    rng = random.Random(seed)
    ratios, failed = [], 0
    for _ in range(resamples):
        ra = med([a[rng.randrange(len(a))] for _ in a])
        rb = med([b[rng.randrange(len(b))] for _ in b])
        if ra is None or rb is None:
            failed += 1
        else:
            ratios.append(math.log(ra / rb))
    ratios.sort()
    alpha = 1 - confidence

    def pct(p):
        pos = (len(ratios) - 1) * p
        lo, hi = math.floor(pos), math.ceil(pos)
        return ratios[lo] if lo == hi else ratios[lo] * (hi - pos) + ratios[hi] * (pos - lo)

    return {"status": "ok", "median_a": ma, "median_b": mb, "log_ratio": math.log(ma / mb),
            "ci": (pct(alpha / 2), pct(1 - alpha / 2)) if ratios else None,
            "unidentified": failed, "resamples": resamples}


def analyze_scaling(rows, *, resamples: int = 2000, seed: int = 0) -> dict:
    """Phase 8 preregistered analysis over a raw experiment table (all outcomes)."""
    cells = summarize_cells(rows)
    strata = sorted({(c["family"], c["ratio"]) for c in cells})
    fits = []
    for family, ratio in strata:
        grouped = cells_from_rows(rows, family, ratio)
        if len(grouped) < 3:
            continue
        fit = bootstrap_scaling_fit(grouped, resamples=resamples, seed=seed)
        fits.append({"family": family, "ratio": ratio, **fit})
    comparisons = []
    ratios_with_both = {r for f, r in strata if f == "planted"} & {r for f, r in strata if f == "planted-balanced"}
    for ratio in sorted(ratios_with_both):
        bal = cells_from_rows(rows, "planted-balanced", ratio)
        nai = cells_from_rows(rows, "planted", ratio)
        for n in sorted(set(bal) & set(nai)):
            comparisons.append({"ratio": ratio, "variables": n,
                                **bootstrap_median_log_ratio(bal[n], nai[n], resamples=resamples,
                                                             seed=seed + n)})
    return {"cells": cells, "fits": fits, "balanced_vs_naive": comparisons}
