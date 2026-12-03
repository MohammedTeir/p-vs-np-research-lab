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

Reproducible baseline-versus-optimized benchmarks are now available. The latest Linux run (78 seeded random/planted 3-SAT instances, with repeated trials) reports a 2.649x median per-instance speedup. This is an empirical result for the tested corpus and hosted runner, not a universal performance guarantee.

The scratch-buffer follow-up reduced the optimized solver's median ordinary requested allocation bytes by 59.6% and median allocation calls by 61.9% versus the immediately preceding implementation. The optimized solver still has a higher median allocation-call count than the baseline. Process peak RSS remains slightly higher for optimized in the median (+88 KiB paired difference in the latest run); no reduction in peak memory has been demonstrated.

See `docs/experiments/phase-3-allocation-run-006.md` for methodology, raw comparisons, and limitations.

### Latest validation status

Latest CI run [#46714532427](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46714532427), attempt 3, completed successfully:
- Python test suite passed.
- C++ Release configure, build, CTest, timing benchmark, and allocation benchmark passed on Ubuntu and macOS.
- Linux isolated peak-RSS benchmark passed.
- Linux AddressSanitizer and UndefinedBehaviorSanitizer build/tests passed.
- The 208-formula Python/C++ parity test and all seven DIMACS CLI integration cases passed as part of CTest.

The memory benchmark and sanitizer steps are Linux-only in the current workflow; they were not run on macOS.

### Latest test additions

The C++ test suite now includes explicit repeated-literal, tautology, contradictory-unit, and pure-literal-elimination parity cases.

DIMACS CLI integration tests are registered with CTest for multiline clauses, multiple clauses on one line, empty clauses, malformed headers, clause-count mismatches, out-of-range literals, and unterminated clauses.

A Python/C++ parity test now runs 208 fixed and seeded formulas through both implementations. It compares SAT/UNSAT outcomes and independently verifies every returned SAT model. This test is part of CTest and requires the Python 3 interpreter at configure time when BUILD_TESTING is enabled.

### Acceptance status

The Phase 3 automated acceptance checks are complete for the current PR head: correctness, cross-language parity, DIMACS CLI integration, Ubuntu/macOS builds and tests, Linux sanitizers, and the configured benchmark jobs all passed in CI run #46714532427.

Keep performance claims scoped to the tested corpus and runner. These experiments do not prove P versus NP or establish a general complexity-theoretic result.

## Benchmark run 001

A controlled initial comparison is now implemented in `pnp_benchmark`. It preserves the pre-optimization solver as a benchmark-only reference and compares it against the watched-literal/trail solver on identical seeded random 3-SAT inputs.

Run 001 covered 27 instances (40, 60, and 80 variables; clause ratios 3.00, 4.26, and 5.00; three fixed seeds). All statuses matched (9 SAT, 18 UNSAT), and all SAT models passed the independent verifier. Median per-instance speedup was 2.97x; the range was 0.81x–4.29x. See `docs/experiments/phase-3-benchmark-run-001.md` and its raw CSV for the full method and limitations. These are preliminary single-run measurements on one hosted CI runner, not a universal performance claim.


## Benchmark run 002 — repeated trials and planted instances

The benchmark now performs one discarded warm-up and five timed trials per solver for each instance, alternating execution order. It reports median, minimum, and maximum timings. A deterministic planted-satisfiable 3-SAT generator was added alongside the existing random generator.

Run 002 covered 54 instances (27 random and 27 planted; 40/60/80 variables; ratios 3.00/4.26/5.00; three seeds). Both implementations agreed on all 54 definitive outcomes: 36 SAT and 18 UNSAT, with no UNKNOWN results. All 36 SAT assignments passed independent verification. The median of per-instance median-speedup ratios was 2.64x; random-family median speedup was 2.92x and planted-family median speedup was 1.70x. Per-instance speedups ranged from 1.08x to 4.15x. See `docs/experiments/phase-3-benchmark-run-002.md`; the raw CSV is retained as the CI artifact for run [#46698076319](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46698076319).

These are measurements from one hosted runner and generated instances up to 80 variables. Larger instances, memory profiling, and cross-machine repetitions remain outstanding; no universal performance claim is made.


## Benchmark run 003 — larger formulas and solver-work counters

Run 003 extends the repeated-trial suite to 100 and 120 variables. It includes 78 instances: 39 random and 39 planted 3-SAT. Sizes 40/60/80 use ratios 3.00/4.26/5.00; sizes 100/120 use ratios 3.00/4.26. Seeds are 101/202/303. Each solver receives a 1,500-decision budget; five trials are used through 80 variables and three trials for 100/120 variables, with one warm-up and alternating execution order. The CSV now includes decisions, propagations, conflicts, and backtracks.

Status pairs matched for all instances: 58 SAT/SAT, 18 UNSAT/UNSAT, and 2 UNKNOWN/UNKNOWN. All SAT models passed independent verification. Median per-instance speedup was 2.52x overall (random 2.93x; planted 1.80x). The two UNKNOWN results occurred at 120 variables and ratio 4.26, where both solvers exhausted the decision budget. Across the 100/120-variable subset, median speedup was 2.04x.

Report: `docs/experiments/phase-3-benchmark-run-003.md`. Raw CSV: CI artifact [run #46700004224](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46700004224). These measurements use one hosted runner; peak memory and cross-machine comparisons remain outstanding.


## Memory profile run 004 — isolated process RSS

Added a Linux-only `pnp_memory_benchmark` harness. Each baseline/optimized measurement runs in a fresh exec'd child process; the parent collects peak RSS with `wait4`. Run 004 measured 78 instances with three fresh-process repetitions per solver and instance. Median process peak RSS was 3,788 KiB for baseline and 3,878 KiB for optimized; median paired difference was +56 KiB (optimized higher). Optimized RSS was higher in 51 cases, lower in 23, and equal in 4. These values include executable/runtime and formula-generation/storage overhead; they do not isolate solver allocations. The result does not demonstrate a memory reduction, and the small difference is not sufficient to claim a stable regression.

Report: `docs/experiments/phase-3-memory-run-004.md`. Raw CSV: CI artifact [run #46700768263](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46700768263).

An earlier in-process RSS attempt was discarded because the inherited parent/harness footprint dominated the measurement and produced identical baseline/optimized values. It is not used as evidence.


---

# Phase 4 — Benchmarking

## Objective
Build a reproducible benchmark harness for controlled comparisons across SAT instance families and solver configurations.

## Planned deliverables
- Benchmark runner for solver and generator configurations.
- Instance suites: random k-SAT, planted k-SAT, and structured families.
- Per-run CSV results plus machine/configuration metadata.
- Deterministic seeds, explicit decision budgets, and preserved UNKNOWN outcomes.
- Runtime, decisions, propagations, conflicts, and memory metrics where available.
- Aggregation protocol and reproducible experiment artifacts.

## Initial implementation
- Added `docs/experiments/phase-4-benchmark-protocol.md`.
- Added a manually dispatched GitHub Actions workflow with separate random and planted jobs.
- Each job runs the existing pytest suite, executes the configured independent-instance matrix, and uploads raw CSV, summary CSV, and environment metadata.
- Added Phase 4 documentation to README.
- Default experiment design: 2 families × 5 sizes × 4 ratios × 10 independent instances = 200 instances per family, 400 total.

## Current limitations
- The first increment reuses the existing Python DPLL experiment engine.
- Added a deterministic pigeonhole-principle CNF generator, a dedicated structured benchmark runner and CLI, CSV summaries, canonical formula hashes, independent SAT-model verification, and a separate manual GitHub Actions artifact workflow. The default dimensions include both UNSAT cases (p pigeons, p−1 holes) and SAT controls (p pigeons, p holes).
- Cross-runner comparison is implemented for the default matrix (Ubuntu x86_64 and macOS ARM64). Two complete executions per environment now exist; this is an initial repeatability check, not a robust estimate of hosted-runner timing variance.
- Added deterministic percentile-bootstrap 95% confidence intervals for cell medians (runtime, decisions, propagations), using formula-level resampling and 2,000 resamples. These intervals describe within-cell sampling uncertainty only; they do not capture cross-machine variation or systematic generator/solver bias.
- The manual workflow_dispatch workflow becomes runnable from the Actions UI after the workflow is present on the repository's default branch. The PR CI validates code and tests but does not execute this manual workflow.

## Scientific interpretation
Random and planted distributions must be analyzed separately. UNKNOWN, timeout, and process failure must never be counted as UNSAT. Runtime and work counters characterize only the tested solver, generated corpus, configuration, and execution environment. These experiments do not prove or resolve P versus NP.


## Phase 4 — first full benchmark execution

The default random/planted matrix completed successfully in GitHub Actions run [#46934273072](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46934273072), source commit `5f37f3434fc2ce00e7d414c03100b3125060446e`. The matrix contains **200 random + 200 planted = 400 formulas**, not 800: 5 variable counts × 4 ratios × 10 independent formulas per cell.

- Random 3-SAT: 129 SAT, 69 UNSAT, 2 UNKNOWN. All 129 SAT assignments passed independent verification. Both UNKNOWN cases were at 100 variables (ratios 4.00 and 4.26) and reached the 2,000-decision budget.
- Planted 3-SAT: 200 SAT, 0 UNSAT, 0 UNKNOWN. All 200 SAT assignments passed independent verification; satisfiability is expected because this family is planted by construction.
- All 400 canonical formula hashes were unique within their respective family artifacts (200/200 each).
- The structured pigeonhole smoke suite completed 10/10 expected classifications (five UNSAT p/(p−1) cases and five SAT p/p controls); all SAT models were verified. See the Phase 4 results report.
- CI passed Python tests and C++ build/test jobs on Ubuntu and macOS in run [#46934273067](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46934273067).

The results characterize this solver, generator implementation, finite corpus, decision budget, and hosted Linux environment only. Cross-machine benchmark repetitions remain outstanding. These results do not establish a general SAT phase-transition threshold, asymptotic complexity, or a resolution of P versus NP.


## Phase 4 — cross-runner audit completed

Workflow run [#46940438857](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46940438857), source commit `d8e70873135ddf7da7f1d4ec5bc98d9bce79fda8`, completed all four benchmark jobs successfully after the macOS random job was re-run (attempt 4).

- Random 3-SAT: 200/200 exact formula-hash matches across Ubuntu x86_64 and macOS ARM64; all 200 statuses, decisions, and propagation counts match. Both return 129 SAT, 69 UNSAT, 2 UNKNOWN; all 129 SAT models verified on each runner.
- Planted 3-SAT: 200/200 exact formula-hash matches; all statuses, decisions, and propagation counts match. All 200 SAT models verified on each runner.
- Random median runtimes: Ubuntu 14.175 ms, macOS 23.494 ms; median paired runtime ratio 1.471×.
- Planted median runtimes: Ubuntu 8.014 ms, macOS 12.566 ms; median paired runtime ratio 1.654×.
- CI [#46941135344](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46941135344) passed.

The exact cross-runner outcome/work-counter equivalence is established for this finite corpus. Runtime comparisons remain exploratory because there is only one execution per environment and the runner architectures differ. Independent repeated runs are still needed. Full tables and provenance are in `docs/experiments/phase-4-results-2026-12-02.md`.


## Phase 4 — independent repeat and cross-runner audit

Workflow run [#47089326644](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47089326644) completed all four matrix jobs successfully on source commit `fdde66462f185f75a37114a5cc964efa8a445833`. Together with run [#46940438857](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46940438857), this provides two executions per environment using the same deterministic matrix.

- Random: 200/200 formula hashes, seeds, statuses, decisions, and propagations match between Ubuntu x86_64 and macOS ARM64. Both return 129 SAT, 69 UNSAT, and 2 UNKNOWN; all 129 SAT models verify on each runner. Median runtimes: Ubuntu 15.099 ms (P90 631.820 ms), macOS 24.131 ms (P90 801.037 ms); paired median ratio 1.479×.
- Planted: 200/200 formula hashes, seeds, statuses, decisions, and propagations match. All 200 SAT models verify on each runner. Median runtimes: Ubuntu 10.770 ms (P90 324.801 ms), macOS 9.896 ms (P90 399.456 ms); paired median ratio 0.879×.
- Paired runtime ratios vary by family: Random p10/p90 0.962×/2.314×; Planted 0.723×/1.301×. This is not evidence of a stable platform ranking.
- CI Push [#47089326494](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47089326494) and CI PR [#47089334998](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47089334998) both passed.

Two executions per environment are an initial repeatability check only. Additional repetitions and larger per-cell samples would be needed for stronger timing-variance estimates. The finite experiments do not establish worst-case complexity or resolve P versus NP.
