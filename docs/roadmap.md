# Research roadmap

Central tracker for the research programme. Phases are derived from audited results
(`docs/audit/2026-12-04-repository-audit.md`) and established literature
(`docs/research/proof-complexity-literature.md`), not added to pad the count.
Phases are added only when the previous phase leaves a concrete, justified question.

**Standing constraint.** P vs NP is open. Nothing on this roadmap is expected to
resolve it. Barriers F1–F3 (literature note) imply that finite experiments and
weak-proof-system lower bounds cannot. The goal is rigorous, reproducible,
machine-checkable work on well-posed sub-questions.

Result labels: *Established theorem* · *Proven project-specific result* ·
*Experimentally observed* · *Conjecture* · *Unverified hypothesis* · *Failed approach*.

## Status overview

| Phase | Question (short) | Status | Branch / PR |
|---|---|---|---|
| 1 | SAT generation, DIMACS, model verification | Integrated | `phase-1-sat-foundation` / #1 |
| 2 | Correct reference DPLL | Integrated | `phase-2-dpll-solver` / #2 |
| 3 | C++20 DPLL and measured optimisation | Integrated | `phase-3-cpp-optimization` / #3 |
| 4 | Reproducible benchmarking | Integrated | `phase-4-benchmarking` / #4 |
| 5 | Descriptive empirical scaling | Integrated; methodology open (A-06) | `phase-5-complexity-analysis` / #5 |
| 6 | Sound resolution-certificate checker | Integrated | `phase-6-mathematical-research` / #6, #7 |
| 7 | Certified UNSAT: DPLL → tree-like resolution | Integrated | `phase-7-certified-unsat` / #8 |
| 8 | Censoring-aware, unconditional scaling methodology | Integrated | `phase-8-scaling-methodology` / #9 |
| 9a | Certified C++ solving; scalable verified checking | Integrated | `phase-9-cpp-certificates` / #12, #13, #14 |
| 9b | DAG-like certificates from CDCL | Integrated | `phase-9b-cdcl-dag-proofs` / #15 |
| 9c | LRAT import: external proofs checked through resolution | Ready for review | `phase-9c-lrat-import` |
| 10 | Lean 4 formalisation of certificate soundness | Integrated | `phase-10-lean-formalization` / #10 |
| 11 | The Phase 7 construction machine-checked; certifying Lean DPLL | Ready for review | `phase-11-lean-dpll-construction` |

## Phase 6 — resolution certificates (integrated)

- **Question:** can the project verify a supplied resolution refutation soundly, in polynomial time in input plus certificate size?
- **Mathematical objectives:** soundness theorem (done, induction proof); well-definedness of the resolvent (Lemma L1, proven project-specific).
- **Implemented:** `pnp_lab.resolution`, `pnp-lab verify-resolution`, JSON grammar, unit, exhaustive, CLI, mutation and differential tests.
- **Confirmed findings:** checker soundness (proof); 9 600 random and mutated certificates, zero disagreements with the reference semantics (experimentally observed).
- **Open problems:** no certificate *producer* (→ Phase 7); the soundness proof is on paper only (→ Phase 10).
- **Merged** 2026-12-04 with the repository owner's authorisation (#7 into the phase branch, then #6 into develop).

## Phase 7 — certified UNSAT via tree-like resolution (integrated)

- **Question:** for every UNSAT answer of the project's DPLL, can a tree-like resolution refutation be constructed from the search, and accepted by the independent Phase 6 checker, with size linear in the number of search nodes?
- **Why:** closes audit finding A-05. Until now, every UNSAT result in Phases 2–5 was an unverified solver claim. Established background: DPLL search trees correspond to tree-like resolution (Beame–Kautz–Sabharwal 2004 and earlier folklore). Pure-literal elimination is *not* a resolution inference, so its compatibility with the construction has to be proved (see Phase 7 `PHASE.md`).
- **Hypotheses:**
  - H7.1 (to be proved): the construction is correct *including* pure-literal steps.
  - H7.2 (experimental): every UNSAT outcome in the Phase 5 random corpus and the Phase 4 pigeonhole UNSAT rows yields an accepted certificate. A single failure would falsify a solver UNSAT claim or the construction, and must be reported, not hidden.
- **Measurements:** certificate lines, maximum width, and search-tree size. Labelled descriptive; compared qualitatively with Haken and Chvátal–Szemerédi, never claimed to confirm them.
- **Acceptance:** construction proof written; generator plus checker integrated in the CLI; regression and fuzz tests; certified re-analysis of the Phase 5 UNSAT rows; report.
- **Confirmed findings:** H7.1 proved (`docs/experiments/phase-7-construction-proof.md`). H7.2 not refuted: 68/68 Phase 5 random UNSAT rows and PHP 2–8 certified, with exactly matching search counters (`docs/experiments/phase-7-results-2026-12-04.md`). Audit finding A-05 is resolved for all recorded Python-solver results.
- **Open problems:** the C++ solver emits no certificates; certificates are tree-like (exponentially larger than DAG resolution in general); Python checker throughput.

## Phase 8 — scaling methodology revision (integrated)

- **Question:** what can be estimated about how solver work grows with n at a fixed density, once censoring and outcome conditioning are handled correctly?
- **Implemented:** `pnp_lab.censored`, `pnp-lab scaling-analyze`, the `planted-balanced` generator, a preregistered protocol, and a 2 250-instance matrix in which every outcome is verified.
- **Confirmed findings:** H8.1 supported descriptively (densities 4.26 and 5.0 are summarised better by an exponential, density 3.0 by a power law with slope about 0.8, for n ≤ 100). H8.2 not supported. Phase 5's conditioned slopes bracket the unconditional estimate. Proposition B proved.
- **Open problems:** larger n needs the C++ solver (with certificates) or a faster Python core; H8.2 needs more instances at n ≥ 80; the C++ majority-polarity heuristic against the naive planted bias is untested.

## Phase 9a — certified C++ solving (integrated)

- **Question:** can the C++ solver's UNSAT answers be certified without changing its search, and checked at scale by a checker with a machine-checked soundness proof? With that, what happens up to n = 200?
- **Implemented:** `pnp_cpp solve --certificate`; `lean/PnP/Fast.lean` (`checkFast_sound`); `pnp_lab.cpp_certificates`; a preregistered 1 500-instance matrix.
- **Confirmed findings:**
  - H9.1: every outcome verified; certificates up to 6.3 M lines.
  - H9.2: the exponential summary is strongly preferred for n ≤ 200.
  - H9.3: the size bound holds; about 11 lines per decision.
  - H9.4: the naive planted bias makes instances about 11.7 times easier for the polarity-reading C++ solver at n = 200, which contrasts with Phase 8's null result for the Python solver.
  - Report: `docs/experiments/phase-9-results-2026-12-04.md`.
- **Open problems:** the residual H9.4 channel (polarity ablation done: polarity explains most of the effect but not all of it); Python checker memory. The Lean checker now covers the full matrix.

## Phase 9b — DAG-like certificates from CDCL (integrated)

- **Question:** on the same UNSAT formulas, how much shorter are DAG-like CDCL certificates than tree-like DPLL certificates?
- **Implemented:** `solve_cdcl` with certificates, a correctness note, paired analysis, and a preregistered 500-formula comparison.
- **Confirmed findings:** about 9.4 times shorter at n = 200; growth rate 0.041 vs 0.055 (difference CI [0.0129, 0.0154]); longer at n ≤ 40; all outcomes verified. Report: `docs/experiments/phase-9b-results-2026-12-04.md`.
- **Open problems:** LRAT import from external solvers (→ Phase 9c); other CDCL configurations; clause minimisation.
- **Merged** 2026-12-04 as #15.

## Phase 9c — LRAT import (ready for review)

- **Question:** can RUP-only LRAT proofs from production solvers be checked by the project's own resolution checkers, including the Lean checker, without trusting the importer? Is the conversion complete?
- **Implemented:** `pnp_lab.lrat` (parser, reference checker, converter), `pnp-lab verify-lrat`, `pnp-lab lrat-to-resolution`, 44 tests, and a CI step in the Lean job.
- **Confirmed findings:** completeness relative to RUP-only LRAT proved (`docs/experiments/phase-9c-lrat-conversion.md`, Theorem 1); RAT cannot be translated in general (established, cited). On test data: exact round trips up to 231 193 lines; the converter and the reference checker disagree only after strengthening; no satisfiable formula was certified.
- **Matrix (CaDiCaL 3.1.0, 500 Phase 9b formulas; report `docs/experiments/phase-9c-results-2026-12-05.md`):** H9c.1 supported (220/220 UNSAT proofs converted and accepted by the Python and Lean checkers; 500/500 status agreement). H9c.2: no RAT. H9c.3 falsified: converted CaDiCaL certificates are about 1.5 times longer than the project's CDCL certificates at n = 200.
- **Open problems:** binary LRAT; other solvers, configurations and structured families (where RAT may appear); a verified LRAT checker in Lean; why CaDiCaL's proofs keep more lemmas (exploratory).

## Phase 10 — formalisation (integrated)

- **Question:** can the certificate semantics and the soundness theorem be stated and proved in Lean 4, with a checker whose verdict is backed by the formal proof?
- **Implemented:** `lean/PnP/Resolution.lean` (Lean core, no Mathlib, toolchain v4.15.0); executable `pnpcheck` running exactly the proved function; `pnp_lab.lean_bridge` differential driver; CI job `lean-formalization`.
- **Confirmed findings:** `check_sound` machine-checked, axioms `[propext, Quot.sound]` only. The Lean executable and the Python checker agree on 814 cases (74 certificates plus mutations), with 0 disagreements (experimentally observed). Report: `docs/experiments/phase-10-results-2026-12-04.md`.
- **Open problems:** parsers and JSON conversion are trusted; list-versus-set equivalence is tested, not proved; the executable is quadratic. The Phase 7 construction (DPLL → refutation) is formalised in Phase 11.

## Phase 11 — the Phase 7 construction, machine-checked (ready for review)

- **Question:** can the DPLL → tree-like resolution construction of Phase 7, including pure-literal steps, be proved correct in Lean, with an executable solver whose UNSAT answers are certified by theorem?
- **Implemented:** `lean/PnP/Construction.lean` (`search`, `search_correct`, `solve_unsat_sound`, `solve_sat_sound`; standard axioms only), the executable `pnpsolve`, and `tests/test_lean_solver.py` (52 tests, run in CI).
- **Confirmed findings:** Lemmas U and P and the decision combination are machine-checked for the Lean implementation. The formal proof makes explicit an invariant behind Lemma P (`Origin`), plus consistency and nonzero-literal hypotheses. No error in the paper proof was found. `pnpsolve` agrees with the Python solver on all test formulas.
- **Open problems:** termination within the depth bound is not proved; the theorems cover the Lean implementation, not the Python or C++ solvers (those stay per-run certified); `pnpsolve` is slow (list-based assignments).

## Candidate directions (not yet phases)

- Proof width as an explanatory variable for DPLL hardness (Ben-Sasson–Wigderson); depends on Phase 7 data.
- Parameterised and fine-grained baselines (Schöning-style local search versus DPLL); depends on Phase 8 methodology.
- Barrier review of any proposed lower-bound argument; mandatory before such an argument is recorded as anything stronger than an *unverified hypothesis*.

## Next actions

1. Phase 9a merged (#12); polarity ablation merged (#13).
2. H9.4 follow-up done: polarity explains a large part of the effect but not all of it (H9.5 falsified as a complete explanation; `docs/experiments/phase-9-polarity-ablation-results-2026-12-04.md`).
3. Done: the Lean checker accepted all 220 Phase 9 certificates (`lean-full-matrix.yml`, up to 6.3 M lines, at most 10.7 s each).
4. Phase 9b merged (#15). Phase 9c (LRAT import) ready for review: converter with a completeness proof; 220/220 CaDiCaL proofs certified through the Lean checker; H9c.3 falsified.
5. Done in Phase 11 (ready for review): the Phase 7 construction is machine-checked, and `pnpsolve` certifies its UNSAT answers by theorem.
