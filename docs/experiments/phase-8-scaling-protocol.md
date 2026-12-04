# Phase 8 protocol — censoring-aware, outcome-unconditional scaling (preregistered)

**Status: frozen before data collection.** The commit that adds this file precedes the commit that adds any Phase 8 result. Any deviation must be recorded in the results report, with a reason.

## 1. Questions

- **Q1.** For the reference Python DPLL (`pnp_lab.solver.solve`) on uniform random 3-SAT, how does the *population median* of decisions per instance change with n ∈ {20, 30, …, 100} at clause densities 3.0, 4.26 and 5.0, when estimated over *all* instances, with budget-censored runs treated as right-censored?
- **Q2.** Does the naive planted generator's literal–witness bias (13/24; audit A-07) make instances easier for this solver than a literal-unbiased planted generator at density 4.26?
- **Q3.** How do the Phase 5 conclusions change when the archived Phase 5 data are re-analysed with the Phase 8 estimators?

## 2. Why the Phase 5 method is replaced (audit A-06)

1. *Outcome conditioning.* Splitting by SAT/UNSAT selects on a random property of the formula. P(SAT) at fixed density depends on n, so the conditional populations change with n.
2. *Censoring.* Dropping UNKNOWN runs removes the hardest instances and biases medians downwards, more so at larger n.
3. *Tiny cells.* Phase 5 fits used medians of 1–3 instances.

## 3. Estimators (fixed)

- **Cell median.** Sample median over all instances in the cell. An UNKNOWN run counts as a lower bound equal to the budget, ordered above every completed run. This order is valid for the decision counter, because a completed run never exceeds the budget. The median is reported as *not identified* if it falls on a censored observation. Implemented in `pnp_lab.censored.censored_median`.
- **Cell CI.** Distribution-free order-statistic interval [X_(l), X_(n−l+1)] with coverage ≥ 95 % for continuous data (conservative under ties). For n = 50: ranks 18 and 33. An endpoint on a censored value is reported as unbounded.
- **Scaling fits (descriptive).** Within each (family, density) stratum, two models are fitted to the cell medians: log median = a + b·log n (power law) and log median = a + c·n (exponential). We report in-sample log-RMSE, a leave-largest-out prediction error at n = 100, and 95 % percentile-bootstrap CIs for b and c. Each bootstrap replicate resamples instances with replacement within each n (2 000 replicates, seed 0); replicates with an unidentified median are counted and reported.
- **Q2 comparison.** Per n, the log ratio of median decisions (balanced / naive), with a 95 % percentile-bootstrap CI from independent resampling of the two samples (2 000 replicates, seed 0 + n).

## 4. Design (fixed)

| Parameter | Value |
|---|---|
| Families | `random`; `planted` (naive single-flip); `planted-balanced` (q = 1/2) |
| Densities | random: 3.0, 4.26, 5.0. Both planted families: 4.26 |
| n | 20, 30, 40, 50, 60, 70, 80, 90, 100 |
| Instances per cell | 50 |
| Base seed | 20261204 |
| Decision budget | 20 000 |
| Seed schedule | `run_experiment_matrix`, one invocation per family (family index 0) |
| Clauses | m = round(n · density) |

Commands (one per family, run in parallel):

```bash
pnp-lab experiment --vars 20,30,40,50,60,70,80,90,100 --ratios 3.0,4.26,5.0 --seeds-per-group 50 \
  --base-seed 20261204 --families random --max-decisions 20000 \
  --out results/phase-8/random-raw.csv --summary-out results/phase-8/random-summary.csv
pnp-lab experiment ... --ratios 4.26 --families planted          --out results/phase-8/planted-raw.csv ...
pnp-lab experiment ... --ratios 4.26 --families planted-balanced --out results/phase-8/planted-balanced-raw.csv ...
pnp-lab scaling-analyze --input results/phase-8/*-raw.csv --out results/phase-8/analysis.json
pnp-lab certify-experiments --input results/phase-8/random-raw.csv --max-decisions 20000 \
  --out results/phase-8/random-unsat-certification.csv
```

Every SAT outcome is model-checked (existing pipeline). Every UNSAT outcome is certified with a Phase 7 resolution refutation.

## 5. Hypotheses and decision rules (fixed)

- **H8.1 (descriptive).** For random 3-SAT at density 4.26, the exponential model has both lower in-sample log-RMSE and smaller absolute holdout error at n = 100 than the power-law model. *Whatever the outcome, this is a statement about which curve better summarises nine finite points from one implementation. It is not an asymptotic claim.* At these sizes an exponential and a high-degree polynomial are not reliably distinguishable, and the report must say so.
- **H8.2 (experimental, directional).** At density 4.26, median decisions of `planted-balanced` exceed those of `planted` at n = 100, with the 95 % bootstrap CI of the log ratio entirely above 0. *Falsified* if the CI contains or lies below 0. Rationale for genuine uncertainty: the Python solver branches True-first and does not read polarity, so the witness leak may not help it. The C++ solver's majority-polarity rule is not tested here.
- **H8.3 (proven project-specific, Proposition B).** The balanced generator's literal–witness agreement is exactly 1/2 for every q. *Proof:* the accepted distribution of j = #agreeing literals is ∝ C(3, j)·p_j = (3, 3q, 1 − q) for j = 1, 2, 3. Its mean is (3 + 6q + 3 − 3q)/(4 + 2q) = 3/2. Acceptance depends only on j, which is symmetric in the positions, so each position agrees with probability 1/2. Acceptance also does not depend on variable identities, so the accepted variable triple remains uniform. ∎ The run reports the empirical agreement as a sanity check.

## 6. Reporting rules

- Report every cell, including cells whose medians are not identified. Do not drop strata.
- Outcome-conditioned tables may appear only as secondary, labelled descriptions.
- No fitted parameter is called a complexity exponent. No statement about P vs NP.

## 7. Q3 — re-analysis of archived Phase 5 data

Apply `scaling-analyze` to `results/phase-5/run-47099947185/{random,planted}-ubuntu-latest/*-raw.csv` (budget 2 000, 10 instances per cell), and report the medians and fits next to the Phase 5 outcome-conditioned ones. With n = 10 per cell, the order-statistic CI uses ranks 2 and 9 (coverage ≈ 97.9 %).
