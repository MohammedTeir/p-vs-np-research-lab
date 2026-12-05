# Phase 11 — The Phase 7 construction, machine-checked in Lean

Earlier phase scopes: [Phase 6](docs/phases/phase-6-mathematical-research.md), [Phase 7](docs/phases/phase-7-certified-unsat.md), [Phase 8](docs/phases/phase-8-scaling-methodology.md), [Phase 9a](docs/phases/phase-9a-cpp-certificates.md), [Phase 9b](docs/phases/phase-9b-cdcl-dag-proofs.md), [Phase 9c](docs/phases/phase-9c-lrat-import.md), [Phase 10](docs/phases/phase-10-lean-formalization.md).

## Research question

Phase 7 proved on paper ([construction proof](docs/experiments/phase-7-construction-proof.md)) that DPLL with unit propagation, pure-literal elimination and branching yields a tree-like resolution refutation on every UNSAT run. The proof uses Lemma U (unit unwinding), Lemma P (pure literals need no step) and the decision combination. Phase 10 listed this as open: "the Phase 7 construction (DPLL → refutation) is not formalised". Can the construction be stated and proved in Lean 4, with an executable solver whose UNSAT answers are certified *by theorem*, not only by checking each run?

## Deliverables and acceptance criteria

- [x] `lean/PnP/Construction.lean`, in Lean core with no Mathlib, like Phase 10. It contains 41 theorems and no `sorry`. Axioms: `propext` and `Quot.sound` only (`AxiomCheck.lean`, enforced in CI).
  - `search`: DPLL over partial assignments (lists of true literals). Rules in order: conflict, all satisfied, unit, pure, decision (positive branch first). It returns a proof tree and its clause. A closed child whose clause does not mention the decision variable closes the node alone, without searching the other branch.
  - `lemmaU`, `lemmaP`, `decision_res`, `falsified_drop`: the three steps of the paper proof.
  - `search_correct`: by induction on the depth bound, for a consistent assignment σ, a closed result's tree computes its clause D, σ falsifies D, and every literal of D occurs in an input clause σ does not satisfy. A `sat` result is a consistent assignment satisfying every clause.
  - `runA_steps`, `steps_checkFast`: the flattened tree is accepted by `checkFast` (Phase 9a).
  - `solve_unsat_sound`: an UNSAT answer comes with a certificate that `checkFast` accepts, so the formula has no model. `solve_sat_sound`: a SAT answer is a model.
  - `resolve_isSome`: the pivot conditions the construction establishes make every resolution succeed. So the `none => unknown` branches after a resolution are unreachable.
- [x] Executable `pnpsolve FORMULA.cnf PROOF.steps` (`lean/SolveMain.lean`). It runs `PnP.solve`, writes the certificate in the `pnpcheck` format, and re-checks it with `checkFast` as a guard. The DIMACS parser was moved unchanged from `Main.lean` to `PnP/Dimacs.lean` and is shared by both executables.
- [x] Tests (`tests/test_lean_solver.py`, 52): status agreement with the Python solver on PHP 2–6 and 40 random 3-CNF formulas with n ≤ 40; every model verified; every certificate accepted by the Python checker and `pnpcheck`; edge cases (empty clause, no clauses, tautologies, duplicate literals); parse errors. A CI step was added to the Lean job, and the CI hygiene grep now also covers `SolveMain.lean`.
- [x] Green CI on PR #17 (push and pull-request runs, including the Lean job with `pnpsolve` tests and the axiom check).

## Results (labelled)

- **Machine-checked (Lean 4, standard axioms only):** correctness of the Phase 7 construction (Lemmas U and P, decision combination, flattening) for the Lean implementation `search`. UNSAT answers of `pnpsolve` are certified by theorem; SAT answers are models by theorem.
- **What the formalisation made explicit.** The paper proof of Lemma P argues informally about the clauses "used after p". The formal proof carries this as an invariant (`Origin`): every literal of a derived clause comes from an input clause with no true literal under the current assignment. It also needs two hypotheses the paper leaves implicit: the partial assignment is consistent, and assigned literals are nonzero. No error in the paper proof was found.
- **Experimentally observed:** `pnpsolve` agrees with the Python solver on all test formulas. For scale: PHP 7 takes 0.5 s (11 725 lines), and random 3-CNF with n = 80 takes 13 s, because list-based assignments are slow.

## Limitations (not established)

- The theorems concern the Lean implementation. The Python and C++ solvers implement the same rules with different data structures and orders. Their UNSAT answers remain certified per run, by checking each certificate, not by this theorem.
- The search is bounded by a depth parameter (`fuel`). Nothing is proved when it runs out (`unknown`), and termination within the chosen bound is argued informally, not proved.
- The DIMACS parser and the output code of `pnpsolve` are trusted glue, as in Phase 10.
