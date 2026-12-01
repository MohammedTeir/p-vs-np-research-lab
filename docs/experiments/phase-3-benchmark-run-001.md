# Phase 3 Benchmark — Run 001

## Purpose
Compare the original C++ DPLL implementation (full-clause propagation scans and copied assignment states) against the watched-literal + assignment-trail implementation.

## Method
- GitHub Actions Ubuntu 26.04 runner, GNU C++ 15.2.0.
- CMake Release build.
- Same seeded random 3-SAT formulas passed to both solvers.
- Variable counts: 40, 60, 80.
- Clause-to-variable ratios: 3.00, 4.26, 5.00.
- Seeds: 101, 202, 303 (27 instances total).
- Both solvers use pure-literal elimination and a 1,500-decision budget.
- Runtime measured with `std::chrono::steady_clock`; each solver measured once per instance.
- SAT assignments independently checked with the shared verifier.
- Definitive SAT/UNSAT results must agree; UNKNOWN samples are counted separately.

## Results

| Variables | Ratio | Median baseline (ms) | Median optimized (ms) | Median speedup |
|---:|---:|---:|---:|---:|
| 40 | 3.00 | 0.06 | 0.05 | 1.27x |
| 40 | 4.26 | 0.48 | 0.17 | 2.81x |
| 40 | 5.00 | 0.36 | 0.13 | 2.83x |
| 60 | 3.00 | 0.12 | 0.07 | 1.53x |
| 60 | 4.26 | 2.12 | 0.55 | 3.60x |
| 60 | 5.00 | 2.24 | 0.61 | 3.66x |
| 80 | 3.00 | 0.19 | 0.12 | 1.59x |
| 80 | 4.26 | 10.87 | 2.53 | 4.00x |
| 80 | 5.00 | 5.57 | 1.44 | 3.88x |

Across all 27 instances, the median per-instance speedup was **2.97x**. The minimum was 0.81x and maximum 4.29x. The 0.81x result occurred on a very easy 40-variable instance, where watched-literal initialization and bookkeeping outweighed the saved propagation work.

All 27 instances produced matching definitive statuses: 9 SAT and 18 UNSAT. No UNKNOWN results occurred. Every SAT model passed independent verification.

## Interpretation and limitations
The measurements support a practical improvement for these generated random 3-SAT cases, especially at higher clause density and larger tested sizes. They do not establish a universal speedup: this is a small, single-run microbenchmark on one hosted runner, with no memory profiling and no confidence intervals. The next benchmark iteration should add repeated timed trials, planted instances, larger sizes, and peak-memory measurements.

These experiments describe solver behavior on the selected generator and parameters. They do not provide evidence resolving P versus NP.

## Reproduction
Build and run:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 2
./build/pnp_benchmark phase-3-benchmark.csv
```

Raw per-instance measurements are in [phase-3-benchmark-run-001.csv](phase-3-benchmark-run-001.csv). The corresponding CI artifact is attached to workflow run [#46696263310](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46696263310).
