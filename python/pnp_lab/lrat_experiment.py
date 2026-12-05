"""Phase 9c: run an external LRAT-producing solver on the Phase 9b formulas.

For each formula row of a Phase 9 / 9b raw CSV, the formula is regenerated with
`generate_family` and matched by SHA-256. The external solver (CaDiCaL) is run with
textual LRAT output. SAT answers are model-checked. UNSAT answers go through the
reference LRAT checker, the converter, the Python resolution checker and, optionally,
the Lean checker. No row is ever dropped: every failure is recorded in its columns.

The output CSV has the columns `seed`, `formula_sha256`, `status`, `variables` and
`certificate_lines`, so `pnp_lab.dag_analysis` can pair it with the Phase 9b rows
(protocol `docs/experiments/phase-9c-lrat-protocol.md`, section 3).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .cpp_certificates import canonical_sha256
from .dimacs import write_dimacs
from .generator import generate_family
from .lean_bridge import steps_text
from .lrat import Addition, Deletion, check_lrat, lrat_to_resolution, parse_lrat
from .resolution import verify_resolution_refutation
from .verifier import verify_assignment

FIELDS = (
    "family", "variables", "clauses", "ratio", "k", "instance_index", "seed",
    "formula_sha256", "status", "status_phase9b", "status_agrees", "solve_ms",
    "model_verified", "lrat_lemmas", "lrat_deletions", "rat_steps", "max_variable",
    "lrat_reference", "conversion", "certificate_python", "certificate_lean",
    "certificate_lines", "resolution_steps", "strengthened_lemmas", "early_empty_clause",
    "max_width", "convert_ms", "lean_ms", "lrat_sha256", "certificate_sha256", "error",
)

SOLVER_ARGS = ("-q", "--lrat", "--no-binary")


def file_sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _ms(start: int) -> float:
    return round((time.perf_counter_ns() - start) / 1e6, 3)


def run_row(row: dict, solver: str, lean: str | None, workdir: str | None) -> dict:
    n, m, k, seed = int(row["variables"]), int(row["clauses"]), int(row["k"]), int(row["seed"])
    clauses = generate_family(row["family"], n, m, k, seed)
    sha = canonical_sha256(clauses, n)
    out = {key: row[key] for key in ("family", "variables", "clauses", "ratio", "k",
                                     "instance_index", "seed")}
    out.update({key: "" for key in FIELDS if key not in out})
    out["formula_sha256"] = sha
    out["status_phase9b"] = row["status"]
    if sha != row["formula_sha256"]:
        out["error"] = "formula SHA-256 does not match the Phase 9b row"
        return out
    with tempfile.TemporaryDirectory(dir=workdir) as tmp:
        cnf, proof = Path(tmp) / "f.cnf", Path(tmp) / "p.lrat"
        write_dimacs(clauses, n, cnf)
        start = time.perf_counter_ns()
        done = subprocess.run([solver, *SOLVER_ARGS, str(cnf), str(proof)],
                              capture_output=True, text=True)
        out["solve_ms"] = _ms(start)
        status = {10: "SAT", 20: "UNSAT"}.get(done.returncode)
        if status is None:
            out["error"] = f"solver exit {done.returncode}: {done.stderr.strip()[:200]}"
            return out
        out["status"] = status
        out["status_agrees"] = status == row["status"]
        if status == "SAT":
            values = [int(w) for line in done.stdout.splitlines() if line.startswith("v ")
                      for w in line.split()[1:] if w != "0"]
            assignment = [False] * n
            for v in values:
                if abs(v) <= n:
                    assignment[abs(v) - 1] = v > 0
            out["model_verified"] = verify_assignment(clauses, assignment)
            return out

        text = proof.read_text()
        out["lrat_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        try:
            steps = parse_lrat(text)
        except ValueError as exc:
            out["error"] = f"LRAT parse: {exc}"
            return out
        adds = [s for s in steps if isinstance(s, Addition)]
        out["lrat_lemmas"] = len(adds)
        out["lrat_deletions"] = sum(isinstance(s, Deletion) for s in steps)
        out["rat_steps"] = sum(any(h < 0 for h in s.hints) for s in adds)
        out["max_variable"] = max((abs(l) for s in adds for l in s.literals), default=0)
        try:
            check_lrat(clauses, n, steps)
            out["lrat_reference"] = True
        except ValueError as exc:
            out["lrat_reference"] = False
            out["error"] = f"reference: {exc}"
        start = time.perf_counter_ns()
        try:
            certificate, stats = lrat_to_resolution(clauses, n, steps)
        except ValueError as exc:
            out["conversion"] = False
            out["error"] = (out["error"] + "; " if out["error"] else "") + f"conversion: {exc}"
            return out
        out["convert_ms"] = _ms(start)
        out["conversion"] = True
        out.update(certificate_lines=stats.lines, resolution_steps=stats.resolution_steps,
                   strengthened_lemmas=stats.strengthened_lemmas,
                   early_empty_clause=stats.early_empty_clause, max_width=stats.max_width)
        try:
            out["certificate_python"] = verify_resolution_refutation(clauses, n, certificate)
        except ValueError as exc:
            out["certificate_python"] = False
            out["error"] = f"python checker: {exc}"
        lines = steps_text(certificate)
        out["certificate_sha256"] = hashlib.sha256(lines.encode()).hexdigest()
        if lean:
            steps_file = Path(tmp) / "c.steps"
            steps_file.write_text(lines)
            start = time.perf_counter_ns()
            checked = subprocess.run([lean, str(cnf), str(steps_file)],
                                     capture_output=True, text=True)
            out["lean_ms"] = _ms(start)
            out["certificate_lean"] = checked.returncode == 0 and "ACCEPT" in checked.stdout
    return out


def _run(job):
    return run_row(*job)


def run_matrix(rows, solver, lean=None, jobs=1, workdir=None):
    work = [(row, solver, lean, workdir) for row in rows]
    if jobs == 1:
        return [_run(job) for job in work]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(_run, work, chunksize=1))


def summarize(results) -> dict:
    unsat = [r for r in results if r["status"] == "UNSAT"]
    return {
        "rows": len(results),
        "errors": sum(bool(r["error"]) for r in results),
        "status_disagreements": sum(r["status_agrees"] is False for r in results),
        "sat": sum(r["status"] == "SAT" for r in results),
        "sat_models_verified": sum(r["model_verified"] is True for r in results),
        "unsat": len(unsat),
        "with_rat": sum(int(r["rat_steps"] or 0) > 0 for r in unsat),
        "reference_accepted": sum(r["lrat_reference"] is True for r in unsat),
        "converted": sum(r["conversion"] is True for r in unsat),
        "python_accepted": sum(r["certificate_python"] is True for r in unsat),
        "lean_accepted": sum(r["certificate_lean"] is True for r in unsat),
        "strengthened_total": sum(int(r["strengthened_lemmas"] or 0) for r in unsat),
    }


VERDICT_FIELDS = ("status", "status_agrees", "model_verified", "lrat_reference",
                  "conversion", "certificate_python", "certificate_lean", "error")


def compare(results, recorded_rows) -> dict:
    """Compare a re-run with recorded rows: verdicts must match; certificate hashes are
    reported (a different compiler can legitimately change the external solver's search)."""
    recorded = {(r["seed"], r["formula_sha256"]): r for r in recorded_rows}
    verdict_mismatches, same_certificate, different_certificate = [], 0, 0
    for r in results:
        old = recorded.get((str(r["seed"]), r["formula_sha256"]))
        if old is None or any(str(r[f]) != old[f] for f in VERDICT_FIELDS):
            verdict_mismatches.append(r["seed"])
        elif r["status"] == "UNSAT":
            if r["certificate_sha256"] == old["certificate_sha256"]:
                same_certificate += 1
            else:
                different_certificate += 1
    return {"verdict_mismatches": verdict_mismatches,
            "identical_certificates": same_certificate,
            "different_certificates": different_certificate}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--solver", required=True, help="CaDiCaL binary")
    parser.add_argument("--rows", required=True, help="Phase 9 / 9b raw CSV naming the formulas")
    parser.add_argument("--lean", default=None, help="Lean checker pnpcheck")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--limit", type=int, default=None, help="first N rows only (smoke runs)")
    parser.add_argument("--out", required=True)
    parser.add_argument("--compare", default=None,
                        help="recorded CSV: verdicts must match, certificate hashes reported")
    args = parser.parse_args(argv)
    with open(args.rows, newline="") as handle:
        rows = list(csv.DictReader(handle))[:args.limit]
    results = run_matrix(rows, args.solver, args.lean, args.jobs)
    with open(args.out, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    summary = summarize(results)
    summary["solver_sha256"] = file_sha256(args.solver)
    for key, value in summary.items():
        print(f"{key}: {value}")
    failed = summary["errors"] > 0
    if args.compare:
        with open(args.compare, newline="") as handle:
            comparison = compare(results, list(csv.DictReader(handle)))
        for key, value in comparison.items():
            print(f"compare {key}: {value}")
        failed = failed or bool(comparison["verdict_mismatches"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
