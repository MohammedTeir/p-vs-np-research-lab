# Phase 4 — Benchmarking

## Objective
Build a reproducible benchmark harness for controlled comparisons across SAT instance families and solver configurations.

## Planned deliverables
- Benchmark runner for solver and generator configurations.
- Instance suites: random k-SAT, planted k-SAT, and structured families.
- Per-run CSV results plus machine/configuration metadata.
- Deterministic seeds, explicit decision budgets, and preserved UNKNOWN outcomes.
- Runtime, decisions, propagations, conflicts, and memory metrics where available.
- Aggregation protocol and reproducible experiment artifacts.

## Acceptance criteria
- Every result is traceable to its family, size, ratio, seed, and exact configuration.
- Timeout, crash, SAT, UNSAT, and UNKNOWN are never conflated.
- Repeated runs and machine metadata are recorded.
- Comparisons use identical instance sets and solver settings.
- A clean checkout can reproduce a documented sample benchmark.
- Conclusions are limited to the measured corpus and environment.

## Current status
The existing experiment engine supports random and planted k-SAT matrices, deterministic per-instance seeds, independent SAT-model verification, raw CSV output, and grouped median/P90 summaries. Phase 4 will harden reproducibility and broaden the experiment protocol before adding further instance families.
