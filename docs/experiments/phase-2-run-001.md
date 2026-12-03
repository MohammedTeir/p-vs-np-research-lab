# Phase 2 — Benchmark Run 001

## Execution metadata

- Workflow: [DPLL Benchmark run 2](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46659898920)
- Source commit: `ef336b3ce88243e7fc80ea39cae49af6ba7d48f3`
- Environment: GitHub-hosted `ubuntu-latest`, CPython 3.12
- Parameters: 3-SAT, 4 clauses per variable, base seed 42, 3 repeats per generated instance, 20,000 decision-node budget
- Both benchmark jobs completed successfully and uploaded CSV artifacts.

## Results

Times are arithmetic means of three repeated solves of the same generated instance. The solver timing excludes instance generation.

| Family | Variables | Clauses | Status | Decisions | Propagations | Mean runtime (ms) |
|---|---:|---:|---|---:|---:|---:|
| Planted | 20 | 80 | SAT | 8 | 51 | 1.816 |
| Planted | 40 | 160 | SAT | 8 | 131 | 5.210 |
| Planted | 60 | 240 | SAT | 9 | 114 | 7.227 |
| Random | 20 | 80 | SAT | 5 | 44 | 1.129 |
| Random | 40 | 160 | SAT | 32 | 581 | 17.828 |
| Random | 60 | 240 | SAT | 15 | 346 | 14.159 |

All SAT assignments were checked by the independent assignment verifier before
the benchmark accepted the row.

## Artifacts

- [Planted k-SAT CSV](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46659898920/artifacts/15494885271)
- [Random k-SAT CSV](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46659898920/artifacts/15493403179)

Artifacts are retained by GitHub Actions for 30 days from the run.

## Interpretation and limitations

1. Each size/family uses one deterministic generated instance. Three repeats
   measure timing variability on that same instance; they are not three
   independent SAT instances.
2. The random 40-variable instance required more decisions and propagations
   than the 60-variable instance. This illustrates instance-specific search
   difficulty and why variable count alone is not a reliable runtime predictor.
3. Planted instances are guaranteed satisfiable and are not representative of
   arbitrary SAT workloads.
4. These measurements are a smoke-scale baseline on a GitHub-hosted runner.
   They are not a statistically broad performance study and cannot establish
   an asymptotic complexity class or resolve P versus NP.

## Next experiment

Expand to multiple independent seeds per size (for example 10 seeds), retain
per-instance rows, and report medians/quantiles across instances. Add controlled
clause-to-variable ratios to explore how formula structure affects DPLL search.
