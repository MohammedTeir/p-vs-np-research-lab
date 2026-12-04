# Phase 7 — Certified UNSAT: DPLL search trees as resolution refutations

The Phase 6 scope document is preserved at [docs/phases/phase-6-mathematical-research.md](docs/phases/phase-6-mathematical-research.md).

## Research question

For every UNSAT answer of the project's reference DPLL solver (`pnp_lab.solver.solve`), can a resolution refutation be constructed from the search itself, with size linear in the solver's counted work, such that the *independent* Phase 6 checker accepts it?

## Motivation (from the audit)

Audit finding A-05 (`docs/audit/2026-12-04-repository-audit.md`): every SAT outcome in Phases 2–5 carries a verified model, but every UNSAT outcome was an unverified solver claim. That covers 68 per runner in the Phase 5 random family and all pigeonhole UNSAT rows. Phase 6 delivered a checker but no producer, so it had never been applied to the project's own results.

## Background (established)

- DPLL search trees without clause learning correspond to tree-like resolution refutations (folklore; formalised in Beame–Kautz–Sabharwal, *JAIR* 22, 2004). Literature note B3.
- Resolution is refutation-complete (Robinson 1965), so certificates *exist*; the question here is whether this solver's search *yields* them.
- Tree-like resolution needs exponential size on PHP and on random k-CNF above a density threshold (Haken 1985; Chvátal–Szemerédi 1988; literature note C2, C4). Certificate growth on those families is therefore *expected*, not discovered.

## Hypotheses

- **H7.1 (mathematical):** the construction is correct for this solver, *including* its pure-literal rule, which is not a resolution inference.
- **H7.2 (experimental, falsifiable):** every recorded UNSAT outcome in the archived Phase 5 random corpus, and every pigeonhole UNSAT instance with 2 ≤ p ≤ 8, yields a checker-accepted certificate whose re-run reproduces the recorded decision and propagation counters. One failure would refute either a recorded UNSAT claim or H7.1.

## Model and assumptions

Certificates use the Phase 6 grammar unchanged. The producer re-executes the Phase 2 search exactly (same propagation order, same pure-literal rule, same branching heuristic, True first, same budget), so a certificate covers the same search that produced the recorded result. The C++ solver is **not** certified in this phase: the Phase 4/5 experiment results were produced by the Python solver.

## Deliverables and acceptance criteria

- [x] Construction proof with Lemma U (unit unwinding), Lemma P (pure literals) and the size proposition: [phase-7-construction-proof.md](docs/experiments/phase-7-construction-proof.md). H7.1 is proved on paper; machine-checking it is Phase 10.
- [x] `pnp_lab.certified.solve_with_certificate`; `pnp-lab solve --certificate`; `pnp-lab certify-experiments`.
- [x] Tests (`tests/test_certified.py`): identical search to `solve()` (status, assignment, decisions, propagations) on 2 000 fuzz formulas, including budgeted runs; every UNSAT certificate accepted; size bound checked; pure-literal path exercised and guarded against vacuity; PHP determinism; CLI round trip; hash-tamper rejection.
- [x] H7.2 tested: 68/68 Phase 5 UNSAT rows certified with matching counters (macOS input gives an identical table); PHP 2–8 certified. See the [results report](docs/experiments/phase-7-results-2026-12-04.md).
- [x] CI regression job: re-certifies the archived Phase 5 UNSAT rows and diffs the result against the committed table.
- [ ] Independent review and green CI on the PR.

## Results summary

- **Proven project-specific result:** construction correctness (H7.1) and the size bound "resolution lines ≤ propagations + decisions".
- **Experimentally observed:** H7.2 not refuted. All 75 targeted UNSAT claims (68 random + 7 PHP) now carry checker-accepted certificates.
- **Not established:** anything about minimum refutation size, lower bounds, or P vs NP.

## Limitations

- Certificates are tree-like and heuristic-dependent; they are upper bounds on tree-like refutation size for one search, not shortest proofs.
- Certificates for the Phase 5 corpus total about 12 MB and are not committed. They are deterministic; their SHA-256 hashes are committed, and CI regenerates and re-checks them.
- Python checker cost: about 80 000 lines (PHP 8) take a few seconds. Much larger searches would need a faster checker.
- The functional pigeonhole encoding used here differs from the encoding in Haken's theorem (literature note C2).

## Reproduction

```bash
pip install -e ".[dev]" && pytest -q
pnp-lab certify-experiments \
  --input results/phase-5/run-47099947185/random-ubuntu-latest/random-raw.csv \
  --max-decisions 2000 --out certification.csv --certificates-dir certificates
diff certification.csv results/phase-7/phase-5-random-unsat-certification.csv
```

## Scientific integrity

A certificate proves UNSAT for one formula. Certifying every UNSAT answer the project has recorded says nothing about how hard SAT is, and nothing about P versus NP.
