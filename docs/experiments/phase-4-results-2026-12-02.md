# Phase 4 — Benchmark Execution Report (2026-12-02)

## Execution provenance

- Repository: `MohammedTeir/p-vs-np-research-lab`
- Branch: `phase-4-benchmarking`
- Source commit: `5f37f3434fc2ce00e7d414c03100b3125060446e`
- Benchmark workflow run: [#46934273072](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46934273072) — success
- CI run: [#46934273067](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46934273067) — success
- Environment for both benchmark families: GitHub-hosted Linux x86_64, Python 3.12.16
- Configuration: variables 20, 40, 60, 80, 100; ratios 3.00, 4.00, 4.26, 5.00; 10 independent formulas per cell; base seed 20261202; decision budget 2,000.

**Matrix count correction:** the configured dimensions produce 5 × 4 × 10 = 200 formulas per family, hence **400 total formulas**, not 800. Earlier planning text incorrectly stated 400 per family; the protocol and phase record have been corrected.

## Outcome audit

| Family | Formulas | SAT | UNSAT | UNKNOWN | SAT models verified |
|---|---:|---:|---:|---:|---:|
| Random 3-SAT | 200 | 129 | 69 | 2 | 129/129 |
| Planted 3-SAT | 200 | 200 | 0 | 0 | 200/200 |
| **Total** | **400** | **329** | **69** | **2** | **329/329** |

- Each family has exactly 10 rows in each of its 20 size/ratio cells.
- All 200 formula SHA-256 values are unique within the random artifact, and all 200 are unique within the planted artifact.
- No invalid SAT assignment was observed.
- Both random-family UNKNOWN outcomes occurred at 100 variables, at ratios 4.00 and 4.26. Each reached the 2,000-decision budget. They remain UNKNOWN and are not counted as UNSAT.
- The planted family is satisfiable by construction. Its 200 SAT outcomes are a generator/solver correctness check, not an estimate of the natural SAT rate for unconstrained random formulas.

## Runtime summaries

These are descriptive summaries over the 200 per-family observations on one hosted Linux environment. They pool different formula sizes and ratios and therefore must not be interpreted as a controlled cross-family performance comparison.

| Family | Median runtime | P90 runtime | Median decisions | Median propagations |
|---|---:|---:|---:|---:|
| Random 3-SAT | 16.146 ms | 694.409 ms | 22 | 437.5 |
| Planted 3-SAT | 9.482 ms | 284.211 ms | 13.5 | 197.5 |

Median runtime by cell (milliseconds):

| Variables | Random r=3.00 | Random r=4.00 | Random r=4.26 | Random r=5.00 | Planted r=3.00 | Planted r=4.00 | Planted r=4.26 | Planted r=5.00 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20 | 0.63 | 1.71 | 1.50 | 1.90 | 0.71 | 0.95 | 1.01 | 0.97 |
| 40 | 2.10 | 11.52 | 16.28 | 15.60 | 1.96 | 6.63 | 3.28 | 7.11 |
| 60 | 4.29 | 29.92 | 94.46 | 67.24 | 3.78 | 13.56 | 21.69 | 42.43 |
| 80 | 6.23 | 152.50 | 249.60 | 273.69 | 5.71 | 59.31 | 172.40 | 154.57 |
| 100 | 11.08 | 158.90 | 1455.26 | 1264.44 | 8.72 | 102.89 | 277.67 | 395.34 |

The random family shows substantially higher observed medians in several larger, denser cells, but each cell has only 10 formulas and the generator distributions differ. This is a descriptive pattern for this sample, not a general hardness law or a proof about the 4.26 ratio.

The per-cell summary CSVs include percentile-bootstrap 95% confidence intervals for medians, using 2,000 formula-level resamples. With 10 observations per cell, intervals can be broad; they do not account for machine-to-machine variation, generator bias, or solver implementation bias.

## Structured pigeonhole smoke suite

The CI artifact `phase-4-pigeonhole-smoke` from run [#46934273067](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46934273067) contains 10 instances:

- Five `p` pigeons / `p−1` holes cases returned UNSAT.
- Five `p` pigeons / `p` holes controls returned SAT.
- All five SAT models passed independent verification.
- No UNKNOWN outcome occurred; the largest tested UNSAT case (6 pigeons, 5 holes) took about 48.45 ms on this runner.

This is a smoke suite over small structured instances, not a scaling study. Pigeonhole results are kept separate from random/planted 3-SAT.

## CI validation

Run [#46934273067](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46934273067) passed:
- Python test suite.
- C++ Release build and tests on Ubuntu.
- C++ Release build and tests on macOS.
- Structured pigeonhole smoke benchmark.

The random/planted benchmark workflow passed both family jobs and uploaded separate raw CSV, summary CSV, and metadata JSON artifacts:
- [Random artifact](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46934273072)
- [Planted artifact](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46934273072)

## Cross-runner comparison (workflow run #46940438857, attempt 4)

The same deterministic seed schedule was executed on Ubuntu x86_64 and macOS ARM64. The macOS random job was initially cancelled, then successfully re-run as attempt 4. All four matrix jobs ultimately completed successfully.

### Random 3-SAT

- Source commit: `d8e70873135ddf7da7f1d4ec5bc98d9bce79fda8`.
- Ubuntu: Linux x86_64, Python 3.12.16; macOS: macOS 26.7.2 ARM64, Python 3.12.10.
- Both artifacts contain 200 formulas and 200 unique formula hashes; the hash sets, seeds, variables, clause counts, and ratios match exactly.
- All 200 outcomes, decision counts, and propagation counts match exactly across runners.
- Both environments returned 129 SAT, 69 UNSAT, and 2 UNKNOWN. All 129 SAT models passed independent verification on each runner.
- The two UNKNOWN cases are the same 100-variable formulas at ratios 4.00 and 4.26; both reached the 2,000-decision budget.

| Runtime metric | Ubuntu x86_64 | macOS ARM64 |
|---|---:|---:|
| Median runtime | 14.175 ms | 23.494 ms |
| P90 runtime | 596.590 ms | 911.792 ms |

The median paired macOS/Ubuntu runtime ratio was 1.471× (p10 0.838×, p90 2.148×); macOS was slower in 158/200 paired formulas and faster in 42/200. By variable count, the paired median ratios were 0.848× (20), 1.667× (40), 1.385× (60), 1.486× (80), and 1.519× (100).

### Planted 3-SAT

The same run also completed the planted family on both environments:
- 200/200 formulas were SAT on each runner, and every SAT model passed independent verification.
- Formula hashes, seeds, outcomes, decisions, and propagations matched exactly across all 200 paired formulas.
- Median runtime was 8.014 ms on Ubuntu and 12.566 ms on macOS; the median paired runtime ratio was 1.654×. macOS was slower in 193/200 paired cases.

### Interpretation

These cross-runner checks establish deterministic equivalence of solver outcomes and work counters for the tested formulas. Runtime observations are from one run per environment, on different CPU architectures and Python builds. They are exploratory, not a stable hardware ranking or a general performance claim. Additional independent runs per environment are needed to characterize runner variability. Do not pool runtimes across environments.

## Remaining work and limitations

1. The default matrix has now been executed twice per environment. More independent runs and more formulas per cell would be needed for a robust estimate of hosted-runner timing variance and narrower distributional conclusions.
2. Extend the solver/configuration comparison only after preserving identical formulas and validating equivalent outcomes; this is a separate research increment, not required to validate the current benchmark harness.
3. Keep UNKNOWN, timeouts, and infrastructure failures distinct from UNSAT.
4. Do not infer worst-case complexity, prove P ≠ NP, or claim that P = NP from these finite experiments.

The current evidence is a reproducible empirical characterization of one implementation, corpus configuration, decision budget, and two hosted runner environments.


## Independent repeat and cross-runner audit (workflow run #47089326644)

A second complete execution of the default matrix was completed on 2026-12-03 at source commit `fdde66462f185f75a37114a5cc964efa8a445833`. All four matrix jobs succeeded. The run used the same base seed (20261202), dimensions, decision budget, and source commit as configured in the protocol. Artifacts: [workflow run #47089326644](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47089326644).

### Random 3-SAT

- Ubuntu x86_64 and macOS ARM64 each produced 200 formulas.
- Formula hashes, seeds, variables, clause counts, ratios, statuses, decisions, and propagations matched exactly (200/200 for each field).
- Both returned 129 SAT, 69 UNSAT, and 2 UNKNOWN. All 129 SAT models were independently verified on each runner.
- Ubuntu median runtime was 15.099 ms (P90 631.820 ms); macOS median was 24.131 ms (P90 801.037 ms).
- The median paired macOS/Ubuntu runtime ratio was 1.479× (p10 0.962×, p90 2.314×); macOS was slower in 176/200 paired cases and faster in 24/200.

### Planted 3-SAT

- Formula hashes, seeds, variables, clause counts, ratios, statuses, decisions, and propagations matched exactly (200/200 for each field).
- All 200 formulas were SAT and all 200 SAT models were independently verified on each runner.
- Ubuntu median runtime was 10.770 ms (P90 324.801 ms); macOS median was 9.896 ms (P90 399.456 ms).
- The median paired macOS/Ubuntu runtime ratio was 0.879× (p10 0.723×, p90 1.301×); macOS was slower in 73/200 paired cases and faster in 127/200.

### Repeatability and interpretation

This is the second execution per environment when combined with workflow run [#46940438857](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46940438857). The repeated runs confirm deterministic formula generation and identical solver outcomes/work counters across the two runner types. Timing aggregates vary between executions: for example, Ubuntu planted median changed from 8.014 ms to 10.770 ms, while macOS planted median changed from 12.566 ms to 9.896 ms. This reinforces that hosted-runner timing is variable and should not be presented as a stable platform ranking. Two executions per environment are an initial repeatability check, not a large-scale estimate of runner variance.

The two environments use different CPU architectures and Python builds. Keep runtime summaries stratified by runner and report the paired distributions; do not pool raw runtimes across environments. These measurements characterize the tested solver, generated corpus, configuration, and hosted environments only.
