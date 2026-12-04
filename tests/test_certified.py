import csv
import json
import random

import pytest

from pnp_lab import certified
from pnp_lab.certified import certify_experiment_rows, solve_with_certificate
from pnp_lab.experimental import run_experiment_matrix
from pnp_lab.generator import pigeonhole_cnf
from pnp_lab.resolution import verify_resolution_refutation
from pnp_lab.solver import solve


def _random_formula(rng):
    n = rng.randint(1, 8)
    clauses = []
    for _ in range(rng.randint(0, 30)):
        width = 0 if rng.random() < 0.03 else rng.randint(1, 4)
        clauses.append(tuple(rng.choice((1, -1)) * rng.randint(1, n) for _ in range(width)))
    return clauses, n


@pytest.mark.parametrize("seed", range(4))
def test_same_search_as_solver_and_every_unsat_certificate_verifies(seed):
    rng = random.Random(7000 + seed)
    unsat = 0
    for _ in range(500):
        clauses, n = _random_formula(rng)
        budget = rng.choice((None, None, 0, 1, 3))
        a = solve(clauses, n, max_decisions=budget)
        b = solve_with_certificate(clauses, n, max_decisions=budget)
        assert (a.status, a.assignment, a.decisions, a.propagations) == \
               (b.status, b.assignment, b.decisions, b.propagations)
        if b.status == "UNSAT":
            unsat += 1
            assert verify_resolution_refutation(clauses, n, b.proof)
            # Size proposition: resolution lines <= propagations + decisions.
            assert b.proof_stats["resolution_lines"] <= b.propagations + b.decisions
            assert b.proof_stats["input_lines"] <= len(clauses)
        else:
            assert b.proof is None
    assert unsat > 100


def test_pure_literal_needs_no_resolution_step():
    # a (var 1) is pure at the root and is assigned without a reason; the
    # refutation must come from the x/c core alone and never mention a.
    clauses = [(1, 2), (3, 4), (3, -4), (-3, 4), (-3, -4)]
    result = solve_with_certificate(clauses, 4)
    assert result.status == "UNSAT"
    assert verify_resolution_refutation(clauses, 4, result.proof)
    used_inputs = {s["clause"] for s in result.proof if s["kind"] == "input"}
    assert 0 not in used_inputs
    assert all(s.get("pivot") not in (1, 2) for s in result.proof)


def test_pure_literals_occur_in_certified_unsat_runs(monkeypatch):
    """Guard against the pure-literal path being untested."""
    seen = {"pure_in_unsat": 0}
    original = certified._propagate

    def spy(formula, base, stats):
        assignment, trail, conflict = original(formula, base, stats)
        spy.pure += sum(1 for _, reason in trail if reason == certified._PURE)
        return assignment, trail, conflict

    monkeypatch.setattr(certified, "_propagate", spy)
    from pnp_lab.generator import random_k_sat

    for seed in range(300):
        clauses, n = random_k_sat(12, 60, 3, seed), 12
        spy.pure = 0
        result = solve_with_certificate(clauses, n)
        if result.status == "UNSAT" and spy.pure:
            seen["pure_in_unsat"] += 1
            assert verify_resolution_refutation(clauses, n, result.proof)
    assert seen["pure_in_unsat"] > 10


@pytest.mark.parametrize("pigeons", range(2, 7))
def test_pigeonhole_certificates_verify_and_are_deterministic(pigeons):
    clauses, n = pigeonhole_cnf(pigeons, pigeons - 1)
    first = solve_with_certificate(clauses, n)
    second = solve_with_certificate(clauses, n)
    assert first.status == "UNSAT"
    assert verify_resolution_refutation(clauses, n, first.proof)
    assert first.proof == second.proof


def test_edge_cases():
    assert solve_with_certificate([()], 0).proof == [{"kind": "input", "clause": 0}]
    assert solve_with_certificate([], 0).status == "SAT"
    assert solve_with_certificate([(1,), (-1,)], 1).proof[-1]["kind"] == "resolve"
    with pytest.raises(ValueError):
        solve_with_certificate([(2,)], 1)
    with pytest.raises(ValueError):
        solve_with_certificate([(1,)], 1, max_decisions=-1)


def test_certify_experiment_rows_matches_recorded_search(tmp_path):
    rows = run_experiment_matrix([12, 16], [5.0], seeds_per_group=4, base_seed=5,
                                 families=("random",), max_decisions=2000)
    unsat_rows = [r for r in rows if r["status"] == "UNSAT"]
    assert unsat_rows
    out = certify_experiment_rows(rows, 2000, certificate_dir=tmp_path)
    assert len(out) == len(unsat_rows)
    assert all(r["certificate_verified"] and r["search_matches"] for r in out)
    assert len(list(tmp_path.glob("*.json"))) == len(out)

    tampered = [dict(unsat_rows[0], formula_sha256="0" * 64)]
    with pytest.raises(ValueError, match="hash mismatch"):
        certify_experiment_rows(tampered, 2000)


def test_cli_solve_certificate_round_trip(monkeypatch, capsys, tmp_path):
    from pnp_lab.cli import main
    from pnp_lab.dimacs import write_dimacs

    clauses, n = pigeonhole_cnf(4, 3)
    formula, proof = tmp_path / "php.cnf", tmp_path / "php.json"
    write_dimacs(clauses, n, formula)
    monkeypatch.setattr("sys.argv", ["pnp-lab", "solve", str(formula), "--certificate", str(proof)])
    main()
    assert "Certificate:" in capsys.readouterr().out
    monkeypatch.setattr("sys.argv", ["pnp-lab", "verify-resolution", str(formula), "--proof", str(proof)])
    main()
    assert "UNSAT: valid resolution refutation certificate" in capsys.readouterr().out

    sat_formula, sat_proof = tmp_path / "sat.cnf", tmp_path / "sat.json"
    write_dimacs([(1, 2)], 2, sat_formula)
    monkeypatch.setattr("sys.argv", ["pnp-lab", "solve", str(sat_formula), "--certificate", str(sat_proof)])
    main()
    assert not sat_proof.exists()


def test_cli_certify_experiments(monkeypatch, capsys, tmp_path):
    from pnp_lab.cli import main
    from pnp_lab.experimental import EXPERIMENT_FIELDS, write_experiment_csv

    rows = run_experiment_matrix([14], [5.0], seeds_per_group=3, base_seed=11,
                                 families=("random",), max_decisions=2000)
    raw, out = tmp_path / "raw.csv", tmp_path / "cert.csv"
    write_experiment_csv(rows, raw, EXPERIMENT_FIELDS)
    monkeypatch.setattr("sys.argv", ["pnp-lab", "certify-experiments", "--input", str(raw),
                                     "--max-decisions", "2000", "--out", str(out)])
    main()
    text = capsys.readouterr().out
    n_unsat = sum(r["status"] == "UNSAT" for r in rows)
    assert f"Certificates verified: {n_unsat}" in text
    assert len(list(csv.DictReader(out.open()))) == n_unsat
