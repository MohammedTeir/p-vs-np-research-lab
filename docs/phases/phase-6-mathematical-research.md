# Phase 6 — Mathematical research: resolution proof certificates

## Objective

Build a small, independently checkable resolution-proof certificate pipeline for propositional CNF formulas. The goal is to make UNSAT claims auditable as finite mathematical objects and to connect the existing SAT/DPLL implementation to proof complexity.

This is a formal-methods and proof-verification phase. It is not an attempt to prove or disprove P = NP.

## Primary research question

For a CNF formula F and a proposed resolution refutation pi, can the repository define an unambiguous certificate format and a checker that verifies, in time polynomial in the encoded input and certificate length, that pi is a valid derivation of the empty clause from F?

## Mathematical scope

- A clause is a finite set of literals; a CNF formula is a finite set or ordered list of clauses.
- A resolution inference on pivot variable x derives (C minus {x}) union (D minus {not x}) from parent clauses C and D, where x is in C and not x is in D (or symmetrically).
- A resolution refutation is a finite sequence whose initial lines are clauses from F, whose later lines are valid resolvents of earlier lines, and whose final line is the empty clause.
- The checker validates the supplied derivation. It does not need to discover a refutation.
- Tautological clauses, duplicate literals, clause ordering, variable bounds, parent indices, and pivot consistency must have explicit canonical handling.
- The checker’s soundness is a mathematical property; test coverage alone is not its proof.
- Resolution completeness for propositional CNF is a known theorem. The phase will state and explain it with references, not claim it as a new result.

## Deliverables

1. A precise certificate grammar and canonical clause representation.
2. A pure checker that rejects malformed, out-of-range, forward-referencing, or invalid inference steps.
3. A proof of checker soundness by induction over certificate lines.
4. Small exhaustive tests comparing the checker and SAT truth-table semantics on bounded formulas.
5. A strict JSON certificate input format with useful failure diagnostics; canonical certificate generation is explicitly out of scope.
6. A documented complexity analysis in terms of input literal occurrences and certificate size.
7. A literature note distinguishing resolution soundness/completeness from resolution proof size and from general SAT solving.
8. An explicit list of limitations and unresolved proof obligations.

## Non-goals

- Proving P = NP or P != NP.
- Claiming a new lower bound for SAT, resolution, DPLL, or any complexity class.
- Treating benchmark curves as mathematical proof.
- Requiring the solver to find short resolution refutations for every UNSAT formula.
- Claiming that a polynomial-time checker implies a polynomial-time refutation finder.

## Acceptance criteria

- [x] The certificate format and inference rule are specified without ambiguity.
- [x] Every accepted inference is checked against its exact parent clauses and pivot.
- [x] The checker accepts valid hand-written refutations and rejects the malformed examples currently covered by unit and CLI tests; this is not an exhaustive adversarial proof.
- [x] Soundness direction tested adversarially: random and mutated certificates are compared with an independent reference semantics, and every accepted certificate is confirmed UNSAT by truth table (`tests/test_resolution_soundness.py`).
- [x] Every CLI rejection path (malformed or non-ASCII DIMACS, missing files, invalid or deeply nested JSON) exits with status 2 and a diagnostic, never a traceback.
- [x] Literature note (deliverable 7): [proof-complexity-literature.md](docs/research/proof-complexity-literature.md).
- [x] Soundness is written as a precise theorem with a complete induction proof.
- [x] Bounded exhaustive tests enumerate two-variable CNFs, build test-only resolution closures for UNSAT instances, and validate the resulting supplied certificates; rejection of a certificate is not treated as SAT.
- [x] Runtime accounting separates DIMACS/JSON input-size costs, integer decoding costs, and expected hash-set verification work, with assumptions stated.
- [x] The report separates established resolution completeness, the checker soundness theorem, implementation behavior, and claims explicitly outside scope.
- [ ] Latest PR-head CI is green and independent review is complete before merge; the live check status is tracked on PR #6 rather than duplicated here.

The checker is implemented in `python/pnp_lab/resolution.py`, exposed as `pnp-lab verify-resolution`, and covered by unit, bounded exhaustive, and CLI tests. The JSON format is an input serialization format; no certificate generator or canonical certificate writer is implemented in this phase. The soundness proof is in [phase-6-resolution-soundness.md](docs/experiments/phase-6-resolution-soundness.md). CI is tracked against the current PR head in the [PR checks](https://github.com/MohammedTeir/p-vs-np-research-lab/pull/6). The PR remains Draft pending green checks and independent review; it has not been merged.

## Audit (2026-12-04)

A repository-wide audit is recorded in [docs/audit/2026-12-04-repository-audit.md](docs/audit/2026-12-04-repository-audit.md). Phase 6 findings A-01, A-02, A-03, A-04, A-09, A-11 and A-12 were fixed with regression tests; no soundness defect was found in the checker. The research roadmap beyond Phase 6 is in [docs/roadmap.md](docs/roadmap.md).

## Implementation sequence

1. Review the current CNF representation, DIMACS parser, verifier, and test conventions.
2. Freeze the certificate semantics and edge-case policy in the protocol document.
3. Implement the checker independently of the DPLL search code.
4. Add unit, malformed-input, and bounded exhaustive tests.
5. Write the soundness proof and complexity analysis.
6. Review references and state exactly what is known versus what the implementation establishes.
7. Run CI, inspect the full diff, and open a draft PR to develop. (Completed for the current PR head; independent review remains outstanding.)

## Scientific integrity

A valid resolution refutation is a certificate of UNSAT for its input formula. The existence of a polynomial-time verifier for certificates does not establish that polynomial-size certificates exist for all UNSAT formulas, nor that such certificates can be found in polynomial time. No conclusion about P versus NP follows from this phase.
