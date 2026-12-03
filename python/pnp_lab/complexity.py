"""Deterministic formula-structure and empirical scaling analysis helpers.

These helpers describe finite observations. A fitted log-log slope is not a
proof of an asymptotic complexity class or lower bound.
"""
from __future__ import annotations

import math
from collections import Counter
from itertools import combinations
from statistics import mean, median


def formula_structure(clauses, n_vars: int) -> dict:
    """Return deterministic structural metrics for a CNF formula.

    Literal occurrences count repetitions. The primal graph has one vertex
    per declared variable, including unused variables, and an edge between
    distinct variables that co-occur in any clause.
    """
    if isinstance(n_vars, bool) or not isinstance(n_vars, int) or n_vars < 0:
        raise ValueError("n_vars must be a non-negative integer")

    normalized = []
    for clause in clauses:
        row = tuple(clause)
        if any(isinstance(lit, bool) or not isinstance(lit, int) for lit in row):
            raise ValueError("literals must be integers")
        if any(lit == 0 or abs(lit) > n_vars for lit in row):
            raise ValueError("literal outside declared variable range")
        normalized.append(row)

    widths = [len(row) for row in normalized]
    width_histogram = Counter(widths)
    occurrences = [0] * (n_vars + 1)
    positive = negative = 0
    edges = set()
    for row in normalized:
        variables = sorted({abs(lit) for lit in row})
        for lit in row:
            variable = abs(lit)
            occurrences[variable] += 1
            if lit > 0:
                positive += 1
            else:
                negative += 1
        edges.update(combinations(variables, 2))

    literal_occurrences = positive + negative
    possible_edges = n_vars * (n_vars - 1) // 2
    degrees = occurrences[1:]
    return {
        "variables": n_vars,
        "clauses": len(normalized),
        "literal_occurrences": literal_occurrences,
        "distinct_variables": sum(value > 0 for value in degrees),
        "max_clause_width": max(widths, default=0),
        "mean_clause_width": mean(widths) if widths else 0.0,
        "empty_clauses": width_histogram.get(0, 0),
        "unit_clauses": width_histogram.get(1, 0),
        "binary_clauses": width_histogram.get(2, 0),
        "clause_width_histogram": dict(sorted(width_histogram.items())),
        "positive_literal_occurrences": positive,
        "negative_literal_occurrences": negative,
        "polarity_imbalance": (
            abs(positive - negative) / literal_occurrences
            if literal_occurrences else 0.0
        ),
        "mean_variable_occurrences": mean(degrees) if degrees else 0.0,
        "max_variable_occurrences": max(degrees, default=0),
        "variable_occurrence_histogram": dict(sorted(Counter(degrees).items())),
        "primal_graph_edges": len(edges),
        "primal_graph_density": (
            len(edges) / possible_edges if possible_edges else 0.0
        ),
    }


def fit_log_log_scaling(x_values, y_values) -> dict:
    """Fit log(y) = intercept + slope*log(x) by ordinary least squares.

    Requires at least three finite, positive paired observations. Inputs
    should already be matched aggregates from a single experimental stratum.
    """
    xs = [float(value) for value in x_values]
    ys = [float(value) for value in y_values]
    if len(xs) != len(ys):
        raise ValueError("x_values and y_values must have equal lengths")
    if len(xs) < 3:
        raise ValueError("at least three observations are required")
    if any(not math.isfinite(value) or value <= 0 for value in xs + ys):
        raise ValueError("log-log inputs must be finite and positive")
    if len(set(xs)) < 3:
        raise ValueError("at least three distinct x values are required")

    log_x = [math.log(value) for value in xs]
    log_y = [math.log(value) for value in ys]
    x_bar, y_bar = mean(log_x), mean(log_y)
    denominator = sum((value - x_bar) ** 2 for value in log_x)
    slope = sum(
        (x - x_bar) * (y - y_bar) for x, y in zip(log_x, log_y)
    ) / denominator
    intercept = y_bar - slope * x_bar
    predicted = [intercept + slope * value for value in log_x]
    residuals = [actual - estimate for actual, estimate in zip(log_y, predicted)]
    total = sum((value - y_bar) ** 2 for value in log_y)
    residual_sum = sum(value ** 2 for value in residuals)
    r_squared = 1.0 if total == 0 and residual_sum == 0 else (
        0.0 if total == 0 else 1.0 - residual_sum / total
    )

    return {
        "slope": slope,
        "intercept": intercept,
        "r_squared": r_squared,
        "points": len(xs),
        "residuals_log_space": residuals,
    }



def fit_log_linear_scaling(x_values, y_values) -> dict:
    """Fit log(y) = intercept + rate*x, a descriptive exponential-growth model."""
    xs = [float(value) for value in x_values]
    ys = [float(value) for value in y_values]
    if len(xs) != len(ys):
        raise ValueError("x_values and y_values must have equal lengths")
    if len(xs) < 3:
        raise ValueError("at least three observations are required")
    if any(not math.isfinite(value) or value <= 0 for value in xs + ys):
        raise ValueError("log-linear inputs must be finite and positive")
    if len(set(xs)) < 3:
        raise ValueError("at least three distinct x values are required")

    log_y = [math.log(value) for value in ys]
    x_bar, y_bar = mean(xs), mean(log_y)
    denominator = sum((value - x_bar) ** 2 for value in xs)
    rate = sum((x - x_bar) * (y - y_bar) for x, y in zip(xs, log_y)) / denominator
    intercept = y_bar - rate * x_bar
    predicted = [intercept + rate * value for value in xs]
    residuals = [actual - estimate for actual, estimate in zip(log_y, predicted)]
    total = sum((value - y_bar) ** 2 for value in log_y)
    residual_sum = sum(value ** 2 for value in residuals)
    r_squared = 1.0 if total == 0 and residual_sum == 0 else (
        0.0 if total == 0 else 1.0 - residual_sum / total
    )
    return {
        "rate": rate,
        "intercept": intercept,
        "r_squared": r_squared,
        "points": len(xs),
        "residuals_log_space": residuals,
    }

def summarize_scaling_rows(rows, metric: str = "decisions") -> list[dict]:
    """Summarize positive completed-solve work by family/ratio/status/size.

    UNKNOWN observations remain visible in counts but are excluded from
    completed-solve medians and fits. This function returns cell summaries;
    callers can fit across at least three sizes within a single stratum.
    """
    if metric not in {"decisions", "propagations"}:
        raise ValueError("metric must be 'decisions' or 'propagations'")

    groups = {}
    for row in rows:
        key = (
            row["family"], str(row["ratio"]), row["status"],
            int(row["variables"]),
        )
        group = groups.setdefault(key, {"values": [], "instances": 0})
        group["instances"] += 1
        if row["status"] in {"SAT", "UNSAT"}:
            value = float(row[metric])
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{metric} must be finite and non-negative")
            group["values"].append(value)

    summaries = []
    for (family, ratio, status, variables), group in sorted(groups.items()):
        values = group["values"]
        summaries.append({
            "family": family,
            "ratio": ratio,
            "status": status,
            "variables": variables,
            "instances": group["instances"],
            "completed_instances": len(values),
            "unknown_excluded": status == "UNKNOWN",
            "median_" + metric: median(values) if values else None,
        })
    return summaries


def fit_scaling_summaries(summaries, metric: str = "decisions") -> list[dict]:
    """Fit log-log curves within family/ratio/status strata; UNKNOWN is censored."""
    if metric not in {"decisions", "propagations"}:
        raise ValueError("metric must be 'decisions' or 'propagations'")
    groups = {}
    for row in summaries:
        key = (row["family"], str(row["ratio"]), row["status"])
        groups.setdefault(key, []).append(row)
    results = []
    for (family, ratio, status), group in sorted(groups.items()):
        base = {"family": family, "ratio": ratio, "status": status, "metric": metric}
        if status == "UNKNOWN":
            results.append({**base, "fit_status": "excluded_censored_unknown",
                "points": 0, "slope": None, "intercept": None,
                "r_squared": None, "rmse_log_space": None,
                "exponential_rate": None, "exponential_intercept": None,
                "exponential_r_squared": None, "exponential_rmse_log_space": None})
            continue
        pairs = sorted((int(row["variables"]), float(row["median_" + metric]))
            for row in group if row["median_" + metric] is not None
            and float(row["median_" + metric]) > 0)
        if len({x for x, _ in pairs}) < 3:
            results.append({**base, "fit_status": "insufficient_positive_sizes",
                "points": len(pairs), "slope": None, "intercept": None,
                "r_squared": None, "rmse_log_space": None,
                "exponential_rate": None, "exponential_intercept": None,
                "exponential_r_squared": None, "exponential_rmse_log_space": None})
            continue
        xs, ys = [x for x, _ in pairs], [y for _, y in pairs]
        power = fit_log_log_scaling(xs, ys)
        exponential = fit_log_linear_scaling(xs, ys)
        power_residuals = power["residuals_log_space"]
        exp_residuals = exponential["residuals_log_space"]
        results.append({**base, "fit_status": "descriptive_fit",
            "points": power["points"], "sizes": ",".join(str(x) for x in xs),
            "slope": power["slope"], "intercept": power["intercept"],
            "r_squared": power["r_squared"],
            "rmse_log_space": math.sqrt(mean(value * value for value in power_residuals)),
            "exponential_rate": exponential["rate"],
            "exponential_intercept": exponential["intercept"],
            "exponential_r_squared": exponential["r_squared"],
            "exponential_rmse_log_space": math.sqrt(mean(value * value for value in exp_residuals))})
    return results


def analyze_experiment_rows(rows: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """Rebuild Phase 4/5 formulas, verify their hashes, and derive analysis tables."""
    import hashlib
    import json
    from .generator import planted_k_sat, random_k_sat

    structural_rows, normalized_rows = [], []
    structure_fields = (
        "literal_occurrences", "distinct_variables", "max_clause_width",
        "mean_clause_width", "empty_clauses", "unit_clauses", "binary_clauses",
        "clause_width_histogram", "positive_literal_occurrences",
        "negative_literal_occurrences", "polarity_imbalance",
        "mean_variable_occurrences", "max_variable_occurrences",
        "variable_occurrence_histogram", "primal_graph_edges", "primal_graph_density",
    )
    for source in rows:
        family, n_vars = str(source["family"]), int(source["variables"])
        n_clauses, k, seed = int(source["clauses"]), int(source["k"]), int(source["seed"])
        if family == "random":
            clauses = random_k_sat(n_vars, n_clauses, k, seed)
        elif family == "planted":
            clauses, _ = planted_k_sat(n_vars, n_clauses, k, seed)
        else:
            raise ValueError(f"unsupported formula family: {family}")
        canonical = (f"p cnf {n_vars} {len(clauses)}\n"
            + "".join(" ".join(map(str, clause)) + " 0\n" for clause in clauses))
        actual_hash = hashlib.sha256(canonical.encode("ascii")).hexdigest()
        expected_hash = str(source["formula_sha256"])
        if actual_hash != expected_hash:
            raise ValueError(f"formula hash mismatch for family={family}, seed={seed}: "
                f"expected {expected_hash}, rebuilt {actual_hash}")
        if str(source.get("status", "")).upper() == "SAT":
            verified = str(source.get("model_verified", "")).strip().lower()
            if verified not in {"true", "1", "yes"}:
                raise ValueError(f"SAT model was not independently verified for seed={seed}")
        features = formula_structure(clauses, n_vars)
        enriched = dict(source)
        for field in structure_fields:
            value = features[field]
            enriched[field] = json.dumps(value, sort_keys=True) if field == "clause_width_histogram" else value
        structural_rows.append(enriched)
        normalized = dict(source)
        normalized.update({"variables": n_vars, "ratio": str(source["ratio"]),
            "decisions": int(source["decisions"]), "propagations": int(source["propagations"])})
        normalized_rows.append(normalized)

    decisions = summarize_scaling_rows(normalized_rows, "decisions")
    propagations = summarize_scaling_rows(normalized_rows, "propagations")
    return (structural_rows, decisions + propagations,
        fit_scaling_summaries(decisions, "decisions")
        + fit_scaling_summaries(propagations, "propagations"))
