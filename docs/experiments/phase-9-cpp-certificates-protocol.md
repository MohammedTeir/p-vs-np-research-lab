# Phase 9 protocol — certified C++ runs at larger n (preregistered)

**Status: frozen before data collection.** The commit that adds this file precedes the commit that adds any Phase 9 matrix result. Any deviation must be recorded in the results report, with a reason. The pilot measurements that informed the design (one n = 200 instance; fuzzing; PHP 2–8) are listed in §6 and are not part of the matrix.

## 1. Questions

- **Q9.1 (correctness).** Does every UNSAT answer of the C++ solver (`pnp_cpp`, two watched literals, majority-polarity branching) on the matrix below carry a tree-like resolution refutation accepted by the Python checker? And does every SAT answer carry a verified model?
- **Q9.2 (descriptive scaling).** For this solver on uniform random 3-SAT at density 4.26, how does the population median of decisions grow for n ∈ {20, 40, …, 200}? The estimators are the Phase 8 ones, applied to all outcomes with censoring.
- **Q9.3 (certificates).** How do certificate length and maximum clause width grow with n? Does every certificate satisfy the proven size bound (lines ≤ m + P + N_d)?
- **Q9.4 (planted bias, repeat of H8.2 for a polarity-reading solver).** Does the naive planted generator's literal–witness bias (13/24, audit A-07) make instances easier for the C++ solver, whose branching reads literal polarity?

## 2. Design (fixed)

| Parameter | Value |
|---|---|
| Solver | `build/pnp_cpp` (Release), `solve --max-decisions B --certificate FILE` |
| Families | `random`, `planted`, `planted-balanced` (formulas generated in Python by `generate_family`) |
| Density | 4.26 |
| n | 20, 40, 60, 80, 100, 120, 140, 160, 180, 200 |
| Instances per cell | 50 |
| Base seed | 20261205 |
| Decision budget B | 5 000 000 |
| Seed schedule | `matrix_tasks` (identical to `run_experiment_matrix`), one invocation per family (family index 0) |
| Workers | 2 parallel processes (memory: one n = 200 certificate needs about 4.6 GB in the Python checker) |

Commands:

```bash
for fam in random planted planted-balanced; do
  python -m pnp_lab.cpp_certificates matrix --binary build/pnp_cpp --families $fam \
    --vars 20,40,60,80,100,120,140,160,180,200 --ratios 4.26 --instances 50 \
    --base-seed 20261205 --max-decisions 5000000 --jobs 2 --out results/phase-9/$fam-raw.csv
done
pnp-lab scaling-analyze --input results/phase-9/*-raw.csv --out results/phase-9/analysis.json
```

The Lean checker is not available in the local environment. It is run in CI on a smaller matrix (n ≤ 120, 10 instances per n, base seed 9) and on PHP 2–8. Its full-matrix use is deferred and reported as a limitation.

## 3. Estimators (fixed)

Exactly those of the Phase 8 protocol §3: censored cell medians with the identification rule; order-statistic CIs (ranks 18 and 33 of 50); power and exponential fits to cell medians with log-RMSE, leave-largest-out error (here at n = 200), and a 2 000-replicate within-size bootstrap (seed 0); per-n balanced/naive log ratio with a 2 000-replicate bootstrap (seed 0 + n).

## 4. Hypotheses and decision rules (fixed)

- **H9.1 (correctness; a falsifiable claim about the implementation).** 100 % of UNSAT outcomes are certified, and 100 % of SAT outcomes are model-verified. A single failure falsifies it and must be reported, together with the instance.
- **H9.2 (descriptive).** For `random` at 4.26, the exponential model has both lower in-sample log-RMSE and smaller absolute holdout error at n = 200 than the power law. As in Phase 8, this is a statement about the better summary of ten finite points from one implementation, not an asymptotic claim.
- **H9.3 (proven; checked).** Every certificate has at most m + P + N_d lines (Phase 7 size proposition). The runner aborts on a violation.
- **H9.4 (experimental, directional).** At n = 200, median decisions of `planted-balanced` exceed those of `planted`, and the 95 % bootstrap CI of the log ratio lies entirely above 0. *Falsified* if the CI contains or lies below 0. Rationale: the C++ solver branches on the majority polarity. Under the naive generator, a literal agrees with the witness with probability 13/24, so majority polarity points towards the witness more often. Whether this is enough to change the median is genuinely uncertain.

## 5. Reporting rules

Report every cell, including unidentified medians and censored runs. Report C++ and Python solver results separately: they use different branching rules and are not pooled. No fitted parameter is called a complexity exponent. No statement about P vs NP.

## 6. Pilot measurements (before freezing; not matrix data)

- Fuzzing, 3 000 random formulas with n ≤ 9: brute-force agreement; identical counters with and without certificate production; 2 190 UNSAT certificates accepted.
- PHP 2–8 certified (PHP 8: 79 970 lines).
- One random instance at n = 200 (seed 7202, not a matrix seed): UNSAT, 366 440 decisions, 4 255 167 certificate lines (5 280 549 generated), maximum width 44, 13.7 s solve time, 60 s including the Python check.
