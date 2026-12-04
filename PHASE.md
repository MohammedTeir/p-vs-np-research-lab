# Phase 10 — Lean 4 formalisation of resolution-certificate soundness

Earlier phase scopes: [Phase 6](docs/phases/phase-6-mathematical-research.md), [Phase 7](docs/phases/phase-7-certified-unsat.md), [Phase 8](docs/phases/phase-8-scaling-methodology.md). Phase 9 (beyond tree-like resolution) is planned and has not started; it was deferred in favour of this phase (see `docs/roadmap.md`).

## Research questions

1. Can the Phase 6 certificate semantics and its soundness theorem be stated and proved in Lean 4, so that the proof is machine-checked rather than on paper only?
2. Can the *same* function that the theorem is about be run as an executable checker on the project's certificates?
3. Does that executable agree with the Python checker (`pnp_lab.resolution`) on every Phase 7 certificate and on systematic mutations of them?

## Motivation

Every UNSAT claim in the repository (Phases 5, 7, 8) is backed by a resolution certificate accepted by the Phase 6 checker. The checker's soundness had only a pen-and-paper proof (`docs/experiments/phase-6-proof-certificates-protocol.md`). Roadmap Phase 10.

## Scope

- In scope: literals, clauses, assignments, resolvent, certificate steps, the checker, and the soundness theorem, in Lean 4 core (no Mathlib), toolchain pinned to `v4.15.0`.
- Out of scope (later): a formal statement of the Phase 7 construction (DPLL → refutation), completeness of resolution, parser verification, and any proof-complexity lower bound.

## Deliverables and acceptance criteria

- [x] `lean/PnP/Resolution.lean`: definitions and `theorem check_sound : check f p = true → ∀ a, cnfTrue a f = false`, together with the per-line invariant `run_sound` (every derived line is true under every model of `f`).
- [x] Kernel-evaluated examples covering acceptance in both pivot orientations and rejection of a wrong pivot, a negative pivot, a forward reference, a non-empty final line, and the empty certificate.
- [x] `lean/Main.lean`: executable `pnpcheck FORMULA.cnf PROOF.steps` that runs exactly `PnP.check`.
- [x] `pnp_lab.lean_bridge`: JSON → step-format conversion, deterministic certificate mutations, and a differential driver.
- [x] CI job `lean-formalization`: installs elan, rejects `sorry`/`admit`/`axiom` in the sources, runs `lake build` (which type-checks every proof), prints the axioms of `check_sound` and fails on anything other than `propext`, `Classical.choice` and `Quot.sound`, then runs the differential check and fails on any disagreement.
- [ ] Green CI on the PR.

## Results (labelled)

- **Proven project-specific result, machine-checked:** soundness of the Lean model of the Phase 6 checker (`check_sound`). This restates a standard fact (soundness of resolution, literature note) for this project's concrete checker; no novelty is claimed for the theorem.
- **Experimentally observed:** agreement between the Lean executable and the Python checker on the corpus below. This is evidence that the Python checker implements the Lean model, not a proof of it.
- Corpus: the 68 archived Phase 5 UNSAT rows (re-certified with `solve_with_certificate`) and PHP 2–7, i.e. 74 certificates, each with up to 10 deterministic mutations (814 cases). Numbers from CI are reported in `docs/experiments/phase-10-results-2026-12-04.md`.

## Trusted computing base and limitations

- Trusted: the Lean kernel and compiler; the DIMACS and step-format parsers in `Main.lean`; the JSON → step conversion in `lean_bridge.py`. None of these is verified.
- The Lean checker models clauses as lists and the Python checker as sets. Equivalence of verdicts is tested, not proved.
- The Lean checker has no variable-range checks. Soundness does not need them; for well-formed formulas they cannot change a verdict (a pivot above `n_vars` never matches a literal).
- `run` appends to a list and looks lines up by index, so the executable is quadratic in certificate length. That is acceptable for the corpus (largest: PHP 7). Larger certificates need an array-based checker proved equal to `check`.
- The theorem covers the checker, not the Phase 7 producer. Producer bugs can only cause rejections, never false acceptances.

## Reproduction

```bash
# Lean toolchain via elan (https://github.com/leanprover/elan), then:
cd lean && lake build && lake env lean AxiomCheck.lean && cd ..
python -m pip install -e ".[dev]"
python -m pnp_lab.lean_bridge --checker lean/.lake/build/bin/pnpcheck --max-pigeons 7 --out lean-differential.csv
```
