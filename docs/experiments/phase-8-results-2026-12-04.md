# Phase 8 results — censoring-aware, outcome-unconditional scaling (2026-12-04)

Protocol: [phase-8-scaling-protocol.md](phase-8-scaling-protocol.md), frozen in commit "docs(phase-8): preregister …", which precedes all data commits. **No deviations from the protocol.**

Environment: Linux x86_64 container, 4 cores, Python 3.13. Three families run in parallel processes; seeds and counters are deterministic. Raw data, the analysis JSON and the certification table are in `results/phase-8/`. Re-running `scaling-analyze` reproduces `analysis.json` byte for byte.

## 1. Verification of every outcome

| Family | Instances | SAT (model verified) | UNSAT (certificate verified) | UNKNOWN |
|---|---:|---:|---:|---:|
| random (3 densities) | 1 350 | 740 / 740 | 610 / 610 | 0 |
| planted | 450 | 450 / 450 | 0 | 0 |
| planted-balanced | 450 | 450 / 450 | 0 | 0 |

All 2 250 outcomes carry an independently checked witness: a satisfying assignment or a Phase 7 resolution refutation (largest: 37 924 lines). With budget 20 000 there is **no censoring**, so the censoring machinery was not exercised by this matrix; it matters for the Phase 5 re-analysis (§5). *(Experimentally observed.)*

## 2. Cell medians of decisions (all outcomes; 95 % order-statistic CI, ranks 18 and 33 of 50)

| n | random 3.0 | random 4.26 | random 5.0 | planted 4.26 | planted-balanced 4.26 |
|---:|---|---|---|---|---|
| 20 | 4 [4, 5] | 7 [6, 8] | 8 [7, 8] | 5.5 [5, 7] | 5 [4, 7] |
| 30 | 6 [6, 7] | 10.5 [8, 13] | 13.5 [11, 15] | 8 [7, 10] | 7.5 [6, 9] |
| 40 | 7.5 [7, 9] | 23.5 [16, 26] | 23 [20, 28] | 11 [9, 15] | 12 [9, 16] |
| 50 | 9 [8, 10] | 40 [28, 57] | 35 [31, 42] | 17.5 [14, 25] | 22 [16, 27] |
| 60 | 10 [9, 11] | 67.5 [38, 80] | 64 [57, 70] | 33.5 [21, 44] | 27.5 [15, 35] |
| 70 | 11 [10, 12] | 118 [90, 159] | 111.5 [93, 125] | 61 [36, 115] | 44.5 [28, 87] |
| 80 | 13 [12, 15] | 237.5 [173, 335] | 161.5 [138, 181] | 84 [53, 124] | 114 [76, 141] |
| 90 | 14 [13, 15] | 383 [290, 447] | 229 [206, 266] | 84 [59, 123] | 130.5 [77, 188] |
| 100 | 16 [14, 17] | 552.5 [343, 693] | 410.5 [360, 477] | 113 [76, 190] | 215.5 [102, 378] |

SAT fraction for random at 4.26: between 0.48 and 0.68 per cell (it was 0.62 at n = 100).

## 3. Descriptive fits (2 000 within-size bootstrap replicates; no unidentified replicates)

| Stratum | power slope b [95 % CI] | power log-RMSE | exp. rate c [95 % CI] | exp. log-RMSE | holdout error at n=100 (power / exp.) |
|---|---|---:|---|---:|---|
| random 3.0 | 0.821 [0.670, 0.838] | **0.030** | 0.0156 [0.0129, 0.0160] | 0.100 | **−0.042** / +0.133 |
| random 4.26 | 2.835 [2.676, 2.946] | 0.302 | 0.0566 [0.0535, 0.0591] | **0.093** | −0.470 / **+0.252** |
| random 5.0 | 2.448 [2.377, 2.536] | 0.251 | 0.0488 [0.0473, 0.0506] | **0.071** | −0.559 / **+0.037** |
| planted 4.26 | 2.062 [1.865, 2.264] | 0.240 | 0.0408 [0.0366, 0.0451] | **0.192** | **−0.109** / +0.426 |
| planted-balanced 4.26 | 2.383 [2.136, 2.624] | 0.324 | 0.0481 [0.0428, 0.0532] | **0.132** | −0.568 / **+0.042** |

Holdout errors are log(predicted) − log(observed) at n = 100 for a fit to n ≤ 90. Bold marks the smaller value in each comparison.

Note: for random 3.0 the point slope 0.821 lies near the top of its percentile interval. Medians of small integer counts are discrete, so the bootstrap distribution is lumpy, and percentile intervals for such statistics can be off-centre. Read these CIs as rough.

## 4. Hypotheses

- **H8.1 — supported (descriptive).** For random 3-SAT at density 4.26, the exponential model has lower in-sample log-RMSE (0.093 vs 0.302) and smaller absolute holdout error (0.252 vs 0.470) than the power law. The same holds at density 5.0. At density 3.0 the opposite holds: the power law with slope ≈ 0.8 fits better. **Limits:** nine sizes up to n = 100 from one implementation. An exponential with rate 0.057 and a polynomial of moderate degree differ by less than the sampling noise over this range, as the overlapping holdout errors show. Nothing here is a statement about asymptotic running time, about other algorithms, or about P vs NP. For established theory on the same distribution, see literature note C4 (Chvátal–Szemerédi): resolution, and hence any DPLL, needs 2^{Ω(n)} steps w.h.p. on random 3-CNF above a density threshold. That theorem, not this fit, is the source of any exponential claim.
- **H8.2 — not supported (preregistered rule).** At n = 100 the log ratio of medians (balanced / naive) is +0.646, i.e. a ratio of about 1.9, but its 95 % bootstrap CI [−0.167, 1.334] contains 0. Across n the point estimates change sign (negative at n = 20, 30, 60, 70; positive elsewhere), and every CI contains 0. The data do **not** show that the naive generator's 13/24 literal bias makes instances easier for the True-first Python solver at these sizes. The point estimates grow at n ≥ 80, which is a reason to repeat with more instances, not a finding. The C++ solver, which branches on majority polarity, was not tested.
- **H8.3 — proven, sanity-checked.** Proposition B (agreement exactly 1/2). Empirical agreement over 345 000 literals: balanced 0.5000, naive 0.5415 (predicted 13/24 = 0.5417).

## 5. Q3 — the archived Phase 5 data, re-analysed

Source: `results/phase-8/phase-5-reanalysis.json` (random and planted, Ubuntu artifact; budget 2 000; 10 instances per cell, CI ranks 2 and 9).

| random, density | Phase 5 (outcome-conditioned) slope | Phase 8 estimator on the same data: slope [95 % CI] | Phase 8 new data (50 per cell, n = 20…100 in steps of 10) |
|---|---|---|---|
| 3.0 | SAT 0.949 | 0.949 [0.740, 1.223] | 0.821 [0.670, 0.838] |
| 4.0 | SAT 1.416; UNSAT 1.936 (3 points of 1–2 instances) | 1.650 [0.884, 2.452] | — |
| 4.26 | SAT 2.406; UNSAT 2.808 | 2.510 [2.229, 2.893] | 2.835 [2.676, 2.946] |
| 5.0 | UNSAT 2.493 | 2.545 [2.312, 2.770] | 2.448 [2.377, 2.536] |

Findings *(experimentally observed)*:
1. The outcome-conditioned Phase 5 slopes bracket the unconditional estimate (SAT below, UNSAT above at 4.26). This is the expected effect of conditioning: UNSAT instances near the threshold are harder for DPLL than SAT ones, and the split changes the population at each n. Neither conditioned slope estimates the unconditional quantity.
2. With 10 instances per cell, the unconditional slope CIs are wide (width ≈ 0.66 at 4.26 and ≈ 1.57 at 4.0). At density 4.0 the single censored run at n = 100 made 4 of 2 000 bootstrap replicates unidentified, a small effect that was reported rather than hidden.
3. Under both estimators, the qualitative ranking of densities by growth (3.0 slowest; 4.26 and 5.0 fastest) is unchanged. The Phase 5 report's own interpretation limits were appropriate. What changes is that its fitted parameters should not be read as estimates of any fixed population quantity. The Phase 8 numbers replace them.

## 6. Adversarial review

- *Is "no censoring" hiding a problem?* No. It is a design outcome: the budget of 20 000 is more than 10 times the largest decision count of any single instance (1 925; the largest cell median is 552.5). The censoring code is covered by unit tests and was exercised on the Phase 5 data.
- *Does the bootstrap ignore dependence?* Instances are independent by construction (distinct seeds), and sizes are fixed by design, so resampling within sizes is appropriate. The bootstrap captures only instance sampling variance; it does not capture model misspecification.
- *Multiple comparisons in H8.2:* nine per-n intervals were computed, but the preregistered decision used only n = 100. No per-n result is claimed.
- *Could the solver have a size-dependent bug that changes medians?* Every one of the 2 250 outcomes is independently verified (§1), so outcome correctness is not in question. The work counters are instrumented in the solver itself and are not independently verified.

## 7. Not established

Asymptotic growth rates, lower bounds for SAT, hardness of planted distributions in general, or anything about P vs NP.
