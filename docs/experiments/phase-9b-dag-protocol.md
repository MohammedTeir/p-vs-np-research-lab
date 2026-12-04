# Phase 9b protocol — tree-like vs DAG-like certificates on the same formulas (preregistered)

**Status: frozen before data collection.** This file is committed before any Phase 9b matrix data. (Amended before any data: corrected the literature reference to C6.) Deviations go into the results report with reasons.

## 1. Questions

- **Q9b.1.** Does every CDCL answer on the Phase 9 random formulas carry a verified witness (model or refutation)? Does it agree with the Phase 9 DPLL answer on every formula?
- **Q9b.2.** On formulas that both solvers refute, how much smaller are the CDCL (DAG-like) certificates than the DPLL (tree-like) ones, and how does the gap change with n?

Background (established): tree-like resolution is exponentially weaker than general resolution in the worst case (Ben-Sasson, Impagliazzo and Wigderson 2004; literature note C6), and CDCL with restarts p-simulates resolution (Pipatsrisawat–Darwiche 2011). Neither theorem predicts the gap for two specific heuristics on random 3-CNF, where *both* systems need exponential size (Chvátal–Szemerédi). That is what is measured here, descriptively.

## 2. Design (fixed)

- Formulas: the 500 `random` formulas of the Phase 9 matrix (density 4.26, n = 20, 40, …, 200, 50 per n, base seed 20261205). They are matched to Phase 9 rows by seed and SHA-256.
- Solver: `pnp_cpp solve --algorithm cdcl --certificate` (1UIP, VSIDS with decay 0.95, phase saving starting at False, Luby restarts with unit 100 conflicts, no clause deletion). Budget 5 000 000 decisions.
- Every SAT model and every UNSAT certificate is checked by the Python checker. The Lean checker re-checks all CDCL certificates in CI (`lean-full-matrix.yml`).

```bash
python -m pnp_lab.cpp_certificates matrix --binary build/pnp_cpp --families random \
  --vars 20,40,60,80,100,120,140,160,180,200 --ratios 4.26 --instances 50 \
  --base-seed 20261205 --max-decisions 5000000 --jobs 2 --algorithm cdcl \
  --out results/phase-9b/random-cdcl-raw.csv
python -m pnp_lab.dag_analysis --dpll results/phase-9/random-raw.csv \
  --cdcl results/phase-9b/random-cdcl-raw.csv --out results/phase-9b/dag-analysis.json
```

## 3. Estimators (fixed; `pnp_lab.dag_analysis`)

- Per n: the median over paired formulas of log(DPLL lines / CDCL lines), with a 2 000-replicate percentile-bootstrap CI (seed 0 + n).
- Growth: least-squares exponential rates c_DPLL and c_CDCL fitted to the per-n median certificate lengths. CIs for both rates and for their difference come from a 2 000-replicate bootstrap (seed 0) that resamples *pairs* within each n.
- These are conditional on UNSAT, and that is intended: certificates exist only for UNSAT formulas, and both producers are measured on the same formulas.

## 4. Hypotheses and decision rules (fixed)

- **H9b.1 (correctness).** 500/500 outcomes verified, and status agreement with Phase 9 on 500/500 formulas. A single failure falsifies it.
- **H9b.2 (directional).** At n = 200, the median paired log ratio (DPLL/CDCL) is > 0, with a CI entirely above 0.
- **H9b.3 (directional, growth).** c_DPLL − c_CDCL > 0, with a 95 % CI entirely above 0: the DAG certificates of this CDCL grow at a detectably lower exponential rate on this range. Falsified if the CI contains or lies below 0. Whatever the outcome, this concerns ten sizes and two specific producers, not proof-system minima or asymptotics.

## 5. Pilot (before freezing; non-matrix seeds)

Fuzzing: 3 000 formulas, all answers correct, 2 190 certificates accepted. PHP 2–9 certified (PHP 9: 443 718 lines). On 12 random formulas with n = 100–200 the answers agreed with DPLL. At n = 200 (one UNSAT formula): 17 479 conflicts, a 278 214-line certificate.
