import hashlib
from pathlib import Path

import pytest

from pnp_lab.benchmark import run_benchmarks
from pnp_lab.certified import solve_with_certificate
from pnp_lab.cpp_certificates import canonical_sha256, matrix_tasks, proof_shape
from pnp_lab.generator import generate_family, pigeonhole_cnf

BINARY = Path(__file__).resolve().parents[1] / "build" / "pnp_cpp"


def test_canonical_hash_matches_benchmark_hash():
    row = run_benchmarks([30], ratio=4.26, k=3, seed=77, family="random", repeats=1)[0]
    clauses = generate_family("random", 30, round(30 * 4.26), 3, 77)
    assert canonical_sha256(clauses, 30) == row["formula_sha256"]


def test_seed_schedule_matches_experiment_matrix():
    tasks = list(matrix_tasks("b", None, ["random", "planted"], [20, 30], [4.26], 2, 100, 3, 9))
    seeds = [t[7] for t in tasks]
    assert seeds[0] == 101 and seeds[1] == 102
    assert seeds[2] == 100 + 1_000_003 + 1
    assert seeds[4] == 100 + 10_000_019 + 1


def test_proof_shape_on_python_certificate():
    clauses, n = pigeonhole_cnf(4)
    result = solve_with_certificate(clauses, n)
    lines, width = proof_shape(clauses, result.proof)
    assert lines == result.proof_stats["resolution_lines"]
    assert width == result.proof_stats["max_width"]


@pytest.mark.skipif(not BINARY.exists(), reason="C++ solver not built")
def test_cpp_certificates_end_to_end():
    from pnp_lab.cpp_certificates import fuzz, run_instance
    summary = fuzz(BINARY, 200, seed=5)
    assert summary["unsat"] > 50 and summary["sat"] > 20
    row = run_instance((BINARY, None, "random", 40, 5.0, 3, 1, 4242, 100000))
    assert row["status"] in ("SAT", "UNSAT")
    if row["status"] == "UNSAT":
        assert row["certificate_python"] is True
        assert row["certificate_lines"] <= row["size_bound"]


def test_steps_text_from_json_matches_steps_text():
    import json
    from pnp_lab.cpp_certificates import steps_text_from_json
    from pnp_lab.lean_bridge import steps_text
    clauses, n = pigeonhole_cnf(4)
    proof = solve_with_certificate(clauses, n).proof
    text = json.dumps({"steps": proof}, separators=(",", ":"), sort_keys=True)
    assert steps_text_from_json(text) == steps_text(proof)
    for bad in (text[:-1], text.replace('"kind":"input"', '"kind":"inputx"', 1),
                text.replace(",", ",,", 1), '{"steps":[]}x'):
        with pytest.raises(ValueError):
            steps_text_from_json(bad)
