"""Phase 11: the Lean DPLL `pnpsolve`, whose certificate construction is machine-checked
(`lean/PnP/Construction.lean`), against the Python solver and both checkers."""
import subprocess
from pathlib import Path

import pytest

from pnp_lab.dimacs import write_dimacs
from pnp_lab.generator import pigeonhole_cnf, random_k_sat
from pnp_lab.resolution import verify_resolution_refutation
from pnp_lab.solver import solve
from pnp_lab.verifier import verify_assignment

ROOT = Path(__file__).resolve().parents[1]
PNPSOLVE = ROOT / "lean" / ".lake" / "build" / "bin" / "pnpsolve"
PNPCHECK = ROOT / "lean" / ".lake" / "build" / "bin" / "pnpcheck"

pytestmark = pytest.mark.skipif(not (PNPSOLVE.exists() and PNPCHECK.exists()),
                                reason="Lean executables not built (cd lean && lake build)")


def parse_steps(text):
    out = []
    for line in text.splitlines():
        w = line.split()
        if not w:
            continue
        if w[0] == "i":
            out.append({"kind": "input", "clause": int(w[1])})
        else:
            out.append({"kind": "resolve", "left": int(w[1]), "right": int(w[2]),
                        "pivot": int(w[3])})
    return out


def run_pnpsolve(clauses, n, tmp_path):
    cnf, proof = tmp_path / "f.cnf", tmp_path / "p.steps"
    write_dimacs(clauses, n, cnf)
    done = subprocess.run([str(PNPSOLVE), str(cnf), str(proof)], capture_output=True, text=True)
    status = {10: "SAT", 20: "UNSAT", 0: "UNKNOWN"}[done.returncode]
    return status, done.stdout, cnf, proof


CASES = [(f"php{p}", *pigeonhole_cnf(p)) for p in range(2, 7)] + [
    (f"rand{n}-{s}", random_k_sat(n, round(4.3 * n), 3, seed=s), n)
    for n in (5, 10, 20, 30, 40) for s in range(8)]


@pytest.mark.parametrize("name, clauses, n", CASES, ids=[c[0] for c in CASES])
def test_pnpsolve_agrees_and_certifies(name, clauses, n, tmp_path):
    status, stdout, cnf, proof = run_pnpsolve(clauses, n, tmp_path)
    assert status == solve(clauses, n).status
    if status == "SAT":
        values = [int(x) for line in stdout.splitlines() if line.startswith("v ")
                  for x in line.split()[1:] if x != "0"]
        assignment = [False] * n
        for v in values:
            if abs(v) <= n:
                assignment[abs(v) - 1] = v > 0
        assert verify_assignment(clauses, assignment)
    else:
        assert verify_resolution_refutation(clauses, n, parse_steps(proof.read_text()))
        checked = subprocess.run([str(PNPCHECK), str(cnf), str(proof)],
                                 capture_output=True, text=True)
        assert checked.returncode == 0 and "ACCEPT" in checked.stdout


@pytest.mark.parametrize("clauses, n, expected", [
    ([[]], 1, "UNSAT"),              # empty clause: a conflict leaf at the root
    ([], 1, "SAT"),                  # no clauses
    ([[1, -1]], 1, "SAT"),           # tautology only
    ([[1], [-1]], 1, "UNSAT"),
    ([[1, 1], [-1, -1]], 1, "UNSAT"),  # duplicate literals
    ([[1, 2, 3]], 3, "SAT"),
])
def test_edge_cases(clauses, n, expected, tmp_path):
    status, _, cnf, proof = run_pnpsolve(clauses, n, tmp_path)
    assert status == expected
    if status == "UNSAT":
        assert subprocess.run([str(PNPCHECK), str(cnf), str(proof)]).returncode == 0


def test_parse_error_and_usage(tmp_path):
    bad = tmp_path / "bad.cnf"
    bad.write_text("p cnf 1 1\n1 x 0\n")
    assert subprocess.run([str(PNPSOLVE), str(bad), str(tmp_path / "p")]).returncode == 2
    assert subprocess.run([str(PNPSOLVE)], capture_output=True).returncode == 2
