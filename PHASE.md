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

## Current implementation

The current C++ solver uses two watched literals per non-unit clause. When a watched literal becomes false, propagation either moves that watch to a non-false literal, forces the other watched literal, or reports a conflict. Unit clauses are enqueued at initialization.

Assignments are stored in a single trail. Decision frames record trail boundaries, and backtracking unassigns only trail entries after the relevant boundary. Watch positions are intentionally not rolled back: moving watches to literals that remain non-false is valid across backtracking.

Pure-literal elimination remains optional and is performed at propagation fixed points. Branch selection is still deterministic occurrence-based scoring; this phase has not yet introduced VSIDS, clause learning, restarts, or non-chronological backtracking.

### Added correctness coverage
- Exhaustive 256-formula corpus over two variables against a brute-force oracle.
- 500 seeded random 3-SAT instances over five variables against a brute-force oracle (deterministic shuffled variable order).
- 3,000-variable implication chain to exercise iterative propagation without recursion.
- Empty CNF, empty clause, decision-budget, literal validation, and independent model verification.

### Performance status
Watched literals reduce repeated full-clause scans during unit propagation, and trail rollback avoids copying the entire assignment for each branch. No speedup percentage is claimed yet. A reproducible baseline-versus-optimized benchmark on identical instances is still required before making quantitative performance claims.

## Benchmark run 001

A controlled initial comparison is now implemented in `pnp_benchmark`. It preserves the pre-optimization solver as a benchmark-only reference and compares it against the watched-literal/trail solver on identical seeded random 3-SAT inputs.

Run 001 covered 27 instances (40, 60, and 80 variables; clause ratios 3.00, 4.26, and 5.00; three fixed seeds). All statuses matched (9 SAT, 18 UNSAT), and all SAT models passed the independent verifier. Median per-instance speedup was 2.97x; the range was 0.81x–4.29x. See `docs/experiments/phase-3-benchmark-run-001.md` and its raw CSV for the full method and limitations. These are preliminary single-run measurements on one hosted CI runner, not a universal performance claim.


## Benchmark run 002 — repeated trials and planted instances

The benchmark now performs one discarded warm-up and five timed trials per solver for each instance, alternating execution order. It reports median, minimum, and maximum timings. A deterministic planted-satisfiable 3-SAT generator was added alongside the existing random generator.

Run 002 covered 54 instances (27 random and 27 planted; 40/60/80 variables; ratios 3.00/4.26/5.00; three seeds). Both implementations agreed on all 54 definitive outcomes: 36 SAT and 18 UNSAT, with no UNKNOWN results. All 36 SAT assignments passed independent verification. The median of per-instance median-speedup ratios was 2.64x; random-family median speedup was 2.92x and planted-family median speedup was 1.70x. Per-instance speedups ranged from 1.08x to 4.15x. See `docs/experiments/phase-3-benchmark-run-002.md`; the raw CSV is retained as the CI artifact for run [#46698076319](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46698076319).

These are measurements from one hosted runner and generated instances up to 80 variables. Larger instances, memory profiling, and cross-machine repetitions remain outstanding; no universal performance claim is made.
