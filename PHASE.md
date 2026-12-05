# Phase 9c — Importing LRAT proofs from external solvers

Earlier phase scopes: [Phase 6](docs/phases/phase-6-mathematical-research.md), [Phase 7](docs/phases/phase-7-certified-unsat.md), [Phase 8](docs/phases/phase-8-scaling-methodology.md), [Phase 9a](docs/phases/phase-9a-cpp-certificates.md), [Phase 9b](docs/phases/phase-9b-cdcl-dag-proofs.md), [Phase 10](docs/phases/phase-10-lean-formalization.md).

## Research questions

1. Can RUP-only LRAT proofs, the hinted clausal format of production solvers, be turned into Phase 6 resolution certificates? Can this be done so that an UNSAT verdict rests only on the existing checkers, including the Lean checker with a machine-checked soundness proof, and never on the converter?
2. Is the conversion complete, i.e. does every proof that a standard LRAT checker accepts convert? (Proven: Theorem 1 of the conversion note.)
3. On the Phase 9b formulas, does an external solver's converted proof agree with and verify like the project's own certificates, and how long is it? (Preregistered as H9c.1–H9c.3; answered in the [results](docs/experiments/phase-9c-results-2026-12-05.md).)

## Deliverables and acceptance criteria

- [x] `pnp_lab.lrat`: textual LRAT parser; reference RUP-only checker `check_lrat`; converter `lrat_to_resolution` (trivial resolution per hint chain, derived clauses carried forward, dependency pruning); test-data producer `resolution_to_lrat`.
- [x] CLI: `pnp-lab verify-lrat F --lrat P` and `pnp-lab lrat-to-resolution F --lrat P --out C.json [--lean-steps C.steps]`. The converter's output is re-checked before it is written. Errors exit with status 2 and no traceback.
- [x] Mathematical note: [phase-9c-lrat-conversion.md](docs/experiments/phase-9c-lrat-conversion.md). Lemma 1 (one RUP step = legal trivial resolution, W ⊆ C), Lemma 2 (strengthening only shortens chains), Theorem 1 (completeness relative to the reference checker; soundness via the Phase 6 / Lean checkers), and why RAT cannot be translated in general.
- [x] Tests (`tests/test_lrat.py`, 44): parser, hand-written edge cases (strengthening, early empty clause, tautologies, deletions, RAT, satisfied, non-unit and inactive hints), round trips from DPLL and C++ CDCL certificates, an independent unit-propagation LRAT producer with dropped lemmas, fuzzing against the reference checker and brute force on weakened formulas, the Lean checker on converted certificates, and the CLI. CI runs them in the Lean job, where the Lean checker and the C++ solver are built.
- [x] Protocol: [phase-9c-lrat-protocol.md](docs/experiments/phase-9c-lrat-protocol.md), frozen in `fe30441` before data, after a pilot with CaDiCaL 3.1.0 (pinned commit).
- [x] Matrix runner `pnp_lab.lrat_experiment` (tests with a stand-in solver) and workflow `lrat-matrix.yml`, which rebuilds CaDiCaL at the pinned commit and requires identical verdicts.
- [x] Matrix run on the 500 Phase 9b formulas, Lean re-check of all 220 UNSAT certificates, and results report: [phase-9c-results-2026-12-05.md](docs/experiments/phase-9c-results-2026-12-05.md).
- [x] Green CI on PR #16 (CI and `lrat-matrix.yml`; the CI rebuild of CaDiCaL reproduced all 220 certificates byte for byte).

## Results so far (labelled)

- **Proven project-specific (paper):** completeness of the conversion relative to RUP-only LRAT (Theorem 1). Soundness is inherited from the Phase 6 theorem and `checkFast_sound`, not from the converter.
- **Established (cited):** RAT proofs cannot be translated into resolution with polynomial overhead in general (DRAT ≈ Extended Resolution; pigeonhole separation).
- **Experimentally observed (matrix):**
  - H9c.1 supported: 500/500 status agreement, 280/280 models verified, and 220/220 CaDiCaL LRAT proofs reference-accepted, converted, and accepted by the Python and Lean checkers.
  - H9c.2: 0/220 proofs with RAT steps.
  - **H9c.3 falsified:** converted CaDiCaL certificates are about 1.5 times *longer* than the project's CDCL certificates at n = 200 (median log ratio −0.409, CI [−0.504, −0.313]), in the same direction at every n. The pilot had pointed this way; the hypothesis was not changed.
  - Exploratory: lines per derived clause are about equal; CaDiCaL's proofs contain more lemmas.
- **Experimentally observed (test data):** exact round trips up to 231 193 lines at n = 200, with conversion in about 3 s. In fuzzing, the converter and the reference checker disagree only after a strengthened lemma, as predicted. No satisfiable formula was ever certified.

## Limitations

One external solver, configuration and formula family. Textual LRAT only, so no binary LRAT yet. RAT steps are rejected. The converter and the parsers are trusted only for completeness, not for soundness. A verified LRAT checker in Lean is not attempted here.
