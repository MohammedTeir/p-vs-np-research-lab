# Phase 3 Benchmark — Run 002

## Purpose

Improve measurement reliability and broaden the instance families beyond the initial single-sample random 3-SAT comparison.

## Method

- GitHub Actions Ubuntu hosted runner, CMake Release build.
- Compare the preserved baseline DPLL solver with the watched-literal + assignment-trail solver.
- Both solvers receive exactly the same formula, pure-literal elimination setting, and 1,500-decision budget.
- Two instance families: random 3-SAT and planted-satisfiable 3-SAT.
- Variable counts: 40, 60, and 80.
- Clause-to-variable ratios: 3.00, 4.26, and 5.00.
- Seeds: 101, 202, and 303.
- 54 instances total: 27 random and 27 planted.
- One warm-up solve per implementation and instance, excluded from timing.
- Five timed trials per implementation and instance. Execution order alternates between trials to reduce systematic order bias.
- Report median, minimum, and maximum elapsed time for each solver.
- Every SAT model is independently verified. Definitive solver outcomes must agree.

## Results

- 54/54 instances produced matching definitive results; no UNKNOWN outcomes.
- Random family: 9 SAT and 18 UNSAT.
- Planted family: 27 SAT.
- All 36 returned SAT assignments passed independent verification.
- Median of the 54 per-instance median-speedup ratios: **2.64x**.
- Random-family median per-instance speedup: **2.92x** (range 1.23x–4.15x).
- Planted-family median per-instance speedup: **1.70x** (range 1.08x–3.94x).
- Overall per-instance speedup range: **1.08x–4.15x**.

The optimized implementation was faster on all 54 measured instances in this run. The improvement was generally larger on the harder random instances near the tested clause-density threshold. Planted instances are all satisfiable by construction, but their search difficulty still varies substantially by seed and density.

## Interpretation and limitations

Repeated trials provide a more stable timing estimate than Run 001, and planted instances add a second useful workload family. The results support a performance improvement on these selected generated instances; they do not establish a universal speedup or solver superiority across SAT distributions.

This remains a small benchmark on one hosted runner and only tests up to 80 variables. It does not yet measure peak memory, larger-scale behavior, or confidence intervals across independent machines. The next validation work should add carefully bounded larger instances and memory profiling before Phase 3 is considered complete.

These experiments study empirical solver behavior. They do not resolve P versus NP.

## Reproduction

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 2
./build/pnp_benchmark phase-3-benchmark.csv
```

Raw CSV is retained as the CI artifact for workflow run [#46698076319](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46698076319). The artifact contains one row per instance with median/minimum/maximum timings and solver counters.
