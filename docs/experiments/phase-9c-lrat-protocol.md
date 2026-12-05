# Phase 9c protocol — LRAT proofs from an external solver, checked through resolution (preregistered)

**Status: DRAFT, no data collected.** Sections 1, 3 and 4 are fixed now. Section 2 is fixed except for the exact solver command line, which the pilot (section 5) settles. The protocol is then frozen in a separate commit *before* any matrix data. Deviations go into the results report with reasons.

## 1. Questions

- **Q9c.1 (correctness of the pipeline).** For every UNSAT formula of the Phase 9b matrix, does an external CDCL solver's LRAT proof convert into a resolution certificate that the Python checker and the formally verified Lean checker both accept?
- **Q9c.2 (format coverage).** How many of these LRAT proofs contain RAT steps (negative hints), which the converter rejects by design (`phase-9c-lrat-conversion.md`, section 5)?
- **Q9c.3 (size).** On formulas refuted by both, how do converted external certificates compare in length with the project's own CDCL (Phase 9b) certificates?

The converter's correctness is a proven project-specific result (Theorem 1 of the conversion note): every RUP-only proof that the reference checker accepts is converted. Q9c.1 tests the implementation and the integration, not the theorem.

## 2. Design

- **Formulas:** the 220 UNSAT formulas of `results/phase-9b/random-cdcl-raw.csv` (density 4.26, n = 20, 40, …, 200, base seed 20261205). They are regenerated with `generate_family` and matched by seed and SHA-256 of the canonical DIMACS text. SAT formulas are run as well, and their models are checked (status agreement).
- **External solver:** CaDiCaL, pinned to commit `e4d9bd93af444c6575a908a24da2c4130cb2a1c7` (version 3.1.0, 2026-11-20). It is built from source with its default `./configure && make`, writing textual LRAT. *Exact flags: to be fixed by the pilot.* The default configuration is used otherwise, with no option tuning. The solver binary's SHA-256 is recorded.
- **Pipeline per formula:** CaDiCaL → `pnp-lab verify-lrat` (reference checker) → `pnp-lab lrat-to-resolution` → Python checker (inside the converter's CLI) → Lean `pnpcheck`.
- **Recorded per formula:** status, solve time, LRAT lemma count, RAT present (yes/no), reference verdict, conversion verdict, certificate lines, resolution steps, strengthened lemmas, early empty clause, Python verdict, Lean verdict, SHA-256 of the LRAT file and of the certificate.

## 3. Estimators (fixed)

For Q9c.3, the same estimators as Phase 9b (`pnp_lab.dag_analysis`), with "DPLL" replaced by "project CDCL" and "CDCL" by "converted CaDiCaL":

- per n, the median paired log(project-CDCL lines / converted-CaDiCaL lines), with a 2 000-replicate percentile-bootstrap CI (seed 0 + n);
- exponential growth rates fitted to the per-n medians, with a pair-resampling bootstrap CI for the difference (seed 0).

These are conditional on UNSAT, and only RUP-only proofs enter Q9c.3. Formulas whose proof contains RAT are reported separately, so the selection is visible.

## 4. Hypotheses and decision rules (fixed)

- **H9c.1 (correctness).** Status agreement on all formulas. Every reference-accepted RUP-only LRAT proof converts, and every converted certificate is accepted by both checkers. A single failure falsifies it and is investigated, not filtered out.
- **H9c.2 (descriptive, with a stated expectation).** Expectation, *unverified*: zero proofs with RAT steps under the pinned configuration. Any non-zero count is reported with the techniques that produced it, where they can be identified.
- **H9c.3 (directional).** At n = 200, the median paired log(project-CDCL lines / converted-CaDiCaL lines) is > 0, with a CI entirely above 0. *Unverified hypothesis*, motivated by CaDiCaL's clause minimisation and inprocessing, which the project's CDCL lacks (Phase 9b limitations). Falsified if the CI contains or lies below 0.

None of these outcomes concerns minimum proof size, asymptotics, or P vs NP.

## 5. Pilot (to be done before freezing; non-matrix seeds)

Not yet run. Building and running the external solver awaits the repository owner's approval. The pilot will fix the exact command line, confirm that the LRAT is textual and that identifiers follow the conventions assumed by the parser (section 1 of the conversion note), and run about 20 formulas at n = 100–200 on non-matrix seeds.

## 6. Already established without the external solver (not part of the matrix)

- Round trips: Phase 7 / 9b certificates → LRAT (one RUP lemma per resolution line, optionally with deletions) → converter, exactly reproducing the line count (up to 231 193 lines at n = 200, about 3 s for conversion).
- Independent LRAT producer in the tests: hint chains found by naive unit propagation, with lemmas randomly dropped. This exercises long chains, irrelevant unit hints and strengthened lemmas.
- Fuzzing against the reference checker and brute force, including weakened (often satisfiable) formulas. No satisfiable formula was ever certified.
