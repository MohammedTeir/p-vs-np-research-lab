"""Phase 9: certified runs of the C++ solver (`pnp_cpp solve --certificate`).

Formulas are generated in Python with `generate_family` and the Phase 8 seed schedule, so
instance identities (seeds, SHA-256 of the canonical DIMACS text) are comparable across
phases. Every SAT answer is model-checked and every UNSAT answer is certified by the
Python checker, and optionally by the Lean checker (`lean/.lake/build/bin/pnpcheck`).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .dimacs import write_dimacs
from .generator import FAMILIES, generate_family, pigeonhole_cnf
from .lean_bridge import steps_text
from .resolution import verify_resolution_refutation
from .verifier import verify_assignment

MATRIX_FIELDS = (
    "family", "variables", "clauses", "ratio", "k", "instance_index", "seed",
    "formula_sha256", "status", "solve_ms", "decisions", "propagations", "conflicts",
    "backtracks", "model_verified", "certificate_python", "certificate_lean",
    "certificate_lines", "generated_lines", "resolution_lines", "max_width",
    "size_bound", "certificate_sha256", "polarity", "algorithm",
)


def canonical_sha256(clauses, n_vars: int) -> str:
    text = f"p cnf {n_vars} {len(clauses)}\n" + "".join(
        " ".join(map(str, c)) + " 0\n" for c in clauses)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def solve_cpp(binary, clauses, n_vars: int, *, max_decisions=None, certificate=True,
              workdir=None, polarity="majority", parse_proof=True, algorithm="dpll"):
    """Run the C++ solver; return a dict with status, counters, assignment, proof."""
    with tempfile.TemporaryDirectory(dir=workdir) as tmp:
        cnf, cert = Path(tmp) / "f.cnf", Path(tmp) / "c.json"
        write_dimacs(clauses, n_vars, cnf)
        args = [str(binary), "solve", "--in", str(cnf)]
        if max_decisions is not None:
            args += ["--max-decisions", str(max_decisions)]
        if certificate:
            args += ["--certificate", str(cert)]
        if polarity != "majority":
            args += ["--polarity", polarity]
        if algorithm != "dpll":
            args += ["--algorithm", algorithm]
        started = time.perf_counter_ns()
        done = subprocess.run(args, capture_output=True, text=True)
        elapsed = (time.perf_counter_ns() - started) / 1e6
        status = {10: "SAT", 20: "UNSAT", 0: "UNKNOWN"}.get(done.returncode)
        if status is None:
            raise RuntimeError(f"pnp_cpp failed (exit {done.returncode}): {done.stderr.strip()}")
        out = {"status": status, "solve_ms": round(elapsed, 3), "assignment": None,
               "proof": None, "certificate_text": None, "generated_lines": ""}
        for line in done.stdout.splitlines():
            words = line.split()
            if line.startswith("v "):
                values = [int(w) for w in words[1:] if w != "0"]
                out["assignment"] = tuple(v > 0 for v in values)
            elif line.startswith("c decisions"):
                for key, value in zip(words[1::2], words[2::2]):
                    out[key] = int(value)
            elif line.startswith("c certificate"):
                out["generated_lines"] = int(words[-1])
        if status == "UNSAT" and certificate:
            out["certificate_text"] = cert.read_text().strip()
            if parse_proof:
                out["proof"] = json.loads(out["certificate_text"])["steps"]
        return out


_STEP = re.compile(r'\{"clause":(\d+),"kind":"input"\}'
                   r'|\{"kind":"resolve","left":(\d+),"pivot":(\d+),"right":(\d+)\}')


def steps_text_from_json(text: str) -> str:
    """Convert a C++ certificate (exact Phase 6 JSON layout) to the Lean step format
    without building Python objects; raises ValueError on any other layout."""
    head, tail = '{"steps":[', ']}'
    if not (text.startswith(head) and text.endswith(tail)):
        raise ValueError("unexpected certificate layout")
    body = text[len(head):-len(tail)]
    lines, position = [], 0
    for match in _STEP.finditer(body):
        separator = body[position:match.start()]
        if separator != ("," if lines else ""):
            raise ValueError("unexpected certificate layout")
        clause, left, pivot, right = match.groups()
        lines.append(f"i {clause}" if clause is not None else f"r {left} {right} {pivot}")
        position = match.end()
    if position != len(body):
        raise ValueError("unexpected certificate layout")
    return "\n".join(lines) + "\n"


def lean_recheck(binary, checker, rows, workdir=None):
    """Re-solve every UNSAT row, confirm the certificate is byte-identical to the recorded
    one (SHA-256), and check it with the Lean executable only."""
    out = []
    for row in rows:
        if row["status"] != "UNSAT":
            continue
        n, m, k, seed = (int(row[c]) for c in ("variables", "clauses", "k", "seed"))
        clauses = generate_family(row["family"], n, m, k, seed)
        if canonical_sha256(clauses, n) != row["formula_sha256"]:
            raise RuntimeError(f"formula hash mismatch for seed {seed}")
        r = solve_cpp(binary, clauses, n, polarity=row.get("polarity") or "majority",
                      algorithm=row.get("algorithm") or "dpll", parse_proof=False,
                      workdir=workdir)
        digest = hashlib.sha256(r["certificate_text"].encode()).hexdigest()
        if digest != row["certificate_sha256"]:
            raise RuntimeError(f"certificate differs from the recorded one for seed {seed}")
        with tempfile.TemporaryDirectory(dir=workdir) as tmp:
            cnf, steps = Path(tmp) / "f.cnf", Path(tmp) / "p.steps"
            write_dimacs(clauses, n, cnf)
            steps.write_text(steps_text_from_json(r["certificate_text"]))
            started = time.perf_counter()
            done = subprocess.run([str(checker), str(cnf), str(steps)], capture_output=True, text=True)
            elapsed = time.perf_counter() - started
        if done.returncode not in (0, 1):
            raise RuntimeError(f"pnpcheck failed (exit {done.returncode}): {done.stderr.strip()}")
        out.append({"family": row["family"], "variables": n, "seed": seed,
                    "certificate_lines": row["certificate_lines"],
                    "certificate_sha256": digest, "lean_accepts": done.returncode == 0,
                    "lean_seconds": round(elapsed, 3)})
        print(f"n={n} seed={seed} lines={row['certificate_lines']} "
              f"lean={'ACCEPT' if done.returncode == 0 else 'REJECT'} {elapsed:.1f}s", flush=True)
    return out


def lean_check(checker, clauses, n_vars: int, proof, workdir=None) -> bool:
    with tempfile.TemporaryDirectory(dir=workdir) as tmp:
        cnf, steps = Path(tmp) / "f.cnf", Path(tmp) / "p.steps"
        write_dimacs(clauses, n_vars, cnf)
        steps.write_text(steps_text(proof))
        done = subprocess.run([str(checker), str(cnf), str(steps)], capture_output=True, text=True)
        if done.returncode not in (0, 1):
            raise RuntimeError(f"pnpcheck failed (exit {done.returncode}): {done.stderr.strip()}")
        return done.returncode == 0


def proof_shape(clauses, proof):
    """Resolution-line count and maximum clause width, recomputed from the certificate."""
    derived, width = [], 0
    for step in proof:
        if step["kind"] == "input":
            c = frozenset(clauses[step["clause"]])
        else:
            a, b, x = derived[step["left"]], derived[step["right"]], step["pivot"]
            c = (a - {x}) | (b - {-x}) if x in a else (a - {-x}) | (b - {x})
        derived.append(c)
        width = max(width, len(c))
    return sum(s["kind"] == "resolve" for s in proof), width


def run_instance(task):
    binary, lean, family, n, ratio, k, index, seed, budget, *rest = task
    polarity = rest[0] if rest else "majority"
    algorithm = rest[1] if len(rest) > 1 else "dpll"
    m = round(n * ratio)
    clauses = generate_family(family, n, m, k, seed)
    r = solve_cpp(binary, clauses, n, max_decisions=budget, polarity=polarity,
                  algorithm=algorithm)
    row = {"family": family, "variables": n, "clauses": m, "ratio": f"{ratio:.4f}", "k": k,
           "instance_index": index, "seed": seed,
           "formula_sha256": canonical_sha256(clauses, n), "status": r["status"],
           "solve_ms": r["solve_ms"], "decisions": r["decisions"],
           "propagations": r["propagations"], "conflicts": r["conflicts"],
           "backtracks": r["backtracks"], "model_verified": "", "certificate_python": "",
           "certificate_lean": "", "certificate_lines": "", "generated_lines": "",
           "resolution_lines": "", "max_width": "", "size_bound": "", "certificate_sha256": "",
           "polarity": polarity, "algorithm": algorithm}
    if r["status"] == "SAT":
        row["model_verified"] = verify_assignment(clauses, r["assignment"], n)
        if not row["model_verified"]:
            raise RuntimeError(f"invalid model for seed {seed}")
    elif r["status"] == "UNSAT":
        proof = r["proof"]
        row["certificate_python"] = verify_resolution_refutation(clauses, n, proof)
        if lean is not None:
            row["certificate_lean"] = lean_check(lean, clauses, n, proof)
            if not row["certificate_lean"]:
                raise RuntimeError(f"Lean checker rejected certificate for seed {seed}")
        resolution_lines, width = proof_shape(clauses, proof)
        # Phase 7 size proposition (DPLL only): lines <= m + P + N_d.
        bound = m + r["propagations"] + r["decisions"] if algorithm == "dpll" else ""
        if algorithm == "dpll" and len(proof) > bound:
            raise RuntimeError(f"size bound violated for seed {seed}")
        row.update(certificate_lines=len(proof), generated_lines=r["generated_lines"],
                   resolution_lines=resolution_lines, max_width=width, size_bound=bound,
                   certificate_sha256=hashlib.sha256(r["certificate_text"].encode()).hexdigest())
    return row


def matrix_tasks(binary, lean, families, sizes, ratios, instances, base_seed, k, budget,
                 polarity="majority", algorithm="dpll"):
    """Same seed schedule as `pnp_lab.experimental.run_experiment_matrix`."""
    for fi, family in enumerate(families):
        for si, n in enumerate(sizes):
            for ri, ratio in enumerate(ratios):
                for ii in range(1, instances + 1):
                    seed = base_seed + fi * 10_000_019 + si * 1_000_003 + ri * 100_003 + ii
                    yield (binary, lean, family, n, ratio, k, ii, seed, budget, polarity,
                           algorithm)


def run_matrix(binary, lean, families, sizes, ratios, instances, base_seed, k, budget, jobs,
               polarity="majority", algorithm="dpll"):
    tasks = list(matrix_tasks(binary, lean, families, sizes, ratios, instances, base_seed, k,
                              budget, polarity, algorithm))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(run_instance, tasks, chunksize=1))


def fuzz(binary, trials: int, seed: int = 1, algorithm: str = "dpll") -> dict:
    """Random small formulas: brute-force agreement, counters unchanged by certificate
    production, and every UNSAT certificate accepted by the Python checker."""
    rng = random.Random(seed)
    summary = {"trials": trials, "sat": 0, "unsat": 0}
    for _ in range(trials):
        n = rng.randint(1, 9)
        clauses = [tuple(rng.choice((-1, 1)) * rng.randint(1, n)
                         for _ in range(rng.randint(0 if rng.random() < 0.02 else 1, 4)))
                   for _ in range(rng.randint(0, 45))]
        with_cert = solve_cpp(binary, clauses, n, algorithm=algorithm)
        without = solve_cpp(binary, clauses, n, certificate=False, algorithm=algorithm)
        keys = ("status", "decisions", "propagations", "conflicts", "backtracks")
        if any(with_cert[key] != without[key] for key in keys):
            raise AssertionError(f"certificate production changed the search: {clauses}")
        satisfiable = any(
            all(any(a[abs(l) - 1] == (l > 0) for l in c) for c in clauses)
            for a in itertools.product((False, True), repeat=n))
        if (with_cert["status"] == "SAT") != satisfiable:
            raise AssertionError(f"wrong answer: {clauses}")
        if satisfiable:
            summary["sat"] += 1
            if not verify_assignment(clauses, with_cert["assignment"], n):
                raise AssertionError(f"invalid model: {clauses}")
        else:
            summary["unsat"] += 1
            if not verify_resolution_refutation(clauses, n, with_cert["proof"]):
                raise AssertionError(f"rejected certificate: {clauses}")
    return summary


def pigeonhole(binary, lean, max_pigeons: int):
    rows = []
    for p in range(2, max_pigeons + 1):
        clauses, n = pigeonhole_cnf(p)
        r = solve_cpp(binary, clauses, n)
        proof = r["proof"]
        resolution_lines, width = proof_shape(clauses, proof)
        rows.append({"pigeons": p, "variables": n, "clauses": len(clauses), "status": r["status"],
                     "decisions": r["decisions"], "propagations": r["propagations"],
                     "certificate_python": verify_resolution_refutation(clauses, n, proof),
                     "certificate_lean": lean_check(lean, clauses, n, proof) if lean else "",
                     "certificate_lines": len(proof), "resolution_lines": resolution_lines,
                     "max_width": width})
    return rows


def _write(rows, path, fields=None):
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields or rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fuzz")
    f.add_argument("--binary", required=True)
    f.add_argument("--trials", type=int, default=2000)
    f.add_argument("--seed", type=int, default=1)
    f.add_argument("--algorithm", choices=("dpll", "cdcl"), default="dpll")
    p = sub.add_parser("pigeonhole")
    p.add_argument("--binary", required=True)
    p.add_argument("--lean")
    p.add_argument("--max-pigeons", type=int, default=8)
    p.add_argument("--out", required=True)
    lr = sub.add_parser("lean-recheck")
    lr.add_argument("--binary", required=True)
    lr.add_argument("--lean", required=True)
    lr.add_argument("--input", required=True)
    lr.add_argument("--max-variables", type=int)
    lr.add_argument("--out", required=True)
    mx = sub.add_parser("matrix")
    mx.add_argument("--binary", required=True)
    mx.add_argument("--lean")
    mx.add_argument("--families", default="random")
    mx.add_argument("--vars", required=True)
    mx.add_argument("--ratios", default="4.26")
    mx.add_argument("--instances", type=int, required=True)
    mx.add_argument("--base-seed", type=int, required=True)
    mx.add_argument("--k", type=int, default=3)
    mx.add_argument("--max-decisions", type=int, required=True)
    mx.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    mx.add_argument("--polarity", choices=("majority", "true"), default="majority")
    mx.add_argument("--algorithm", choices=("dpll", "cdcl"), default="dpll")
    mx.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.command == "fuzz":
        print(json.dumps(fuzz(args.binary, args.trials, args.seed, args.algorithm)))
    elif args.command == "lean-recheck":
        with open(args.input, newline="") as handle:
            rows = [r for r in csv.DictReader(handle)
                    if args.max_variables is None or int(r["variables"]) <= args.max_variables]
        out = lean_recheck(args.binary, args.lean, rows)
        _write(out, args.out)
        rejected = sum(not r["lean_accepts"] for r in out)
        print(f"{len(out)} certificates re-checked by Lean; {rejected} rejected")
        return 1 if rejected else 0
    elif args.command == "pigeonhole":
        rows = pigeonhole(args.binary, args.lean, args.max_pigeons)
        _write(rows, args.out)
        print(f"{len(rows)} pigeonhole instances certified")
    else:
        families = args.families.split(",")
        if any(fam not in FAMILIES for fam in families):
            parser.error(f"families must be among {FAMILIES}")
        rows = run_matrix(args.binary, args.lean, families,
                          [int(v) for v in args.vars.split(",")],
                          [float(v) for v in args.ratios.split(",")],
                          args.instances, args.base_seed, args.k, args.max_decisions, args.jobs,
                          args.polarity, args.algorithm)
        _write(rows, args.out, MATRIX_FIELDS)
        counts = {s: sum(r["status"] == s for r in rows) for s in ("SAT", "UNSAT", "UNKNOWN")}
        print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
