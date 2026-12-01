# Phase 3 — C++ optimization

## Objective
Port the validated solver design to C++20 and optimize it without changing semantics.

## Planned deliverables
- C++20 solver matching the Python reference API semantics.
- Compact literal and clause representation.
- Efficient assignment trail and rollback.
- Watched-literal propagation, introduced behind tests.
- Profiling counters for decisions, propagations, conflicts, and backtracks.
- Cross-language DIMACS compatibility tests.

## Acceptance criteria
- Python and C++ agree on SAT/UNSAT for a shared corpus.
- Every SAT model passes the independent verifier.
- Sanitizer-enabled CI or documented sanitizer runs.
- Performance comparisons use identical input instances and configurations.
- Optimizations are justified by profiling, not intuition alone.

## Implementation sequence
1. Establish a correct C++20 DPLL baseline with deterministic branching and explicit result states.
2. Add independent C++ correctness tests and DIMACS solving.
3. Add profiling counters and cross-language corpus checks.
4. Introduce watched literals and trail-based rollback as separately validated optimizations.
5. Compare baseline and optimized implementations on identical seeded instances.
