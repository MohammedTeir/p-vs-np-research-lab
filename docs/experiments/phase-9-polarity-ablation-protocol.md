# Phase 9 follow-up — polarity ablation for H9.4 (preregistered)

**Status: frozen before data collection.** This file is committed before any ablation data. Any deviation must be recorded in the results report, with a reason.

## 1. Question

Phase 9 found (H9.4, supported) that `planted-balanced` instances need about 11.7 times more decisions than naive `planted` instances for the C++ solver at n = 200. The mechanism stated in advance was this: the solver's *majority-polarity* rule exploits the naive generator's literal–witness bias (13/24). The C++ solver also chooses *which* variable to branch on by occurrence counts, and that is a second possible channel. This experiment removes the polarity channel and keeps everything else fixed.

## 2. Design (fixed)

- Solver: `build/pnp_cpp` with `--polarity true`, which always tries the positive literal first. Variable selection is unchanged (most occurrences in unsatisfied clauses).
- Instances: **the same 1 000 formulas** as the Phase 9 planted and planted-balanced matrices: base seed 20261205, n = 20, 40, …, 200, 50 instances per cell, density 4.26, identical seed schedule, one invocation per family. Budget 5 000 000 decisions. Every model verified.
- Commands:

```bash
for fam in planted planted-balanced; do
  python -m pnp_lab.cpp_certificates matrix --binary build/pnp_cpp --families $fam \
    --vars 20,40,60,80,100,120,140,160,180,200 --ratios 4.26 --instances 50 \
    --base-seed 20261205 --max-decisions 5000000 --jobs 2 --polarity true \
    --out results/phase-9-ablation/$fam-raw.csv
done
pnp-lab scaling-analyze --input results/phase-9-ablation/*-raw.csv --out results/phase-9-ablation/analysis.json
```

Estimators: as in Phase 8/9. The per-n balanced/naive log ratio of median decisions, with a 2 000-replicate bootstrap (seed 0 + n), and censoring handled by the identification rule.

## 3. Hypothesis and decision rule (fixed)

**H9.5 (the polarity channel explains H9.4).** Let L be the balanced/naive log ratio at n = 200 under `--polarity true`, with 95 % CI [lo, hi].

- **Supported** if lo ≤ 0 ≤ hi (no detectable effect without the polarity channel) **and** hi < 2.46 (the Phase 9 point estimate), so that the effect is detectably smaller than with majority polarity.
- **Falsified as a complete explanation** if lo > 0: the bias still helps without the polarity channel, for example through variable selection.
- **Inconclusive** otherwise: the CI contains 0 but also reaches 2.46, so the data are too noisy to tell.

A CI that contains 0 is not evidence of no effect by itself. That is why the second condition is required.

**Secondary (descriptive, no decision).** Per-instance comparison on the *same* formulas: median decisions under majority vs true polarity, for each family and n, read alongside `results/phase-9/*-raw.csv`.

## 4. Pilot (before freezing; non-matrix seeds 99001 and 99002, n = 200)

All runs SAT; 59 to 224 012 decisions; at most 8 s each. The cost is feasible. The pilot outcomes point in mixed directions and were not used to choose the rule.

## 5. Not in scope

Any claim about planted distributions in general, other solvers, or P vs NP.
