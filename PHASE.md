# Phase 1 — SAT foundation

## Objective
Establish reliable SAT data structures, instance generation, DIMACS interchange, and independent assignment verification.

## Deliverables
- Random k-SAT and planted k-SAT generators.
- DIMACS parser and writer with strict validation.
- Independent complete-assignment verifier.
- Python CLI and C++20 generator.
- Deterministic seeds and unit tests.

## Acceptance criteria
- DIMACS round-trip tests pass, including empty clauses.
- Invalid headers, literals, and unterminated clauses are rejected.
- Planted witnesses satisfy every generated formula.
- Python and C++ targets build in CI.
- Commands and experiment metadata are documented.

## Status
Foundation implementation is present in `develop`. This branch is the dedicated workstream for phase-1 fixes and extensions.
