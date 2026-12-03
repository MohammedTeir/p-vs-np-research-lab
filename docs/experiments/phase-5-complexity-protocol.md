# Phase 5 — Complexity Analysis Protocol

## Status
**Protocol v1 was frozen before the main run.** The predeclared full matrix completed successfully on Ubuntu and macOS; see [Phase 5 full scaling results](phase-5-results-2026-12-03.md) for the audit.

## Objective
Measure how the current deterministic Python DPLL implementation's solver work changes across controlled SAT formula families and sizes. This is an empirical algorithm study, not a proof of an asymptotic upper or lower bound.

## Scope and strata
Keep these strata separate:
- Random 3-SAT at fixed clause/variable ratios.
- Planted 3-SAT at the same nominal sizes and ratios (SAT by construction).
- Pigeonhole CNF at explicitly recorded pigeon/hole dimensions (structured family; do not treat it as 3-SAT or pool it with ratio-based experiments).

For random and planted 3-SAT, use matched variable counts, ratios, seed schedules, solver revision, and decision budgets. Analyze SAT and UNSAT observations separately. Planted SAT outcomes are a generator invariant, not a random-SAT satisfiability-rate estimate.

## Candidate matrix
The initial candidate matrix reuses Phase 4's reproducible generator design:
- Variables: 20, 40, 60, 80, 100.
- Clause/variable ratios: 3.00, 4.00, 4.26, 5.00.
- Independent formulas per family/size/ratio cell: 10.
- Base seed: 20261203 (Phase 5-specific; record the exact generated seed for every formula).
- Decision budget: 2,000 per formula.
- Families: random and planted, executed and analyzed independently.

This was the predeclared candidate matrix. The bounded smoke run validated the pipeline before the full matrix was launched. The full-run results are reported separately; the selected sizes and sample counts do not establish asymptotic behavior.

## Required raw fields
Preserve one row per generated formula with:
- Formula identity: family, variables, clauses, k, ratio, instance index, seed, canonical DIMACS SHA-256.
- Solver identity: source commit, implementation/language, solver configuration, decision budget.
- Outcome: SAT, UNSAT, UNKNOWN, timeout, or infrastructure failure as distinct states.
- Work: decisions and propagations (plus any later-added counters with explicit definitions).
- Timing: runtime and runner metadata, retained as environment-specific observations.
- SAT verification: whether every returned SAT assignment passed the independent verifier.
- Structure: literal occurrences, clause-width distribution, unit/binary/empty clause counts, variable occurrence distribution, polarity balance, and primal-graph density.

## Structural metric definitions
- Literal occurrences L: sum of clause widths, counting repeated literals as occurrences.
- Clause-width histogram: number of clauses of each width, including empty clauses.
- Variable occurrence degree: number of literal occurrences of a variable, regardless of sign; the output histogram includes all declared variables, including degree-zero variables.
- Polarity imbalance: |positive occurrences - negative occurrences| / L; define as 0 when L = 0.
- Primal graph: variables are vertices; two distinct variables are adjacent if they occur together in at least one clause. Density is 2E/(n(n-1)); define as 0 for n < 2.
- Declared but unused variables remain part of n and have degree zero.

## Analysis plan
1. Validate provenance, unique formula hashes within each generated set, exact parameter/seed consistency, and SAT model verification.
2. Publish SAT/UNSAT/UNKNOWN counts for every family/size/ratio cell.
3. Summarize decisions and propagations by family, ratio, variable count, and conclusive outcome. Keep UNKNOWN counts visible; do not include budget-censored UNKNOWN work as completed-solve observations in log-log fits.
4. Report per-cell median, quantiles, and uncertainty. The formula is the sampling unit; repeated measurements of one formula are not independent formulas.
5. Fit two descriptive models to positive median work-counter values across at least three distinct variable counts: a power-law model using log-log regression and an exponential model using log-linear regression. Report each model's parameters, R-squared, point count, and log-space residual RMSE. Both models use log(work) as the response, so their diagnostics can be compared within the same dataset; neither fitted model proves an asymptotic bound. Do not label a fitted parameter as a proven complexity exponent.
6. Keep runtime summaries stratified by runner and execution. Never treat cross-runner timing differences as algorithmic complexity.
7. Examine structural metrics as correlates, not causal explanations. Avoid univariate claims when size, density, and family are confounded.

## Mathematical interpretation
For a CNF formula with n variables and L literal occurrences, a complete assignment can be checked in O(n + L) time (or O(L) when the assignment representation is already available). This establishes SAT verification in polynomial time and SAT membership in NP.

A basic DPLL procedure can branch on variables and, in the worst case, explore an exponential search tree with up to 2^n leaves. This is a broad worst-case upper-bound intuition for exhaustive branching, not a lower bound for all SAT algorithms and not a claim that every instance takes exponential time. Unit propagation and pure-literal elimination can prune large portions of the tree. The implementation's repeated full-clause scans add polynomial per-node overhead; exact implementation costs depend on representation and propagation strategy.

SAT is NP-complete. A polynomial-time algorithm for SAT would imply P = NP. Slow observed runs, exponential-looking finite plots, or solver decision counts cannot prove P != NP.

## Exclusion and censoring rules
- UNKNOWN caused by a decision budget is right-censored with respect to solver work; keep it in outcome counts but exclude it from completed-solve runtime/work fits.
- Timeouts and process crashes are infrastructure/solver failures, not UNSAT.
- Invalid formulas or failed SAT verification invalidate the affected run and require investigation; do not silently drop them.
- If a cell has fewer than three distinct variable sizes with valid positive medians, do not fit a log-log slope.
- If a status class is absent in a cell, report it as absent rather than synthesizing a zero-valued observation.

## Reproduction
The Phase 5 analysis primitives live in `python/pnp_lab/complexity.py` and are covered by `tests/test_complexity.py`. The analysis compares a power-law fit (log-log) with an exponential fit (log-linear), and records both residual diagnostics. The variable-occurrence histogram includes declared-but-unused variables as degree-zero entries. Run the experiment matrix, then rebuild and verify formula hashes while generating structure/scaling tables:

```bash
pnp-lab experiment --vars 20,40,60,80,100 --ratios 3.0,4.0,4.26,5.0 \\
  --seeds-per-group 10 --base-seed 20261203 --families random \\
  --max-decisions 2000 --out results/phase-5-random-raw.csv \\
  --summary-out results/phase-5-random-summary.csv
pnp-lab complexity-analyze --input results/phase-5-random-raw.csv \\
  --structure-out results/phase-5-structure.csv \\
  --scaling-out results/phase-5-scaling.csv \\
  --fits-out results/phase-5-fits.csv
```

The [Phase 5 Complexity Scaling workflow](../../.github/workflows/phase-5-scaling.yml) runs a bounded two-size smoke matrix on phase-branch pushes and exposes the full candidate matrix through manual dispatch. It runs random and planted families separately on Ubuntu and macOS, and uploads raw data, formula structure, scaling summaries, fits, and metadata.


## Smoke validation — workflow run #47099704606

The bounded push-triggered smoke matrix completed successfully on Ubuntu for both families, using variables 20 and 40, ratios 3.00 and 4.26, two independent formulas per cell, base seed 20261203, and a 2,000-decision budget.

- Random: 8 raw formulas; all 8 returned SAT and their SAT models were verified.
- Planted: 8 raw formulas; all 8 returned SAT and their SAT models were verified, as expected for planted instances.
- Each family produced 8 formula-structure rows, 8 outcome-stratified scaling rows, and 4 fit rows.
- All four fit rows were correctly marked `insufficient_positive_sizes`: a two-size smoke test must not produce a log-log or log-linear fit.
- Both artifacts retain raw CSV, Phase 5 experiment summary CSV, structure CSV, scaling CSV, fit CSV, and environment metadata.
- The Python test suite passed inside the workflow before running the matrix.

This smoke sample is a pipeline check only. Its SAT outcomes and two sizes are not used as Phase 5 scaling evidence. The full candidate matrix remains pending.


## Full matrix results — workflow run #47099947185

The predeclared full matrix completed successfully on both Ubuntu x86_64 and macOS ARM64. CI run #47099947126 also completed successfully on all four jobs. The full audit, including artifact inventory and cross-runner comparisons, is documented in [Phase 5 full scaling results](phase-5-results-2026-12-03.md).

- Random, each runner: 200 formulas; 131 SAT, 68 UNSAT, 1 UNKNOWN; all 131 SAT models independently verified.
- Planted, each runner: 200 formulas; all 200 SAT and independently verified.
- Formula hashes, seeds, dimensions, outcomes, decisions, propagations, and model-verification flags match exactly across runners for each family.
- Structural metrics, scaling CSVs, and fit CSVs also match exactly after excluding runtime from structural-row comparisons.
- Runtime and its confidence intervals remain runner-specific and are not pooled.
- Per-cell medians, p90 values, and 95% confidence intervals are present in experiment summaries. Regression coefficient confidence intervals are not currently bootstrapped and remain a stated limitation.
- UNKNOWN remains separate from UNSAT and is excluded from completed-solve fits. No timeout or infrastructure-failure rows were recorded.

These finite experiments provide reproducibility and descriptive algorithm measurements only; they do not prove P = NP or P != NP.
