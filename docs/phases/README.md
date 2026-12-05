# Development phases

The phase branches are long-lived workstreams. Each branch contains a `PHASE.md` with its scope and acceptance criteria.

| Phase | Branch | Goal | Status |
|---|---|---|---|
| 1 | `phase-1-sat-foundation` | SAT generation, DIMACS, verification | Integrated |
| 2 | `phase-2-dpll-solver` | Correct reference DPLL implementation | Integrated |
| 3 | `phase-3-cpp-optimization` | C++20 solver and measured optimization | Integrated |
| 4 | `phase-4-benchmarking` | Reproducible benchmark infrastructure | Integrated |
| 5 | `phase-5-complexity-analysis` | Empirical scaling analysis | Merged into develop |
| 6 | `phase-6-mathematical-research` | Resolution proof certificates and formal verification | Integrated |
| 7 | `phase-7-certified-unsat` | Certified UNSAT: DPLL → tree-like resolution certificates | Integrated |
| 8 | `phase-8-scaling-methodology` | Censoring-aware, outcome-unconditional scaling; balanced planted generator | Integrated |
| 9a | `phase-9-cpp-certificates` | Certified C++ solving; array-based Lean checker | Integrated |
| 9b | `phase-9b-cdcl-dag-proofs` | DAG-like certificates from CDCL | Integrated |
| 9c | `phase-9c-lrat-import` | LRAT import: external proofs checked through resolution | Ready for review |
| 10 | `phase-10-lean-formalization` | Lean 4 formalisation of certificate soundness | Integrated |
| 11 | `phase-11-lean-dpll-construction` | The Phase 7 construction machine-checked; certifying Lean DPLL | Ready for review |

The central tracker, including planned Phases 8–10, is [docs/roadmap.md](../roadmap.md).

## Current baseline

Phases 1–5 are integrated into `develop`. Phase 5's full predeclared matrix and cross-runner audit are documented in `docs/experiments/phase-5-results-2026-12-03.md`.

Phase 6 starts from the latest `develop` baseline. Its narrow research target is a sound, independently checkable resolution-refutation verifier for propositional CNF. The certificate grammar, soundness theorem, complexity accounting, and test strategy are specified in `docs/experiments/phase-6-proof-certificates-protocol.md`.

## Promotion policy

`phase-* -> develop -> main`

A release pull request from `develop` to `main` should be opened only after the integrated state is reviewed and CI passes. Never infer P versus NP from finite experiments or from the existence of a certificate verifier.
