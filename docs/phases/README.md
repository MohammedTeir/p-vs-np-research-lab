# Development phases

The phase branches are long-lived workstreams. Each branch contains a `PHASE.md` with its scope and acceptance criteria.

| Phase | Branch | Goal |
|---|---|---|
| 1 | `phase-1-sat-foundation` | SAT generation, DIMACS, verification |
| 2 | `phase-2-dpll-solver` | Correct reference DPLL implementation |
| 3 | `phase-3-cpp-optimization` | C++20 solver and measured optimization |
| 4 | `phase-4-benchmarking` | Reproducible benchmark infrastructure |
| 5 | `phase-5-complexity-analysis` | Empirical scaling analysis |
| 6 | `phase-6-mathematical-research` | Rigorous mathematical research |

## Current baseline

Phase 1 foundation code is already integrated into `develop`. The dedicated phase-1 branch is retained for follow-up work; future new phase work should be developed on its corresponding phase branch and proposed to `develop` through a pull request.

## Promotion policy

`phase-* -> develop -> main`

A release pull request from `develop` to `main` should be opened only after the integrated state is reviewed and CI passes.
