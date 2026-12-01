"""Cross-check the C++ CLI against the Python reference solver."""
import argparse
import random
import subprocess
import sys
import tempfile
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--solver", required=True)
parser.add_argument("--python-root", required=True)
args = parser.parse_args()
sys.path.insert(0, args.python_root)

from pnp_lab.solver import solve as solve_python
from pnp_lab.verifier import verify_assignment


def dimacs_text(clauses, n_vars):
    lines = [f"p cnf {n_vars} {len(clauses)}"]
    lines.extend((" ".join(map(str, clause)) + " " if clause else "") + "0"
                 for clause in clauses)
    return "\n".join(lines) + "\n"


def run_cpp(clauses, n_vars, directory, index):
    path = Path(directory) / f"cross_language_{index}.cnf"
    path.write_text(dimacs_text(clauses, n_vars), encoding="ascii")
    completed = subprocess.run(
        [args.solver, "solve", "--in", str(path)],
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode == 10:
        status = "SAT"
    elif completed.returncode == 20:
        status = "UNSAT"
    elif completed.returncode == 0:
        status = "UNKNOWN"
    else:
        raise AssertionError(
            f"C++ CLI failed for case {index}: exit={completed.returncode}\n"
            f"stdout={completed.stdout}\nstderr={completed.stderr}"
        )

    assignment = None
    if status == "SAT":
        model_line = next(
            (line for line in completed.stdout.splitlines()
             if line.startswith("v")),
            None,
        )
        if model_line is None:
            raise AssertionError(f"C++ SAT result omitted model for case {index}")
        literals = [int(token) for token in model_line.split()[1:] if token != "0"]
        values = [False] * n_vars
        for literal in literals:
            if literal == 0 or abs(literal) > n_vars:
                raise AssertionError(f"invalid C++ model literal {literal}")
            values[abs(literal) - 1] = literal > 0
        assignment = tuple(values)
        if not verify_assignment(clauses, assignment):
            raise AssertionError(f"C++ returned invalid SAT model for case {index}")
    return status, assignment


cases = [
    ([], 0),
    ([], 3),
    ([[]], 0),
    ([(1,), (-1,)], 1),
    ([(1, 1), (-1, -1)], 1),
    ([(1, -1)], 1),
    ([(1, 2), (-1, 2), (1, -2)], 2),
    ([(1, 2), (-1, 2), (1, -2), (-1, -2)], 2),
]

rng = random.Random(20261201)
for _ in range(200):
    variables = rng.randint(1, 6)
    clauses = []
    for _ in range(rng.randint(0, 20)):
        width = rng.randint(0, min(5, variables * 2))
        clause = [
            rng.choice((-1, 1)) * rng.randint(1, variables)
            for _ in range(width)
        ]
        clauses.append(tuple(clause))
    cases.append((clauses, variables))

with tempfile.TemporaryDirectory(prefix="pnp-cross-language-") as temp_dir:
    for index, (clauses, n_vars) in enumerate(cases):
        py_result = solve_python(clauses, n_vars)
        cpp_status, cpp_assignment = run_cpp(
            clauses, n_vars, temp_dir, index
        )
        if py_result.status != cpp_status:
            raise AssertionError(
                f"status mismatch at case {index}: Python={py_result.status}, "
                f"C++={cpp_status}, vars={n_vars}, formula={clauses}"
            )
        if py_result.status == "SAT":
            if not verify_assignment(clauses, py_result.assignment):
                raise AssertionError(f"Python returned invalid model at case {index}")
            if not verify_assignment(clauses, cpp_assignment):
                raise AssertionError(f"C++ returned invalid model at case {index}")

print(f"Python/C++ cross-language checks passed: {len(cases)} formulas")
