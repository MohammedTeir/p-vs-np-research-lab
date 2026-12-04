import itertools
import math
import random
from fractions import Fraction

import pytest

from pnp_lab.censored import (binomial_cdf, bootstrap_scaling_fit, cells_from_rows,
                              censored_median, median_ci, median_ci_ranks, summarize_cells)
from pnp_lab.generator import (balanced_planted_3_sat, generate_family, planted_k_sat,
                               random_k_sat)
from pnp_lab.verifier import verify_assignment


def test_censored_median_identification_rule():
    assert censored_median([1, 2, 3], [False, False, False]) == 2
    assert censored_median([1, 2, 9, 9], [False, False, True, True]) is None
    assert censored_median([1, 2, 3, 9], [False, False, False, True]) == 2.5
    assert censored_median([1, 2, 9], [False, False, True]) == 2
    assert censored_median([1, 9, 9], [False, True, True]) is None
    # Censored observations sort above observed ones regardless of input order.
    assert censored_median([9, 1, 2], [True, False, False]) == 2


def test_censored_value_below_observed_is_rejected():
    with pytest.raises(ValueError, match="not identified"):
        censored_median([5, 10], [True, False])


def test_binomial_cdf_and_ci_ranks():
    assert binomial_cdf(-1, 10) == 0.0 and binomial_cdf(10, 10) == 1.0
    assert math.isclose(binomial_cdf(1, 10), 11 / 1024)
    assert median_ci_ranks(5) is None            # n <= 5: no 95% interval exists
    l, u, cov = median_ci_ranks(10)
    assert (l, u) == (2, 9) and cov >= 0.95
    l, u, cov = median_ci_ranks(50)
    assert (l, u) == (18, 33) and cov >= 0.95


def test_order_statistic_coverage_is_exact_for_continuous_data():
    """Coverage of [X_(l), X_(u)] equals 1 - 2 P(B <= l-1); check by exact enumeration.

    For continuous i.i.d. data, the number of observations below the median is
    Bin(n, 1/2); enumerate all 2^n below/above patterns for n = 10.
    """
    n = 10
    l, u, cov = median_ci_ranks(n)
    hits = sum(1 for pattern in itertools.product((0, 1), repeat=n)
               if l <= sum(pattern) <= u - 1)   # X_(l) <= median < X_(u)
    assert Fraction(hits, 2 ** n) == Fraction(round(cov * 2 ** n), 2 ** n)


def test_median_ci_censored_endpoint_is_unbounded():
    values = list(range(1, 9)) + [100, 100]
    flags = [False] * 8 + [True, True]
    ci = median_ci(values, flags)
    assert ci["low"] == 2 and ci["high"] is None


def test_summarize_cells_counts_all_outcomes_and_rejects_propagations():
    rows = [{"family": "random", "ratio": "4.2600", "variables": 10, "status": s, "decisions": d}
            for s, d in (("SAT", 3), ("UNSAT", 5), ("UNKNOWN", 50), ("SAT", 4), ("UNSAT", 7))]
    (cell,) = summarize_cells(rows)
    assert (cell["instances"], cell["sat"], cell["unsat"], cell["censored"]) == (5, 2, 2, 1)
    assert cell["median"] == 5
    with pytest.raises(ValueError):
        summarize_cells(rows, metric="propagations")


def test_bootstrap_fit_recovers_exact_exponential_and_reports_holdout():
    cells = {n: [(2.0 ** (n / 10), False)] * 7 for n in (10, 20, 30, 40, 50)}
    fit = bootstrap_scaling_fit(cells, resamples=50, seed=1)
    assert math.isclose(fit["exp_rate"], math.log(2) / 10)
    assert fit["exp_rate_ci"][0] == pytest.approx(fit["exp_rate_ci"][1])
    assert abs(fit["exp_holdout_error_log"]) < 1e-9
    assert fit["power_rmse_log"] > fit["exp_rmse_log"]


def test_bootstrap_fit_counts_unidentified_replicates():
    rng = random.Random(3)
    cells = {n: [(float(rng.randint(1, 50)), False) for _ in range(5)] + [(100.0, True)] * 4
             for n in (10, 20, 30)}
    fit = bootstrap_scaling_fit(cells, resamples=200, seed=2)
    assert fit["fit_status"] == "descriptive_fit"
    assert 0 < fit["bootstrap_unidentified"] < 200


def test_bootstrap_fit_not_identified():
    cells = {n: [(1.0, False), (9.0, True), (9.0, True)] for n in (10, 20, 30)}
    assert bootstrap_scaling_fit(cells, resamples=10)["fit_status"].startswith("median_not")


def test_cells_from_rows_keeps_every_outcome():
    rows = [{"family": "random", "ratio": "5.0000", "variables": 20, "status": s, "decisions": 1}
            for s in ("SAT", "UNSAT", "UNKNOWN")]
    assert cells_from_rows(rows, "random", "5.0000")[20][2] == (1.0, True)


# --- Generators --------------------------------------------------------------

def test_balanced_generator_exact_acceptance_distribution():
    """Proposition B: accepted distribution of j = #agreeing literals has mean 3/2."""
    for q in (Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(1)):
        weights = {1: 3 * Fraction(1), 2: 3 * q, 3: 1 - q}
        total = sum(weights.values())
        assert sum(j * w for j, w in weights.items()) / total == Fraction(3, 2)


def test_naive_generator_exact_agreement_is_13_over_24():
    # Before repair J ~ Bin(3, 1/2); J = 0 is mapped to J = 1.
    dist = {1: Fraction(3, 8) + Fraction(1, 8), 2: Fraction(3, 8), 3: Fraction(1, 8)}
    assert sum(j * p for j, p in dist.items()) / 3 == Fraction(13, 24)


def test_balanced_generator_empirical_properties():
    agree = total = 0
    for seed in range(60):
        clauses, witness = balanced_planted_3_sat(40, 170, seed)
        assert len(clauses) == 170 and verify_assignment(clauses, witness)
        for clause in clauses:
            assert len({abs(l) for l in clause}) == 3
            for lit in clause:
                total += 1
                agree += (lit > 0) == witness[abs(lit) - 1]
    # 30 600 literals; |agree/total - 1/2| < 0.015 is > 5 standard deviations.
    assert abs(agree / total - 0.5) < 0.015
    naive = sum((l > 0) == w[abs(l) - 1]
                for s in range(60) for c, w in [planted_k_sat(40, 170, 3, s)] for cl in c for l in cl)
    assert abs(naive / total - 13 / 24) < 0.015


def test_balanced_generator_is_deterministic_and_validates():
    assert balanced_planted_3_sat(10, 30, 5) == balanced_planted_3_sat(10, 30, 5)
    for bad in ((2, 5, 0, 0.5), (10, -1, 0, 0.5), (10, 5, 0, 1.5)):
        with pytest.raises(ValueError):
            balanced_planted_3_sat(*bad[:3], q=bad[3])


def test_generate_family_dispatch_preserves_existing_families():
    assert generate_family("random", 20, 50, 3, 7) == random_k_sat(20, 50, 3, 7)
    assert generate_family("planted", 20, 50, 3, 7) == planted_k_sat(20, 50, 3, 7)[0]
    assert generate_family("planted-balanced", 20, 50, 3, 7) == balanced_planted_3_sat(20, 50, 7)[0]
    with pytest.raises(ValueError):
        generate_family("planted-balanced", 20, 50, 4, 7)
    with pytest.raises(ValueError):
        generate_family("nope", 20, 50, 3, 7)


def test_log_ratio_bootstrap_and_analyze_scaling_cli(monkeypatch, capsys, tmp_path):
    import json
    from pnp_lab.censored import analyze_scaling, bootstrap_median_log_ratio
    from pnp_lab.cli import main
    from pnp_lab.experimental import EXPERIMENT_FIELDS, run_experiment_matrix, write_experiment_csv

    r = bootstrap_median_log_ratio([(4.0, False)] * 6, [(2.0, False)] * 6, resamples=20)
    assert r["log_ratio"] == pytest.approx(math.log(2)) and r["ci"][0] == pytest.approx(math.log(2))

    rows = []
    for fam in ("planted", "planted-balanced"):
        rows += run_experiment_matrix([10, 14, 18], [4.26], seeds_per_group=6, base_seed=3,
                                      families=(fam,), max_decisions=500)
    report = analyze_scaling(rows, resamples=30)
    assert len(report["cells"]) == 6 and len(report["fits"]) == 2
    assert len(report["balanced_vs_naive"]) == 3

    raw = tmp_path / "raw.csv"
    write_experiment_csv(rows, raw, EXPERIMENT_FIELDS)
    out = tmp_path / "report.json"
    monkeypatch.setattr("sys.argv", ["pnp-lab", "scaling-analyze", "--input", str(raw),
                                     "--out", str(out), "--resamples", "20"])
    main()
    assert json.loads(out.read_text())["cells"]
