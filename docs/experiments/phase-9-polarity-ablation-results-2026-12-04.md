# Phase 9 follow-up — polarity ablation results (2026-12-04)

Protocol: [phase-9-polarity-ablation-protocol.md](phase-9-polarity-ablation-protocol.md), frozen in commit b1d08bd before any data. **No deviations.** The 1 000 instances are the same formulas as the Phase 9 planted matrices, run with `--polarity true`. All 1 000 are SAT with verified models; none censored. Raw data and analysis: `results/phase-9-ablation/`.

## H9.5 — decision: falsified as a complete explanation

At n = 200, under `--polarity true`: balanced/naive log ratio **L = 0.833**, 95 % CI **[0.035, 1.703]**. Because lo > 0, the bias still makes naive instances detectably easier without the polarity channel. By the preregistered rule, H9.5 is **falsified as a complete explanation**. *(Experimentally observed.)*

## What the data do show (descriptive)

| n = 200, median decisions [95 % CI] | majority polarity (Phase 9) | true polarity (this run) |
|---|---|---|
| planted (naive) | 4 126.5 [1 263, 10 904] | 20 221 [8 539, 39 303] |
| planted-balanced | 48 218 [23 533, 81 312] | 46 532.5 [25 807, 63 742] |
| log ratio balanced/naive | 2.46 [1.39, 3.26] | 0.83 [0.04, 1.70] |

- Removing majority polarity makes the *naive* instances about 5 times harder and leaves the *balanced* ones essentially unchanged. So polarity is a large part of the channel: the log ratio falls from 2.46 to 0.83, and the new CI lies entirely below the Phase 9 point estimate.
- A residual advantage remains. The most likely remaining channel is variable selection by occurrence counts: under the naive generator, a witness-agreeing literal is over-represented, so occurrence counts are correlated with the witness. **This is a conjecture, not tested here.**
- Per-n intervals exclude 0 from n = 120 upward. No per-n claim is made beyond the preregistered n = 200.

## Secondary, per-instance comparison (preregistered as descriptive)

On the same n = 200 formulas, log((d_true + 1)/(d_majority + 1)) per instance:

| family | median per-instance log ratio | share of instances harder under true polarity |
|---|---:|---:|
| planted (naive) | 1.024 (≈ 2.8×) | 34 / 50 |
| planted-balanced | 0.038 (≈ 1.0×) | 27 / 50 |

The ratio of medians in the table above (about 4.9× for naive) and the median of per-instance ratios (about 2.8×) measure different things. Both say that fixing polarity hurts on naive instances and does almost nothing on balanced ones.

Checks: the ablation formulas are identical to the Phase 9 formulas (SHA-256 per seed). Re-running six randomly chosen instances per family with `--polarity majority` reproduces the Phase 9 decision counts exactly. `scaling-analyze` reproduces `analysis.json` byte for byte.

## Consequence

This strengthens the Phase 9 recommendation: the naive planted generator leaks its witness through more than one channel and should not be used to measure hardness. Use `planted-balanced`.
