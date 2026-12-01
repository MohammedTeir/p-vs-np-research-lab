# Phase 2 — DPLL SAT solver

## Objective
Implement a correct, deterministic reference DPLL solver before pursuing performance optimization.

## Planned deliverables
- Solver API with SAT, UNSAT, and UNKNOWN/TIMEOUT outcomes.
- Unit propagation.
- Pure-literal elimination (optional, measured separately).
- Variable selection heuristics: first-unassigned baseline, then occurrence-based.
- Recursive or iterative backtracking with clear invariants.
- Model validation through the independent Phase 1 verifier.
- Small exhaustive cross-check tests against brute force.

## Acceptance criteria
- Correctly handles empty formulas, empty clauses, unit clauses, contradictory units, and repeated literals.
- Every SAT model independently verifies.
- UNSAT results agree with exhaustive enumeration for all generated small formulas in the test corpus.
- Timeout is never reported as UNSAT.
- Tests include deterministic regression instances.

## Non-goal
A DPLL implementation is not expected to solve arbitrary large SAT instances or establish P versus NP.
