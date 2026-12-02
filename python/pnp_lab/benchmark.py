"""Reproducible, lightweight benchmarks for the Phase 2 DPLL solver."""
import csv
import hashlib
import math
from pathlib import Path
from time import perf_counter_ns

from .generator import planted_k_sat, random_k_sat
from .solver import solve
from .verifier import verify_assignment


CSV_FIELDS = (
    "family", "variables", "clauses", "k", "seed", "repeat",
    "formula_sha256", "status", "runtime_ms", "decisions", "propagations", "model_verified",
)


def parse_sizes(value: str) -> list[int]:
    """Parse a comma-separated list of positive variable counts."""
    try:
        sizes = [int(part.strip()) for part in value.split(",")]
    except (AttributeError, ValueError) as exc:
        raise ValueError("sizes must be comma-separated positive integers") from exc
    if not sizes or any(size < 1 for size in sizes):
        raise ValueError("sizes must be comma-separated positive integers")
    return sizes


def run_benchmarks(
    sizes: list[int], ratio: float = 4.0, k: int = 3, seed: int = 42,
    family: str = "planted", repeats: int = 1, max_decisions: int = 100_000,
) -> list[dict]:
    """Generate each instance once and solve it repeatedly with fixed parameters.

    Runtime is an observation, not a deterministic result. Formula generation
    is excluded from the measured solver interval.
    """
    if not sizes or any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in sizes):
        raise ValueError("sizes must contain positive integers")
    if not math.isfinite(ratio) or ratio <= 0:
        raise ValueError("ratio must be a finite positive number")
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if family not in ("random", "planted"):
        raise ValueError("family must be 'random' or 'planted'")
    if isinstance(repeats, bool) or not isinstance(repeats, int) or repeats < 1:
        raise ValueError("repeats must be a positive integer")
    if (isinstance(max_decisions, bool) or not isinstance(max_decisions, int)
            or max_decisions < 0):
        raise ValueError("max_decisions must be a non-negative integer")

    rows = []
    for size_index, n_vars in enumerate(sizes):
        if k > n_vars:
            raise ValueError(f"k ({k}) cannot exceed variable count ({n_vars})")
        n_clauses = round(n_vars * ratio)
        instance_seed = seed + size_index * 1_000_003
        if family == "planted":
            clauses, _witness = planted_k_sat(n_vars, n_clauses, k, instance_seed)
        else:
            clauses = random_k_sat(n_vars, n_clauses, k, instance_seed)

        canonical_formula = (
            f"p cnf {n_vars} {len(clauses)}\\n"
            + "".join(" ".join(map(str, clause)) + " 0\\n" for clause in clauses)
        )
        formula_sha256 = hashlib.sha256(canonical_formula.encode("ascii")).hexdigest()

        for repeat in range(1, repeats + 1):
            started = perf_counter_ns()
            result = solve(clauses, n_vars, max_decisions=max_decisions)
            elapsed_ms = (perf_counter_ns() - started) / 1_000_000
            verified = ""
            if result.status == "SAT":
                verified = verify_assignment(clauses, result.assignment)
                if not verified:
                    raise RuntimeError("solver returned an invalid SAT assignment")
            rows.append({
                "family": family,
                "variables": n_vars,
                "clauses": n_clauses,
                "k": k,
                "seed": instance_seed,
                "repeat": repeat,
                "formula_sha256": formula_sha256,
                "status": result.status,
                "runtime_ms": f"{elapsed_ms:.6f}",
                "decisions": result.decisions,
                "propagations": result.propagations,
                "model_verified": verified,
            })
    return rows


def write_csv(rows: list[dict], path: str | Path) -> None:
    """Write benchmark observations using a stable column order."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
