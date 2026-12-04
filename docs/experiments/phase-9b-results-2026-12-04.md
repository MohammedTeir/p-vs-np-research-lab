# Phase 9b results — tree-like vs DAG-like certificates on the same formulas (2026-12-04)

Protocol: [phase-9b-dag-protocol.md](phase-9b-dag-protocol.md), frozen in commit c14dd88 (reference corrected in 1c0c562), before any data. **No deviations.** Construction proof: [phase-9b-cdcl-proof.md](phase-9b-cdcl-proof.md). Data: `results/phase-9b/random-cdcl-raw.csv` (CDCL) and `results/phase-9/random-raw.csv` (DPLL, Phase 9). Analysis: `results/phase-9b/dag-analysis.json`, reproduced byte for byte. Five randomly chosen UNSAT rows re-run with identical certificate hashes and counters.

## 1. H9b.1 — correctness (supported)

500/500 outcomes verified: 280 models and 220 refutations, accepted by the Python checker. None censored. The CDCL answer equals the Phase 9 DPLL answer on all 500 formulas: the paired analysis raises an error on any disagreement, and none occurred. *(Experimentally observed.)*

**Lean addendum.** The first Lean re-check (CI run 47395980833) aborted with a stack overflow on a CDCL certificate. The cause was a performance defect in the Lean checker, now audit finding A-16: duplicate literals in the resolvent multiplied along reuse chains in DAG-shaped certificates. Soundness was not affected. After the fix, CI run 47398237380 re-checked **all 220 CDCL certificates (220/220 accepted)** and, again, all 220 DPLL certificates, each byte-identical to the recorded one (`results/phase-9b/lean-full-matrix-cdcl.csv`, `results/phase-9/lean-full-matrix.csv`).

## 2. Certificate length on the same UNSAT formulas

| n | UNSAT pairs | median DPLL lines (tree-like) | median CDCL lines (DAG-like) | median paired log(DPLL/CDCL) [95 % CI] |
|---:|---:|---:|---:|---|
| 20 | 12 | 98.5 | 119 | −0.199 [−0.356, −0.022] |
| 40 | 14 | 392.5 | 491.5 | −0.245 [−0.421, −0.032] |
| 60 | 21 | 1 277 | 1 215 | 0.088 [−0.058, 0.181] |
| 80 | 19 | 3 117 | 2 752 | 0.104 [0.056, 0.220] |
| 100 | 30 | 10 316.5 | 6 296 | 0.523 [0.396, 0.631] |
| 120 | 24 | 32 761 | 12 030 | 0.915 [0.819, 1.094] |
| 140 | 29 | 100 236 | 25 550 | 1.279 [1.124, 1.335] |
| 160 | 24 | 317 035 | 71 258.5 | 1.499 [1.375, 1.671] |
| 180 | 22 | 733 495 | 123 567 | 1.746 [1.674, 1.965] |
| 200 | 25 | 2 349 451 | 248 538 | **2.240 [2.015, 2.317]** |

- **H9b.2 — supported.** At n = 200, the CDCL certificates are a median of e^2.24 ≈ 9.4 times shorter, and the CI lies entirely above 0.
- **Not predicted, reported:** at n = 20 and 40, the CDCL certificates are *longer* (CIs below 0). On tiny formulas, conflict analysis writes resolution chains for learned clauses that are rarely reused, while DPLL's tree has almost no branching to share. The crossover lies between n = 60 and 80.

## 3. H9b.3 — growth rates (supported)

Exponential rates fitted to the per-n median certificate lengths, with a paired within-n bootstrap (2 000 replicates):

| | rate c [95 % CI] | doubling every |
|---|---|---|
| DPLL (tree-like) | 0.0553 [0.0540, 0.0567] | ≈ 12.5 variables |
| CDCL (DAG-like) | 0.0410 [0.0401, 0.0424] | ≈ 16.9 variables |
| difference | **0.0144 [0.0129, 0.0154]** | |

The CI of the difference lies entirely above 0, so H9b.3 is supported. *(Experimentally observed, descriptive: ten sizes, two specific producers.)* Both certificate families still grow exponentially on this range. This is consistent with the Chvátal–Szemerédi theorem (literature note C4), which forces exponential size for *every* resolution refutation of such formulas with high probability. DAG sharing lowers the observed rate; it does not and cannot remove the exponential growth. The worst-case tree-like/general separation (C6) is a different statement and is not tested here.

## 4. Other observations (descriptive)

- The median maximum width is the same for both producers at n = 200 (44). This is consistent with width being governed by the formulas (literature note C5) rather than by sharing.
- Median CDCL conflicts at n = 200: 11 702, against 138 837.5 DPLL decisions (all outcomes). These counters measure different things and are not compared formally.

## 5. Adversarial review

- *Are the two producers measured on the same population?* Yes: identical formulas, matched by seed and SHA-256, and paired statistics.
- *Is conditioning on UNSAT a problem?* Not for this question. Certificates exist only for UNSAT formulas, and both producers are compared on exactly the same ones. The UNSAT fraction per n does vary, which changes how many pairs each n contributes; this is reported in the table.
- *Is the gap an artefact of CDCL parameters?* Possibly in magnitude. Restart policy, decay and phase saving all affect certificate size. Only one configuration was tested, as preregistered.
- *Is the certificate correct by construction or by checking?* Both. The construction is proved (note), each learned clause is compared with its derivation at run time, and every certificate is independently checked.

## 6. Not established

Minimum proof sizes, asymptotic rates, the behaviour of other CDCL configurations, or anything about P vs NP.
