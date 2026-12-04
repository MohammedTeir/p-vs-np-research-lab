# Phase 9 results — certified C++ runs up to n = 200 (2026-12-04)

Protocol: [phase-9-cpp-certificates-protocol.md](phase-9-cpp-certificates-protocol.md), frozen in commit 34f0c46, which precedes all matrix data. **No deviations from the protocol.**

Environment: Linux x86_64 container, 4 cores, 15 GB RAM, Python 3.13 runner around `build/pnp_cpp` (Release, GCC). 2 workers. Wall time about 18 minutes for all 1 500 instances. Raw data: `results/phase-9/*-raw.csv`. Re-running `scaling-analyze` reproduces `results/phase-9/analysis.json` byte for byte.

## 1. H9.1 — every outcome verified (supported)

| Family | Instances | SAT (model verified) | UNSAT (certificate accepted by the Python checker) | UNKNOWN |
|---|---:|---:|---:|---:|
| random 4.26 | 500 | 280 / 280 | 220 / 220 | 0 |
| planted 4.26 | 500 | 500 / 500 | — | 0 |
| planted-balanced 4.26 | 500 | 500 / 500 | — | 0 |

The largest certificate has 6 294 616 lines (n = 200). The largest decision count is 523 782, about a tenth of the budget, so **no run was censored**. *(Experimentally observed.)* The Lean checker (`checkFast`, machine-checked soundness) accepted every C++ certificate in the CI smoke matrix (n ≤ 120, 10 instances per n, 28 UNSAT) and PHP 2–8. It was not run locally (no Lean toolchain). **Addendum:** CI run 47392722857 (workflow `lean-full-matrix.yml`) re-solved all 220 UNSAT rows, confirmed that each certificate is byte-identical to the recorded one (SHA-256), and checked each with `pnpcheck`. **220/220 accepted**, 155 s in total, at most 10.7 s for the 6.3 M-line certificate (`results/phase-9/lean-full-matrix.csv`). Every Phase 9 UNSAT result is therefore backed by a checker with a machine-checked soundness proof.

## 2. Cell medians of decisions (all outcomes; 95 % order-statistic CI, ranks 18 and 33 of 50)

| n | random | planted (naive) | planted-balanced |
|---:|---|---|---|
| 20 | 6 [5, 7] | 5 [5, 6] | 5 [4, 6] |
| 40 | 20 [14, 26] | 10 [9, 12] | 11 [9, 13] |
| 60 | 75.5 [38, 100] | 23 [16, 33] | 24 [16, 40] |
| 80 | 152 [80, 218] | 32 [20, 69] | 71 [33, 112] |
| 100 | 698.5 [533, 889] | 47 [24, 92] | 197.5 [108, 396] |
| 120 | 1543 [436, 2863] | 69.5 [39, 193] | 947 [476, 1166] |
| 140 | 5969.5 [3604, 7372] | 377.5 [168, 884] | 2042.5 [775, 3535] |
| 160 | 12950 [6097, 20901] | 763.5 [160, 1458] | 6342 [3147, 13423] |
| 180 | 49369.5 [26122, 64945] | 2581 [1250, 5351] | 21066 [8455, 33672] |
| 200 | 138837.5 [66702, 183535] | 4126.5 [1263, 10904] | 48218 [23533, 81312] |

SAT fraction for random per cell: 0.40–0.76, and 0.50 at n = 200.

These counts are **not comparable** with Phase 8: the C++ solver branches on the most frequent variable with majority polarity, while the Python solver branches on the lowest-index variable, True first.

## 3. H9.2 — descriptive fits (supported)

| Stratum | power slope b [95 % CI] | power log-RMSE | exp. rate c [95 % CI] | exp. log-RMSE | holdout error at n=200 (power / exp.) |
|---|---|---:|---|---:|---|
| random | 4.369 [4.197, 4.486] | 0.948 | 0.0553 [0.0531, 0.0570] | **0.145** | −1.942 / **+0.037** |
| planted | 2.872 [2.640, 3.092] | 0.931 | 0.0378 [0.0345, 0.0409] | **0.388** | −1.706 / **−0.291** |
| planted-balanced | 4.116 [3.943, 4.263] | 1.061 | 0.0530 [0.0506, 0.0552] | **0.192** | −1.887 / **+0.091** |

For random 3-SAT at 4.26, the exponential model is far better on both preregistered criteria. The power-law fit to n ≤ 180 under-predicts the n = 200 median by a factor of about e^1.94 ≈ 7. Over the range n = 20…200, the cell medians grow about 23 000-fold, and log median is close to linear in n. **Limits:** ten points from one implementation, and n ≤ 200. This is still a summary of finite data, not an asymptotic statement. The established result on this distribution is the Chvátal–Szemerédi theorem (literature note C4): every resolution refutation, and hence every DPLL run on an UNSAT instance, is of size 2^{Ω(n)} with high probability above a constant density. The fit is consistent with it, and is not evidence for it.

Note: the exponential rate for random (0.0553) is close to the Phase 8 Python-solver rate (0.0566) despite the different branching rules. With two solvers and n ≤ 200 this is an observation, not a finding.

## 4. H9.3 — certificate size (bound holds; descriptive growth)

Every certificate satisfies lines ≤ m + P + N_d (proven bound; the runner aborts on violation, and none occurred).

| n | UNSAT | median lines | max lines | median max width | median lines / bound | median lines / decisions |
|---:|---:|---:|---:|---:|---:|---:|
| 20 | 12 | 98.5 | 127 | 6 | 0.555 | 9.9 |
| 40 | 14 | 392.5 | 476 | 9 | 0.562 | 11.0 |
| 60 | 21 | 1 277 | 1 880 | 13 | 0.498 | 11.0 |
| 80 | 19 | 3 117 | 7 535 | 18 | 0.445 | 11.0 |
| 100 | 30 | 10 316.5 | 22 046 | 21 | 0.397 | 11.3 |
| 120 | 24 | 32 761 | 80 985 | 26 | 0.352 | 10.7 |
| 140 | 29 | 100 236 | 221 828 | 30 | 0.333 | 11.2 |
| 160 | 24 | 317 035 | 696 242 | 36.5 | 0.305 | 11.1 |
| 180 | 22 | 733 495 | 2 721 795 | 40 | 0.287 | 10.8 |
| 200 | 25 | 2 349 451 | 6 294 616 | 44 | 0.275 | 11.1 |

*(Experimentally observed.)* The certificates grow in proportion to the search: about 11 lines per decision at every n. Pruning removes a growing share of the propagation events (lines/bound falls from 0.56 to 0.28). The maximum width grows roughly linearly, about 0.22·n. That is consistent with the Ben-Sasson–Wigderson width lower bounds for random 3-CNF (literature note C5), but a width *upper* bound from one heuristic does not test those theorems.

## 5. H9.4 — the naive planted bias and a polarity-reading solver (supported)

Log ratio of median decisions, balanced / naive (95 % bootstrap CI):

| n | 20 | 40 | 60 | 80 | 100 | 120 | 140 | 160 | 180 | 200 |
|---|---|---|---|---|---|---|---|---|---|---|
| log ratio | 0.00 | 0.10 | 0.04 | 0.80 | 1.44 | 2.61 | 1.69 | 2.12 | 2.10 | **2.46** |
| CI low | −0.18 | −0.15 | −0.41 | −0.06 | 0.61 | 1.50 | 0.69 | 1.54 | 1.12 | **1.39** |
| CI high | 0.18 | 0.26 | 0.55 | 1.54 | 2.32 | 3.23 | 2.49 | 3.85 | 2.74 | **3.26** |

Preregistered decision at n = 200: log ratio 2.46 (median decisions about 11.7 times higher for balanced instances), with a CI of [1.39, 3.26] lying entirely above 0. **H9.4 is supported.** The per-n intervals exclude 0 from n = 100 upward. No per-n claim is made beyond the preregistered n = 200 (multiple comparisons).

Interpretation: Phase 8 found no detectable effect for the Python solver, which ignores polarity (H8.2 not supported). Here the effect is large for a solver whose branching polarity follows literal majorities. This matches the mechanism stated in advance: under the naive generator, the majority polarity of a variable agrees with the witness more often than chance (13/24 per occurrence). **The mechanism itself is not established by this experiment.** The two phases differ in solver, sizes and seeds. A direct test is an ablation: the same C++ solver with polarity fixed to True, on the same instances. Until then, the practical conclusion for the repository is: **the naive planted generator should not be used to measure solver hardness, because its bias can be exploited by common heuristics.** Use `planted-balanced`.

## 6. Adversarial review

- *Could the certificates be accepted by a buggy checker?* The Python checker's semantics are the ones whose Lean model is proved sound (Phase 10), and the Python and Lean checkers agree on 814 differential cases. The Lean checker accepted every C++ certificate of this matrix (addendum in §1).
- *Could certificate production have changed the measured search?* No. Counters are identical with and without certificate production on 6 000 fuzz runs (C++ unit test, both pure-literal settings) and 2 000 CLI fuzz runs in CI.
- *Is the exponential summary an artefact of the n range?* In-sample alone could be; the holdout criterion guards partially. Points at n ≥ 220 would be the next check. Their cost grows by about e^{0.055·20} ≈ 3 per 20 variables.
- *Are planted medians reliable?* Their CIs are wide (planted at n = 200: [1 263, 10 904]). The H9.4 decision uses the bootstrap of the log ratio, which accounts for this.

## 7. Not established

Any asymptotic running time; lower bounds for SAT or for resolution beyond the cited theorems; the mechanism behind H9.4; anything about P vs NP.
