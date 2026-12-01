# Phase 2 — DPLL SAT Solver

## Objective
Implement a correct, deterministic DPLL solver over the Phase 1 CNF representation.

## Scope
- Unit propagation to a fixed point.
- Pure-literal elimination.
- Deterministic variable selection using unresolved-clause occurrence frequency.
- Recursive branching and backtracking.
- Explicit SAT, UNSAT, and UNKNOWN outcomes.
- A decision-node budget that returns UNKNOWN rather than misreporting UNSAT.
- CLI integration for solving DIMACS files.
- Exhaustive small-formula comparison against an independent brute-force oracle.

## Correctness requirements
- Every SAT result includes a complete assignment that passes verify_assignment.
- UNSAT is returned only after the search tree is exhausted.
- UNKNOWN is returned when the configured decision budget prevents a conclusive result.
- Empty CNF is satisfiable; a CNF containing an empty clause is unsatisfiable.
- Input literals must be non-zero and within the declared variable range.

## Non-goals
Watched literals, clause learning/CDCL, restarts, parallel search, and low-level C++ optimization are deferred to later phases.

## Acceptance criteria
1. Python unit tests pass.
2. All enumerated two-variable formulas agree with brute force.
3. The existing C++20 build remains unaffected.
4. CI passes on the phase branch and its pull request to develop.
