import math

import pytest

from pnp_lab.dag_analysis import analyze, paired_rows


def _row(seed, n, status, lines, sha="h"):
    return {"seed": str(seed), "formula_sha256": sha + str(seed), "variables": str(n),
            "status": status, "certificate_lines": str(lines)}


def test_exact_exponential_recovers_rates():
    dpll, cdcl = [], []
    seed = 0
    for n in (10, 20, 30, 40):
        for _ in range(5):
            seed += 1
            dpll.append(_row(seed, n, "UNSAT", round(100 * math.exp(0.2 * n))))
            cdcl.append(_row(seed, n, "UNSAT", round(100 * math.exp(0.1 * n))))
    result = analyze(paired_rows(dpll, cdcl), resamples=200)
    assert abs(result["growth"]["dpll_rate"] - 0.2) < 1e-3
    assert abs(result["growth"]["cdcl_rate"] - 0.1) < 1e-3
    assert result["per_n"][-1]["median_log_ratio"] == pytest.approx(0.1 * 40, abs=1e-3)


def test_status_disagreement_is_an_error():
    with pytest.raises(ValueError):
        paired_rows([_row(1, 10, "UNSAT", 5)], [_row(1, 10, "SAT", "")])


def test_sat_rows_are_skipped():
    pairs = paired_rows([_row(1, 10, "SAT", ""), _row(2, 10, "UNSAT", 9)],
                        [_row(1, 10, "SAT", ""), _row(2, 10, "UNSAT", 3)])
    assert pairs == {10: [(9, 3)]}
