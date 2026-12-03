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
