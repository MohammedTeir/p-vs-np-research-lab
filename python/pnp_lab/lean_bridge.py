"""Bridge between Phase 6 JSON certificates and the Lean checker (Phase 10).

`steps_text` converts a certificate into the line format read by `lean/Main.lean`.
`mutations` derives deterministic, mostly invalid variants of a certificate.
`run_differential` compares the verdict of the Python checker with the verdict of the
Lean executable `pnpcheck` on every certificate and every mutation.

The Lean checker is the function proved sound in `lean/PnP/Resolution.lean`. This
module and the two parsers in `lean/Main.lean` are trusted, unverified glue.
"""
from __future__ import annotations

import argparse
import csv
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from .certified import solve_with_certificate
from .dimacs import write_dimacs
from .generator import generate_family, pigeonhole_cnf
from .resolution import verify_resolution_refutation


def steps_text(proof) -> str:
    lines = []
    for step in proof:
        if step["kind"] == "input":
            lines.append(f"i {step['clause']}")
        elif step["kind"] == "resolve":
            lines.append(f"r {step['left']} {step['right']} {step['pivot']}")
        else:
            raise ValueError(f"unknown step kind: {step['kind']!r}")
    return "\n".join(lines) + "\n"


def python_verdict(clauses, n_vars: int, proof) -> bool:
    try:
        return verify_resolution_refutation(clauses, n_vars, proof)
    except ValueError:
        return False


def mutations(proof, n_vars: int, n_clauses: int, seed: int):
    """Yield (name, mutated proof) pairs; deterministic for a given seed."""
    rng = random.Random(seed)
    resolve_lines = [i for i, s in enumerate(proof) if s["kind"] == "resolve"]
    input_lines = [i for i, s in enumerate(proof) if s["kind"] == "input"]

    def copy():
        return [dict(s) for s in proof]

    yield "drop_last", copy()[:-1]
    yield "empty", []
    if resolve_lines:
        i = rng.choice(resolve_lines)
        p = copy(); p[i]["pivot"] = p[i]["pivot"] % max(n_vars, 1) + 1
        yield "shift_pivot", p
        p = copy(); p[i]["pivot"] = -p[i]["pivot"]
        yield "negate_pivot", p
        p = copy(); p[i]["left"] = i
        yield "self_reference", p
        p = copy(); p[i]["right"] = rng.randrange(i) if i else 0
        yield "random_right_parent", p
        p = copy(); p[i]["pivot"] = n_vars + 1
        yield "pivot_out_of_range", p
    if input_lines:
        i = rng.choice(input_lines)
        p = copy(); p[i]["clause"] = rng.randrange(n_clauses) if n_clauses else 0
        yield "random_input_clause", p
        p = copy(); p[i]["clause"] = n_clauses
        yield "input_out_of_range", p
    p = copy(); p.append({"kind": "input", "clause": 0})
    yield "append_input", p


def corpus(phase7_csv: Path, max_pigeons: int):
    """Yield (name, clauses, n_vars, proof) for the archived Phase 5 UNSAT rows and PHP."""
    with open(phase7_csv, newline="") as handle:
        for row in csv.DictReader(handle):
            n, m, k, seed = (int(row[c]) for c in ("variables", "clauses", "k", "seed"))
            clauses = generate_family(row["family"], n, m, k, seed)
            result = solve_with_certificate(clauses, n, max_decisions=2000)
            if result.status != "UNSAT":
                raise RuntimeError(f"row {row['formula_sha256']} is no longer UNSAT")
            yield f"phase5-{row['formula_sha256'][:12]}", clauses, n, result.proof
    for pigeons in range(2, max_pigeons + 1):
        clauses, n = pigeonhole_cnf(pigeons)
        result = solve_with_certificate(clauses, n)
        yield f"php-{pigeons}", clauses, n, result.proof


def lean_verdict(checker: Path, workdir: Path, clauses, n_vars: int, proof,
                 reference: bool = False) -> bool:
    """Verdict of `pnpcheck` (array-based `checkFast`, or list-based `check` if *reference*)."""
    cnf, steps = workdir / "f.cnf", workdir / "p.steps"
    write_dimacs(clauses, n_vars, cnf)
    steps.write_text(steps_text(proof))
    flags = ["--reference"] if reference else []
    done = subprocess.run([str(checker), *flags, str(cnf), str(steps)],
                          capture_output=True, text=True)
    if done.returncode == 0 and done.stdout.strip() == "ACCEPT":
        return True
    if done.returncode == 1 and done.stdout.strip() == "REJECT":
        return False
    raise RuntimeError(f"pnpcheck failed (exit {done.returncode}): {done.stderr.strip()}")


REFERENCE_MAX_LINES = 20_000  # the list-based checker is quadratic


def run_differential(checker: Path, phase7_csv: Path, max_pigeons: int, out: Path) -> int:
    rows, disagreements = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for index, (name, clauses, n, proof) in enumerate(corpus(phase7_csv, max_pigeons)):
            cases = [("original", proof)] + list(mutations(proof, n, len(clauses), seed=index))
            for mutation, candidate in cases:
                py = python_verdict(clauses, n, candidate)
                lean = lean_verdict(checker, work, clauses, n, candidate)
                ref = (lean_verdict(checker, work, clauses, n, candidate, reference=True)
                       if len(candidate) <= REFERENCE_MAX_LINES else "")
                agree = py == lean and ref in ("", py)
                disagreements += not agree
                rows.append({"instance": name, "mutation": mutation, "lines": len(candidate),
                             "python": py, "lean_fast": lean, "lean_reference": ref,
                             "agree": agree})
    with open(out, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    originals = [r for r in rows if r["mutation"] == "original"]
    print(f"{len(rows)} cases ({len(originals)} certificates); "
          f"Lean accepted {sum(r['lean_fast'] for r in originals)}/{len(originals)} originals; "
          f"{disagreements} disagreements")
    return disagreements


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--checker", type=Path, required=True)
    parser.add_argument("--phase7-csv", type=Path,
                        default=Path("results/phase-7/phase-5-random-unsat-certification.csv"))
    parser.add_argument("--max-pigeons", type=int, default=7)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    return 1 if run_differential(args.checker, args.phase7_csv, args.max_pigeons, args.out) else 0


if __name__ == "__main__":
    sys.exit(main())
