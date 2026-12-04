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
| 8 | Censoring-aware, unconditional scaling methodology | Ready for review | `phase-8-scaling-methodology` |
| 9 | Beyond tree-like: DAG resolution, CDCL, LRAT import | Planned | — |
| 10 | Lean 4 formalisation of certificate soundness | Planned | — |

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

## Phase 8 — scaling methodology revision (ready for review)

- **Question:** what can be estimated about how solver work grows with n at a fixed density, once censoring and outcome conditioning are handled correctly?
- **Implemented:** `pnp_lab.censored`, `pnp-lab scaling-analyze`, the `planted-balanced` generator, a preregistered protocol, and a 2 250-instance matrix in which every outcome is verified.
- **Confirmed findings:** H8.1 supported descriptively (densities 4.26 and 5.0 are summarised better by an exponential, density 3.0 by a power law with slope about 0.8, for n ≤ 100). H8.2 not supported. Phase 5's conditioned slopes bracket the unconditional estimate. Proposition B proved.
- **Open problems:** larger n needs the C++ solver (with certificates) or a faster Python core; H8.2 needs more instances at n ≥ 80; the C++ majority-polarity heuristic against the naive planted bias is untested.

## Phase 9 — beyond tree-like resolution (planned)

- **Question:** how do certificate sizes from DAG-like derivations (clause reuse, learning) compare with tree-like certificates on the same instances, and can externally produced proofs (LRAT) be checked by the project's own checker?
- **Background:** tree-like resolution is exponentially weaker than general resolution (Ben-Sasson–Wigderson 2001). CDCL p-simulates resolution (Pipatsrisawat–Darwiche 2011).
- **Plan:** an optional DAG-sharing producer; LRAT RUP-chain → resolution translation (RAT steps rejected explicitly); width and size statistics.

## Phase 10 — formalisation (planned)

- **Question:** can the certificate semantics and the soundness theorem be stated and proved in Lean 4, with a checker whose verdict is backed by the formal proof?
- **Plan:** Lean definitions of literal, clause, assignment, resolvent and certificate; a machine-checked soundness proof; then either a verified checker run by `#eval`/compilation, or a differential test of the Python checker against the Lean checker.
- **Blocking:** a Lean toolchain in CI (`elan`, Mathlib caching), which needs infrastructure confirmation.

## Candidate directions (not yet phases)

- Proof width as an explanatory variable for DPLL hardness (Ben-Sasson–Wigderson); depends on Phase 7 data.
- Parameterised and fine-grained baselines (Schöning-style local search versus DPLL); depends on Phase 8 methodology.
- Barrier review of any proposed lower-bound argument; mandatory before such an argument is recorded as anything stronger than an *unverified hypothesis*.

## Next actions

1. Review and merge Phase 8 after green CI.
2. Phase 9 or Phase 10. Recommendation: **Phase 10 (Lean formalisation of the Phase 6/7 soundness proofs)** is next. It turns the two pen-and-paper proofs that every certified result in the repository depends on into machine-checked statements. It needs a Lean toolchain in CI, which must be confirmed with the repository owner.
3. Phase 9 prerequisite: a C++ certificate producer, so that larger n and DAG-style proofs become feasible.
