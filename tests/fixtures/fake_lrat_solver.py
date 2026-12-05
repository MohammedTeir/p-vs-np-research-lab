"""Stand-in for CaDiCaL in tests: `fake_lrat_solver.py [flags] F.cnf P.lrat`.

Solves with the project's certified Python DPLL. On SAT it prints `s`/`v` lines and exits
10. On UNSAT it writes the refutation as textual LRAT (one RUP lemma per resolution
line, with deletions) and exits 20, like CaDiCaL with `--lrat --no-binary`.
"""
import sys

from pnp_lab.certified import solve_with_certificate
from pnp_lab.dimacs import read_dimacs
from pnp_lab.lrat import resolution_to_lrat

cnf, proof = [a for a in sys.argv[1:] if not a.startswith("-")]
n, clauses = read_dimacs(cnf)
result = solve_with_certificate(clauses, n)
if result.status == "SAT":
    print("s SATISFIABLE")
    print("v " + " ".join(str(i + 1 if v else -(i + 1)) for i, v in enumerate(result.assignment)) + " 0")
    sys.exit(10)
with open(proof, "w") as handle:
    handle.write(resolution_to_lrat(clauses, n, result.proof, with_deletions=True))
print("s UNSATISFIABLE")
sys.exit(20)
