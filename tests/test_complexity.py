import math

import pytest

from pnp_lab.complexity import (
    fit_log_log_scaling,
    fit_log_linear_scaling,
    formula_structure,
    summarize_scaling_rows,
)


def test_formula_structure_counts_literals_widths_and_polarity():
    result = formula_structure([(1, -2, 2), (3,), ()], 4)
    assert result["variables"] == 4
    assert result["clauses"] == 3
    assert result["literal_occurrences"] == 4
    assert result["distinct_variables"] == 3
    assert result["max_clause_width"] == 3
    assert result["clause_width_histogram"] == {0: 1, 1: 1, 3: 1}
    assert result["empty_clauses"] == 1
    assert result["unit_clauses"] == 1
    assert result["positive_literal_occurrences"] == 3
    assert result["negative_literal_occurrences"] == 1
    assert result["polarity_imbalance"] == 0.5
    assert result["primal_graph_edges"] == 1
    assert result["variable_occurrence_histogram"] == {0: 1, 1: 2, 2: 1}
    assert math.isclose(result["primal_graph_density"], 1 / 6)


def test_formula_structure_repeated_literals_count_as_occurrences_but_not_graph_vertices():
    result = formula_structure([(1, 1, -1, 2)], 2)
    assert result["literal_occurrences"] == 4
    assert result["mean_variable_occurrences"] == 2
    assert result["primal_graph_edges"] == 1
    assert result["primal_graph_density"] == 1.0


def test_formula_structure_empty_and_unused_variables():
    result = formula_structure([], 3)
    assert result["clauses"] == 0
    assert result["literal_occurrences"] == 0
    assert result["distinct_variables"] == 0
    assert result["mean_variable_occurrences"] == 0
    assert result["primal_graph_density"] == 0
    assert result["polarity_imbalance"] == 0


@pytest.mark.parametrize(
    "clauses,n_vars",
    [([(0,)], 1), ([(2,)], 1), ([(1.5,)], 1), ([(True,)], 1), ([], True)],
)
def test_formula_structure_rejects_invalid_input(clauses, n_vars):
    with pytest.raises(ValueError):
        formula_structure(clauses, n_vars)


def test_log_log_fit_recovers_polynomial_exponent():
    result = fit_log_log_scaling([10, 20, 40, 80], [100, 400, 1600, 6400])
    assert math.isclose(result["slope"], 2.0, rel_tol=1e-12)
    assert math.isclose(result["r_squared"], 1.0, abs_tol=1e-12)
    assert result["points"] == 4


def test_log_log_fit_recovers_exponential_curve_shape_as_empirical_slope():
    sizes = [10, 20, 40, 80]
    result = fit_log_log_scaling(sizes, [2**n for n in sizes])
    assert result["slope"] > 10
    assert result["points"] == 4
    exponential = fit_log_linear_scaling(sizes, [2**n for n in sizes])
    assert math.isclose(exponential["rate"], math.log(2), rel_tol=1e-12)
    assert math.isclose(exponential["r_squared"], 1.0, abs_tol=1e-12)


@pytest.mark.parametrize(
    "xs,ys",
    [([1, 2], [1, 2]), ([1, 1, 1], [1, 2, 3]), ([1, 2, 3], [1, 0, 3])],
)
def test_log_log_fit_rejects_insufficient_or_nonpositive_inputs(xs, ys):
    with pytest.raises(ValueError):
        fit_log_log_scaling(xs, ys)


def test_scaling_summary_keeps_unknown_out_of_completed_work_statistics():
    rows = [
        {"family": "random", "ratio": 4.0, "status": "SAT", "variables": 20,
         "decisions": 4},
        {"family": "random", "ratio": 4.0, "status": "SAT", "variables": 20,
         "decisions": 6},
        {"family": "random", "ratio": 4.0, "status": "UNKNOWN", "variables": 20,
         "decisions": 2000},
    ]
    summaries = summarize_scaling_rows(rows)
    sat = next(row for row in summaries if row["status"] == "SAT")
    unknown = next(row for row in summaries if row["status"] == "UNKNOWN")
    assert sat["instances"] == 2
    assert sat["completed_instances"] == 2
    assert sat["median_decisions"] == 5
    assert unknown["instances"] == 1
    assert unknown["completed_instances"] == 0
    assert unknown["median_decisions"] is None
    assert unknown["unknown_excluded"] is True


def test_fit_scaling_summaries_separates_outcomes_and_censors_unknown():
    from pnp_lab.complexity import fit_scaling_summaries

    summaries = [
        {"family": "random", "ratio": "4.0", "status": "SAT",
         "variables": n, "median_decisions": value}
        for n, value in [(20, 4), (40, 16), (80, 64)]
    ]
    summaries.append({"family": "random", "ratio": "4.0", "status": "UNKNOWN",
                      "variables": 80, "median_decisions": None})
    fits = fit_scaling_summaries(summaries)
    sat = next(row for row in fits if row["status"] == "SAT")
    unknown = next(row for row in fits if row["status"] == "UNKNOWN")
    assert sat["fit_status"] == "descriptive_fit"
    assert math.isclose(sat["slope"], 2.0, rel_tol=1e-12)
    assert sat["points"] == 3
    assert sat["exponential_rate"] is not None
    assert unknown["fit_status"] == "excluded_censored_unknown"
    assert unknown["slope"] is None


def test_analyze_experiment_rows_rebuilds_and_verifies_formula_hash():
    import hashlib
    from pnp_lab.complexity import analyze_experiment_rows
    from pnp_lab.generator import random_k_sat

    clauses = random_k_sat(4, 8, 3, 77)
    canonical = ("p cnf 4 8\n"
        + "".join(" ".join(map(str, clause)) + " 0\n" for clause in clauses))
    row = {"family": "random", "variables": "4", "clauses": "8",
        "ratio": "2.0", "k": "3", "seed": "77",
        "formula_sha256": hashlib.sha256(canonical.encode("ascii")).hexdigest(),
        "status": "SAT", "decisions": "2", "propagations": "3",
        "model_verified": "True"}
    structural, summaries, fits = analyze_experiment_rows([row])
    assert structural[0]["literal_occurrences"] == 24
    assert summaries
    assert fits


def test_analyze_experiment_rows_rejects_formula_hash_mismatch():
    from pnp_lab.complexity import analyze_experiment_rows

    row = {"family": "random", "variables": "4", "clauses": "8",
        "ratio": "2.0", "k": "3", "seed": "77",
        "formula_sha256": "bad-hash", "status": "SAT",
        "decisions": "2", "propagations": "3", "model_verified": "True"}
    with pytest.raises(ValueError, match="formula hash mismatch"):
        analyze_experiment_rows([row])



def test_analyze_experiment_rows_rejects_unverified_sat_model():
    import hashlib
    from pnp_lab.complexity import analyze_experiment_rows
    from pnp_lab.generator import random_k_sat

    clauses = random_k_sat(4, 8, 3, 77)
    canonical = ("p cnf 4 8\n"
        + "".join(" ".join(map(str, clause)) + " 0\n" for clause in clauses))
    row = {"family": "random", "variables": "4", "clauses": "8",
        "ratio": "2.0", "k": "3", "seed": "77",
        "formula_sha256": hashlib.sha256(canonical.encode("ascii")).hexdigest(),
        "status": "SAT", "decisions": "2", "propagations": "3",
        "model_verified": "False"}
    with pytest.raises(ValueError, match="not independently verified"):
        analyze_experiment_rows([row])



@pytest.mark.parametrize(
    "xs,ys",
    [([1, 2], [1, 2]), ([1, 1, 1], [1, 2, 3]), ([1, 2, 3], [1, 0, 3])],
)
def test_log_linear_fit_rejects_insufficient_or_nonpositive_inputs(xs, ys):
    with pytest.raises(ValueError):
        fit_log_linear_scaling(xs, ys)
