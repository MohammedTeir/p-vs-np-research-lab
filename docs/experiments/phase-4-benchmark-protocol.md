# Phase 4 — Benchmark Protocol

## Research objective
Characterize the behavior of the current Python DPLL reference solver across independently generated random and planted 3-SAT instances. The protocol is designed to make each observation traceable and repeatable. It is not a complexity proof and does not establish a general SAT phase-transition result.

## Default matrix
- Families: random 3-SAT and planted 3-SAT, analyzed separately.
- Variable counts: 20, 40, 60, 80, 100.
- Clause/variable ratios: 3.00, 4.00, 4.26, 5.00.
- Independent instances per family/size/ratio cell: 10.
- Base seed: 20261202.
- Decision budget: 2,000 per solve.
- One solve per generated formula. Independent formulas, not repeated timings of one formula, are the statistical sampling unit.

This produces 200 instances per family and 400 total (5 variable counts × 4 ratios × 10 independent formulas). The 4.26 ratio is a reference point commonly studied for random 3-SAT; it is not a universal threshold and must not be interpreted as one.

## Reproduction

```bash
python -m pip install -e ".[dev]"
pnp-lab experiment --vars 20,40,60,80,100 --ratios 3.0,4.0,4.26,5.0 \
  --families random,planted --seeds-per-group 10 --base-seed 20261202 \
  --max-decisions 2000 --out results/phase-4-raw.csv \
  --summary-out results/phase-4-summary.csv
```

For a quick smoke test, use `--vars 20,40 --ratios 3.0,4.26 --seeds-per-group 2`.

## Required records
Preserve the raw per-instance CSV. Each row retains family, variable count, clause count, ratio, k, instance index, deterministic seed, SHA-256 of a canonical DIMACS serialization of the exact generated formula, solver status, runtime, decisions, propagations, and SAT-model verification. Preserve the summary CSV alongside it; never replace raw observations with aggregate tables.

The workflow artifact also records source commit, Python version, operating system, runner image, UTC execution time, and all experiment parameters. If a run is repeated on another machine, treat it as a separate environment rather than pooling raw runtimes without qualification.

## Outcome handling
- SAT: independently verify every returned assignment.
- UNSAT: retain only when the solver returns a conclusive UNSAT result.
- UNKNOWN: retain as UNKNOWN when the decision budget is exhausted.
- Timeout or process failure: record as infrastructure/solver failure, never recode as UNSAT.
- Planted instances are satisfiable by construction. Their SAT outcomes must not be pooled with random-instance SAT rates.

## Analysis rules
1. Compare cells only within the same family, variable count, ratio, solver version, and decision budget.
2. Report SAT, UNSAT, and UNKNOWN counts together. If UNKNOWN exists, SAT count divided by all instances is only the observed SAT-return rate, not a satisfiability-probability estimate. The summary column is named `sat_return_rate` to make that distinction explicit.
3. Report median and P90 runtime and work counters. Preserve per-instance observations for independent review.
4. Keep random and planted distributions separate.
5. Runtime is affected by host load and hardware. Work counters are solver-specific and are not direct measures of asymptotic complexity.
6. Do not infer worst-case complexity, a universal threshold, or P versus NP from this finite generated sample.



## Structured instance family — pigeonhole principle

Added a deterministic pigeonhole CNF generator, separate from the random/planted 3-SAT matrix. For p pigeons and h holes, Boolean variable x[p,h] means pigeon p occupies hole h. Clauses enforce at least one hole per pigeon, at most one hole per pigeon, and at most one pigeon per hole. The formula is satisfiable exactly when p <= h; the default generator dimension h = p - 1 therefore produces a known-UNSAT family. The encoding uses p × h variables and has a different structural scaling from fixed-ratio random 3-SAT, so its results must be reported in a separate suite rather than pooled into the 3-SAT ratio matrix.

The generator returns both the clauses and variable count, uses deterministic variable numbering, and validates positive dimensions. Tests cover a satisfiable 2-pigeon/2-hole instance, an unsatisfiable 3-pigeon/2-hole instance, deterministic output, and literal bounds.

## Statistical uncertainty — bootstrap confidence intervals

The summary CSV reports percentile-bootstrap 95% confidence intervals for the median runtime, decisions, and propagations in every family/size/ratio cell. Each interval is computed by resampling the independent formula-level observations with replacement, drawing a bootstrap sample of the same size as the cell, and recalculating its median. The implementation uses 2,000 resamples and a deterministic seed derived from the cell identity and metric, so rerunning the same raw observations produces identical intervals.

The sampling unit is the generated formula, not an individual solver timing. The Phase 4 matrix runs one solve per formula; do not treat repeated measurements of the same formula as independent samples. With only 10 formulas per cell by default, intervals can be coarse and unstable. They quantify sampling uncertainty under the observed generator/cell and do not account for generator misspecification, solver implementation bias, host-to-host variation, or other systematic effects. A narrow interval is not evidence of a general complexity result. For runtime in particular, collect repeated independent runs across machines before making hardware-independent claims.

## Acceptance checklist
- [x] Clean-checkout reproduction succeeds (CI and all four benchmark matrix jobs install from a fresh checkout and pass).
- [x] Raw and summary CSV artifacts are uploaded and retained (four family/runner artifacts verified in workflow run #47094357026).
- [x] Environment and parameter metadata are attached to the run.
- [x] All SAT models pass the independent verifier.
- [x] UNKNOWN counts are retained and reported.
- [x] Random and planted results are analyzed separately.
- [x] Report includes limitations and exact workflow/source commit.
- [x] Default matrix repeated on Ubuntu x86_64 and macOS ARM64; formula identities, outcomes, work counters, and timing distributions audited across two executions per environment (initial repeatability check only).


## Dedicated structured benchmark — pigeonhole principle

Run the structured family independently from the random/planted 3-SAT ratio matrix:

```bash
pnp-lab pigeonhole-benchmark --pigeons 2,3,4,5,6,7,8 \
  --hole-offsets=-1,0 --max-decisions 100000 \
  --out results/pigeonhole-raw.csv \
  --summary-out results/pigeonhole-summary.csv \
  --metadata-out results/pigeonhole-metadata.json
```

For each pigeon count p and offset d, the runner generates h = p + d holes. Offset -1 creates the pigeonhole-principle UNSAT instance (p > h); offset 0 supplies a SAT control (p = h). The exact dimensions are retained in every raw row and are never pooled across sizes. Each row records p, h, variable/clause counts, canonical DIMACS SHA-256, solver status, runtime, decisions, propagations, and independent SAT-model verification. UNKNOWN remains a distinct outcome when the decision budget is exhausted.

The dedicated `phase-4-structured-benchmark.yml` workflow accepts bounded dimensions, runs the complete test suite, and uploads raw CSV, dimension-level status counts, and environment/run metadata. The runner records one solve per generated formula; runtime remains an environment-specific observation. This suite is not evidence of general SAT complexity and must not be merged into the 3-SAT ratio summaries.


## Final artifact audit — workflow run #47094357026

All four default-matrix jobs completed successfully on source commit `63790e0aba9e8c2dfcf2e82b49aca83a1f803f3e`. The raw CSV and summary CSV artifacts were downloaded and inspected:

| Family / runner | Rows | SAT | UNSAT | UNKNOWN | Verified SAT models | Unique formula hashes |
|---|---:|---:|---:|---:|---:|---:|
| Random / Ubuntu | 200 | 129 | 69 | 2 | 129 | 200 |
| Random / macOS | 200 | 129 | 69 | 2 | 129 | 200 |
| Planted / Ubuntu | 200 | 200 | 0 | 0 | 200 | 200 |
| Planted / macOS | 200 | 200 | 0 | 0 | 200 | 200 |

For each family, the two runner artifacts match on all 200 formula hashes, seeds, dimensions, statuses, decisions, propagations, and model-verification values. The artifacts contain the expected 20 summary groups per family and retain the per-cell bootstrap intervals.

The CI artifact `phase-4-pigeonhole-smoke` from the same commit was also downloaded and inspected: 10 cases total, comprising five SAT controls and five UNSAT cases; all five SAT models verified. This remains a smoke suite, not a scaling study.

Artifact references: [random/macOS](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47094357026), [random/Ubuntu](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47094357026), [planted/macOS](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47094357026), [planted/Ubuntu](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47094357026), and [pigeonhole smoke artifact](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47094357039).
