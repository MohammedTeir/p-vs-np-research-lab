"""Dedicated, reproducible benchmarks for structured pigeonhole CNF instances."""
import csv
import hashlib
import platform
import sys
from pathlib import Path
from time import perf_counter_ns

from .generator import pigeonhole_cnf
from .solver import solve
from .verifier import verify_assignment

STRUCTURED_FIELDS = (
    "family", "pigeons", "holes", "variables", "clauses", "formula_sha256",
    "status", "runtime_ms", "decisions", "propagations", "model_verified",
)


def _canonical_dimacs(clauses, n_vars):
    return (
        f"p cnf {n_vars} {len(clauses)}\n"
        + "".join(" ".join(map(str, clause)) + " 0\n" for clause in clauses)
    )


def run_pigeonhole_benchmarks(pigeon_counts, hole_offsets=(-1, 0), max_decisions=100_000):
    """Run one independent solve per (pigeons, holes) pair.

    holes = pigeons + offset. Include offset 0 as a satisfiable control and
    offset -1 as the pigeonhole-principle UNSAT family.
    """
    if not pigeon_counts or any(isinstance(p, bool) or not isinstance(p, int) or p < 1 for p in pigeon_counts):
        raise ValueError("pigeon_counts must contain positive integers")
    if not hole_offsets or any(isinstance(o, bool) or not isinstance(o, int) for o in hole_offsets):
        raise ValueError("hole_offsets must contain integers")
    if isinstance(max_decisions, bool) or not isinstance(max_decisions, int) or max_decisions < 0:
        raise ValueError("max_decisions must be a non-negative integer")

    rows = []
    seen = set()
    for pigeons in pigeon_counts:
        for offset in hole_offsets:
            holes = pigeons + offset
            if holes < 1:
                raise ValueError(f"pigeons={pigeons} with offset={offset} produces invalid holes={holes}")
            if (pigeons, holes) in seen:
                raise ValueError("duplicate pigeon/hole dimension")
            seen.add((pigeons, holes))
            clauses, n_vars = pigeonhole_cnf(pigeons, holes)
            formula_hash = hashlib.sha256(_canonical_dimacs(clauses, n_vars).encode("ascii")).hexdigest()
            started = perf_counter_ns()
            result = solve(clauses, n_vars, max_decisions=max_decisions)
            runtime_ms = (perf_counter_ns() - started) / 1_000_000
            verified = ""
            if result.status == "SAT":
                verified = verify_assignment(clauses, result.assignment, n_vars)
                if not verified:
                    raise RuntimeError("solver returned an invalid SAT assignment")
            rows.append({
                "family": "pigeonhole",
                "pigeons": pigeons,
                "holes": holes,
                "variables": n_vars,
                "clauses": len(clauses),
                "formula_sha256": formula_hash,
                "status": result.status,
                "runtime_ms": f"{runtime_ms:.6f}",
                "decisions": result.decisions,
                "propagations": result.propagations,
                "model_verified": verified,
            })
    return rows


def summarize_pigeonhole(rows):
    """Aggregate status counts by exact structured dimensions; do not pool sizes."""
    grouped = {}
    for row in rows:
        key = (row["pigeons"], row["holes"])
        item = grouped.setdefault(key, {
            "family": "pigeonhole", "pigeons": key[0], "holes": key[1],
            "instances": 0, "sat": 0, "unsat": 0, "unknown": 0,
        })
        item["instances"] += 1
        item[row["status"].lower()] += 1
    return [grouped[key] for key in sorted(grouped)]


def write_structured_csv(rows, path, fields):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def structured_metadata(rows, *, max_decisions, source_commit=None):
    return {
        "family": "pigeonhole",
        "dimensions": [{"pigeons": row["pigeons"], "holes": row["holes"]} for row in rows],
        "max_decisions": max_decisions,
        "source_commit": source_commit,
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
    }
