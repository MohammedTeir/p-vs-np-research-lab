# Phase 9b — DAG-like certificates from clause learning

Earlier phase scopes: [Phase 6](docs/phases/phase-6-mathematical-research.md), [Phase 7](docs/phases/phase-7-certified-unsat.md), [Phase 8](docs/phases/phase-8-scaling-methodology.md), [Phase 9a](docs/phases/phase-9a-cpp-certificates.md), [Phase 10](docs/phases/phase-10-lean-formalization.md).

## Research questions

1. Can a CDCL solver in this repository produce DAG-like resolution refutations that the existing checkers (Python and the formally verified Lean checker) accept?
2. On the same UNSAT formulas, how much shorter are DAG-like certificates than the tree-like DPLL certificates, and how does the gap change with n? (Preregistered as H9b.1–H9b.3.)

## Deliverables and acceptance criteria

- [x] `solve_cdcl` / `pnp_cpp solve --algorithm cdcl`: 1UIP, VSIDS, phase saving, Luby restarts. Each learned clause is one certificate line derived by its conflict-analysis resolution chain and compared with the learned clause at run time. `ProofBuilder` is shared with DPLL via `cpp/src/proof_builder.hpp`.
- [x] Correctness note (Lemmas A and B, theorem): [phase-9b-cdcl-proof.md](docs/experiments/phase-9b-cdcl-proof.md).
- [x] Tests: C++ `test_cdcl_certificates` (3 000 small formulas checked by brute force and an independent checker; 40 formulas at n = 60 compared with DPLL; Release and ASan/UBSan); CLI fuzz; `tests/test_dag_analysis.py`.
- [x] `pnp_lab.dag_analysis` (paired estimators); preregistered protocol; 500-formula matrix; report.
- [x] Literature note C6 (tree-like vs general separation) added.
- [x] Lean re-check of all 220 CDCL certificates (CI run 47398237380), after fixing audit finding A-16 (Lean resolvent duplicates; availability only).
- [ ] Green CI on the PR.

## Results (labelled)

- **Proven project-specific (paper):** correctness of the CDCL certificate construction.
- **Experimentally observed:**
  - H9b.1: 500/500 verified, and agreement with DPLL on all 500.
  - H9b.2: DAG certificates are about 9.4 times shorter at n = 200, CI of the log ratio [2.02, 2.32].
  - H9b.3: lower growth rate, 0.041 vs 0.055, difference CI [0.0129, 0.0154].
  - Not predicted: at n ≤ 40 the DAG certificates are longer.
  - Report: [phase-9b-results-2026-12-04.md](docs/experiments/phase-9b-results-2026-12-04.md).
- **Not established:** minimum proof sizes, asymptotics, other CDCL configurations, anything about P vs NP.

## Limitations

One CDCL configuration; no clause deletion or minimisation; LRAT import (external solvers) not done.

## Reproduction

See section 2 of the protocol. `dag_analysis` reproduces `results/phase-9b/dag-analysis.json` byte for byte.
