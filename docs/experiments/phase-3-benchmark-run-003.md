# Phase 3 Benchmark — Run 003

## Purpose

Extend the repeated-trial comparison to larger formulas and expose more solver-work counters. Run 003 adds 100- and 120-variable instances while keeping the decision budget bounded.

## Method

- GitHub Actions Ubuntu hosted runner, CMake Release build.
- Compare the preserved baseline DPLL implementation with the watched-literal + assignment-trail implementation.
- Both receive identical formulas, pure-literal-elimination settings, and a 1,500-decision budget.
- Families: random 3-SAT and planted-satisfiable 3-SAT.
- Variable counts: 40, 60, 80, 100, and 120.
- For 40/60/80 variables, ratios 3.00, 4.26, and 5.00; for 100/120 variables, ratios 3.00 and 4.26.
- Seeds: 101, 202, and 303.
- Five timed trials per solver for sizes through 80 variables; three trials for 100 and 120 variables.
- One discarded warm-up per solver and instance; solver order alternates between timed trials.
- CSV records median/min/max timings, speedup, decisions, propagations, conflicts, and backtracks.
- SAT models are independently verified. UNKNOWN remains distinct from SAT and UNSAT.

## Results

- 78 instances total: 39 random and 39 planted.
- Status pairs matched on every instance:
  - 58 SAT/SAT
  - 18 UNSAT/UNSAT
  - 2 UNKNOWN/UNKNOWN
- No solver disagreement.
- All SAT models passed independent verification.
- Median of the 78 per-instance median-speedup ratios: **2.52x**.
- Random-family median speedup: **2.93x** (range 1.28x–4.91x).
- Planted-family median speedup: **1.80x** (range 1.01x–5.33x).
- Across 100- and 120-variable instances, median speedup was **2.04x**.
- Two 120-variable, ratio-4.26 instances exhausted the 1,500-decision budget in both implementations and correctly returned UNKNOWN.

## Interpretation and limitations

The larger formulas were processed successfully within the CI time budget. The two UNKNOWN results demonstrate why a decision budget must be treated as a resource limit rather than evidence of unsatisfiability. The benchmark shows an empirical performance improvement on this generated corpus, not a general guarantee for all SAT distributions.

All measurements were taken on one hosted runner. The 100/120-variable cases use three timed trials rather than five. Peak-memory measurement and cross-machine repetitions have not yet been performed. The current timing comparison should not be interpreted as a memory-efficiency comparison.

These experiments study SAT solver behavior and do not resolve P versus NP.

## Reproduction

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 2
./build/pnp_benchmark phase-3-benchmark.csv
```

Raw CSV is retained as the CI artifact for workflow run [#46700004224](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46700004224).
