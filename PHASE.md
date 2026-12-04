# Phase 9 — Certified C++ solving at larger n

Earlier phase scopes: [Phase 6](docs/phases/phase-6-mathematical-research.md), [Phase 7](docs/phases/phase-7-certified-unsat.md), [Phase 8](docs/phases/phase-8-scaling-methodology.md), [Phase 10](docs/phases/phase-10-lean-formalization.md) (completed before this phase).

## Research questions

1. Can the C++ solver produce a resolution refutation for every UNSAT answer, without changing its search, so that its results become as trustworthy as the Python solver's?
2. Can those certificates, which are millions of lines long, be checked by a checker with a machine-checked soundness proof?
3. With certified runs up to n = 200: how do decisions and certificate size grow, and does the naive planted bias help a polarity-reading solver? (Preregistered as H9.1–H9.4.)

## Scope

This phase is the first half of the roadmap's Phase 9 (*9a*): tree-like certificates from the C++ solver, plus scalable checking. DAG-style proofs, clause learning and LRAT import (*9b*) remain planned.

## Deliverables and acceptance criteria

- [x] `pnp_cpp solve --certificate FILE`: reason tracking and trail unwinding. This is the Phase 7 construction; Lemmas U and P do not depend on the branching rule. Defensive invariant checks throw on any violation. JSON is byte-compatible with the Phase 6 grammar.
- [x] C++ unit test `test_certificates`: 3 000 random formulas × 2 pure-literal settings; identical counters with and without certificates; brute-force agreement; an independent set-based checker in the test. Passes in Release and under ASan/UBSan.
- [x] `lean/PnP/Fast.lean`: `checkFast` (arrays) with its own soundness theorem `checkFast_sound`, axioms `[propext, Quot.sound]`. `pnpcheck` uses it by default; `--reference` runs the list-based `check`.
- [x] `pnp_lab.cpp_certificates`: `fuzz`, `pigeonhole`, `matrix` (Phase 8 seed schedule; every SAT model and UNSAT certificate verified; size bound enforced).
- [x] CI: three-way differential test (Python / `checkFast` / `check`), C++ fuzz, and C++ PHP 2–8 and smoke-matrix certificates checked by both Python and Lean.
- [x] Preregistered protocol (commit 34f0c46), full matrix (1 500 instances), report.
- [ ] Green CI on the PR.

## Results (labelled)

- **Proven project-specific (machine-checked):** `checkFast_sound`.
- **Proven project-specific (paper; carries over from Phase 7):** correctness and size bound of the construction. The proofs do not use the branching rule.
- **Experimentally observed:**
  - H9.1 supported: 1 280/1 280 models and 220/220 certificates verified; certificates up to 6.3 M lines.
  - H9.2 supported: an exponential summarises random 3-SAT medians far better than a power law for n ≤ 200.
  - H9.3: the bound always held; about 11 certificate lines per decision.
  - H9.4 supported: balanced planted instances need about 11.7 times more decisions than naive ones at n = 200, CI of the log ratio [1.39, 3.26].
  - See [phase-9-results-2026-12-04.md](docs/experiments/phase-9-results-2026-12-04.md).
- **Not established:** asymptotic rates, the mechanism behind H9.4, anything about P vs NP.

## Limitations

- Resolved after the PR: the Lean checker accepted all 220 matrix certificates (CI run 47392722857, `results/phase-9/lean-full-matrix.csv`).
- The Python checker needs about 4.6 GB for an n = 200 certificate.
- Certificates are tree-like; DAG proofs would be much smaller (9b).
- One C++ solver configuration; the H9.4 mechanism needs a polarity ablation.

## Reproduction

See section 2 of the protocol. Each command is deterministic, apart from wall-clock time. `scaling-analyze` reproduces `results/phase-9/analysis.json` byte for byte.
