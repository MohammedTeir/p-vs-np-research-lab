"""Phase 9b: paired comparison of tree-like (DPLL) and DAG-like (CDCL) certificates.

Both certificate sets are produced on the *same* UNSAT formulas, matched by seed and
formula SHA-256. All quantities are about these two producers on these instances; they are
not statements about the proof systems' minimum proof sizes.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import sys


def paired_rows(dpll_rows, cdcl_rows):
    """{n: [(dpll_lines, cdcl_lines), ...]} over formulas UNSAT under both producers."""
    cdcl = {(r["seed"], r["formula_sha256"]): r for r in cdcl_rows}
    pairs, mismatched = {}, []
    for r in dpll_rows:
        c = cdcl.get((r["seed"], r["formula_sha256"]))
        if c is None:
            raise ValueError(f"no CDCL row for seed {r['seed']}")
        if c["status"] != r["status"]:
            mismatched.append(r["seed"])
        elif r["status"] == "UNSAT":
            pairs.setdefault(int(r["variables"]), []).append(
                (int(r["certificate_lines"]), int(c["certificate_lines"])))
    if mismatched:
        raise ValueError(f"status disagreement on seeds {mismatched}")
    return pairs


def _fit_rate(points):
    """Least-squares slope of log(y) on n."""
    xs = [n for n, _ in points]
    ys = [math.log(y) for _, y in points]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def _percentile(values, q):
    values = sorted(values)
    pos = (len(values) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return values[lo] if lo == hi else values[lo] * (hi - pos) + values[hi] * (pos - lo)


def analyze(pairs, *, resamples=2000, seed=0, confidence=0.95):
    alpha = (1 - confidence) / 2
    per_n = []
    for n in sorted(pairs):
        logs = [math.log(d / c) for d, c in pairs[n]]
        rng = random.Random(seed + n)
        boot = [statistics.median(rng.choice(logs) for _ in logs) for _ in range(resamples)]
        per_n.append({
            "variables": n, "instances": len(logs),
            "median_dpll_lines": statistics.median(d for d, _ in pairs[n]),
            "median_cdcl_lines": statistics.median(c for _, c in pairs[n]),
            "median_log_ratio": statistics.median(logs),
            "ci": [_percentile(boot, alpha), _percentile(boot, 1 - alpha)],
        })
    sizes = sorted(pairs)
    point = {
        "dpll_rate": _fit_rate([(n, statistics.median(d for d, _ in pairs[n])) for n in sizes]),
        "cdcl_rate": _fit_rate([(n, statistics.median(c for _, c in pairs[n])) for n in sizes]),
    }
    point["rate_difference"] = point["dpll_rate"] - point["cdcl_rate"]
    rng = random.Random(seed)
    diffs, d_rates, c_rates = [], [], []
    for _ in range(resamples):
        sample = {n: [rng.choice(pairs[n]) for _ in pairs[n]] for n in sizes}
        dr = _fit_rate([(n, statistics.median(d for d, _ in sample[n])) for n in sizes])
        cr = _fit_rate([(n, statistics.median(c for _, c in sample[n])) for n in sizes])
        d_rates.append(dr); c_rates.append(cr); diffs.append(dr - cr)
    point["dpll_rate_ci"] = [_percentile(d_rates, alpha), _percentile(d_rates, 1 - alpha)]
    point["cdcl_rate_ci"] = [_percentile(c_rates, alpha), _percentile(c_rates, 1 - alpha)]
    point["rate_difference_ci"] = [_percentile(diffs, alpha), _percentile(diffs, 1 - alpha)]
    point["resamples"] = resamples
    return {"per_n": per_n, "growth": point}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dpll", required=True)
    parser.add_argument("--cdcl", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--resamples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    with open(args.dpll, newline="") as a, open(args.cdcl, newline="") as b:
        pairs = paired_rows(list(csv.DictReader(a)), list(csv.DictReader(b)))
    result = analyze(pairs, resamples=args.resamples, seed=args.seed)
    with open(args.out, "w") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(result["growth"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
