# Phase 5 — Full Scaling Results and Cross-Runner Audit

## Run provenance

- Phase 5 workflow: [run #47099947185](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47099947185) — completed successfully.
- CI workflow: [run #47099947126](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47099947126) — completed successfully.
- Source commit: `cb9a0ec8eea212ec2e51f2e12ab574e5cbeb697f`.
- Matrix: variables 20, 40, 60, 80, 100; ratios 3.0, 4.0, 4.26, 5.0; 10 seeds per cell; base seed 20261203; decision budget 2,000.
- Each family contains 200 formulas per runner. Random and planted families are kept separate.

## Outcome totals

| Family | Runner | SAT | UNSAT | UNKNOWN | Verified SAT models | Unique formula hashes |
|---|---|---:|---:|---:|---:|---:|
| Random | Ubuntu | 131 | 68 | 1 | 131 | 200 |
| Random | macOS | 131 | 68 | 1 | 131 | 200 |
| Planted | Ubuntu | 200 | 0 | 0 | 200 | 200 |
| Planted | macOS | 200 | 0 | 0 | 200 | 200 |

No SAT model failed verification. The single Random UNKNOWN per runner remains UNKNOWN and is not recoded as UNSAT. No timeout or infrastructure-failure outcomes were recorded in the raw experiment rows; all four matrix jobs completed successfully. Planted formulas are SAT by construction and must not be interpreted as estimates of natural random-3-SAT satisfiability probability.

## Artifact inventory

| Family | Runner | Raw rows | Structure rows | Scaling rows | Fit rows | Experiment summary rows |
|---|---|---:|---:|---:|---:|---:|
| Random | Ubuntu | 200 | 200 | 62 | 16 | 20 |
| Random | macOS | 200 | 200 | 62 | 16 | 20 |
| Planted | Ubuntu | 200 | 200 | 40 | 8 | 20 |
| Planted | macOS | 200 | 200 | 40 | 8 | 20 |

All four artifacts contain raw data, structure, scaling, fit, experiment-summary, and environment metadata files.

## Cross-runner reproducibility audit

For each family, Ubuntu and macOS were compared row-for-row after excluding only `runtime_ms`:

- All 200 formula SHA-256 values match exactly.
- Family, variables, clauses, ratio, k, instance index, seed, status, decisions, propagations, and model-verification fields match exactly.
- All 200 structure rows match exactly after excluding runtime; all structural metric columns match.
- Scaling CSVs match exactly.
- Fit CSVs match exactly.
- Experiment summary rows have identical solver-work statistics and confidence intervals; runtime measurements and runtime confidence intervals are intentionally runner-specific.

The runners used different environments (Ubuntu x86_64 / Python 3.12.16 and macOS ARM64 / Python 3.12.10). Runtime values are therefore retained separately and are not pooled or interpreted as algorithmic complexity evidence.

## Analysis and uncertainty

The workflow generated outcome-stratified scaling summaries and both power-law (log-log) and exponential (log-linear) fit diagnostics. Random produced 16 fit rows and planted produced 8 fit rows. Fits requiring at least three distinct positive size points are guarded by the analysis implementation; insufficient groups are reported rather than forced into a regression. UNKNOWN observations remain visible in outcome counts and are excluded from completed-solve fits.

Per-cell experiment summaries include medians, p90 values, and 95% confidence intervals for median runtime, decisions, and propagations. Fit rows report sample points, fitted parameters, R-squared, and log-space residual RMSE. Confidence intervals for fitted slopes/rates are not currently bootstrapped; this remains a limitation for interpreting model-parameter uncertainty.

## CI audit

All four jobs in CI run #47099947126 succeeded:

- Python tests.
- C++ build, tests, and benchmark on Ubuntu.
- C++ build, tests, and benchmark on macOS.
- Structured pigeonhole benchmark smoke test.

All four Phase 5 matrix jobs also succeeded: random and planted on both Ubuntu and macOS.

## Interpretation limits

These results establish deterministic cross-runner agreement for the generated formulas and the recorded solver-work counters under this implementation and configuration. They do not establish a universal SAT threshold, a worst-case lower bound, P = NP, or P != NP. Finite-range regression fits are descriptive only; decision and propagation counts are implementation-specific, and wall-clock timing is environment-dependent.

## Reproduction

Open the [Phase 5 workflow run](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47099947185) and download the four artifacts named `phase-5-{random|planted}-{ubuntu-latest|macos-latest}-47099947185`. The exact source commit and environment details are recorded in each `metadata.json`.
