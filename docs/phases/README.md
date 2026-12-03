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

Phases 1–4 are integrated into `develop`. Phase 5 is now active on `phase-5-complexity-analysis`; its initial scope and protocol are documented in the branch-root `PHASE.md` and `docs/experiments/phase-5-complexity-protocol.md`. The first increment provides formula-structure metrics and tested log-log fitting primitives. It does not yet contain a Phase 5 scaling result.

The dedicated phase branches are retained for follow-up work; future new phase work should be developed on its corresponding phase branch and proposed to `develop` through a pull request.

## Promotion policy

`phase-* -> develop -> main`

A release pull request from `develop` to `main` should be opened only after the integrated state is reviewed and CI passes.
