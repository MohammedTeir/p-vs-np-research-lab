# Phase 3 Memory Profile — Run 004

## Purpose

Measure process peak resident set size (RSS) without running the baseline and optimized solvers in the same process. The earlier in-process child measurement produced identical high-water values for both solvers because the inherited parent/harness footprint dominated the small solver-specific differences; those values were not suitable for comparing memory usage and are not used here.

## Method

- Linux GitHub Actions runner.
- Dedicated `pnp_memory_benchmark` executable.
- Each solver invocation runs in a fresh process created with fork/exec.
- Parent collects child peak RSS through `wait4` / `RUSAGE_CHILDREN`.
- Formula generation occurs inside the child, so each measurement includes executable/runtime, formula storage, and solver working memory.
- 78 instances: 39 random and 39 planted 3-SAT.
- Sizes 40/60/80/100/120; larger sizes use ratios 3.00 and 4.26, smaller sizes also include 5.00.
- Three fresh-process repetitions per solver and instance; report the median peak RSS.
- Decision budget: 1,500.

## Results

- 78 instances measured; 234 fresh-process invocations per solver family (3 repetitions × 78 instances).
- Median baseline process peak RSS: **3,788 KiB**.
- Median optimized process peak RSS: **3,878 KiB**.
- Median paired difference (optimized minus baseline): **+56 KiB**.
- Optimized process RSS was higher in 51 cases, lower in 23, and equal in 4.
- Observed paired differences ranged from -152 KiB to +284 KiB when expressed as optimized minus baseline.

## Interpretation and limitations

The current measurements do **not** show a memory reduction from the optimized solver. The optimized process has a slightly higher median peak RSS in this run, but the absolute difference is small relative to the roughly 3.8 MiB process footprint and varies materially by instance. This is not sufficient to claim a stable memory regression or improvement.

Peak RSS is a process-level measure: it includes executable pages, runtime, formula generation, formula storage, and solver working memory. It is not a direct measurement of allocations attributable only to the solver. More precise allocator instrumentation or a dedicated allocation-tracking build would be needed to isolate solver-owned memory.

The memory results are separate from timing results and should not be used to infer speed or algorithmic complexity.

## Reproduction

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 2
./build/pnp_memory_benchmark phase-3-memory.csv
```

Raw CSV is retained as the CI artifact for workflow run [#46700768263](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46700768263).
