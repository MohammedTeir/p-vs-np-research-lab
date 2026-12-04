# Repository audit — 2026-12-04

**Scope.** Every remote branch (`main`, `develop`, `phase-1` … `phase-6`), the full
history, PRs #1–#6, all source under `python/` and `cpp/`, all tests, all six
workflows, and every document under `docs/`. Audited head: `phase-6-mathematical-research`
@ `1f2c077` (PR #6, Draft, CI green on all four jobs at audit time).

**Method.** Line-by-line reading; a mathematical check of each algorithm against
its specification; adversarial CLI inputs; differential fuzzing (Python DPLL vs
C++ DPLL vs brute force); a full independent re-run of the Phase 5 matrix; and a
row-by-row comparison with the archived CI artifacts.

**Labels.** Every result below carries one of these labels: *Established theorem*
(published, with a reference), *Proven project-specific result* (proved here,
with the proof given), *Experimentally observed*, *Conjecture*, or *Unverified*.

## 1. Summary

The core algorithms are correct as far as this audit could determine. No
soundness defect was found in the resolution checker, the DIMACS readers, the
model verifier, or either DPLL implementation. The confirmed defects are in
input robustness, Python/C++ consistency, and test coverage; all of these are
fixed on this branch. The most important open problems are **methodological**:
UNSAT outcomes have never been certified (A-05), and some Phase 5 scaling fits
are statistically uninformative (A-06). Neither is a code bug. Both determine
how far the existing results can be trusted, and they motivate Phases 7 and 8
(see `docs/roadmap.md`).

| ID | Severity | Area | Status |
|---|---|---|---|
| A-01 | Medium | Phase 6 CLI robustness | Fixed |
| A-02 | Medium | Phase 6 test coverage (soundness direction) | Fixed |
| A-03 | Medium | DIMACS grammar divergence (Python) | Fixed |
| A-04 | Low | DIMACS comment divergence (C++) | Fixed |
| A-05 | High (methodology) | UNSAT outcomes are uncertified in Phases 2–5 | Resolved by Phase 7 (Python-solver results) |
| A-06 | High (methodology) | Phase 5 fits: status-conditioned, tiny cells, censoring | Resolved by Phase 8 (new estimators, re-analysis) |
| A-07 | Medium (methodology) | Planted generator has a provable literal bias | Balanced generator added (Phase 8); effect on reference solver not detected (H8.2) |
| A-08 | Low | Percentile-bootstrap median CI with n = 10 | Order-statistic CI added (Phase 8); Phase 4 summary CSVs unchanged |
| A-09 | Low | Undefined behaviour negating `INT_MIN` in `write_dimacs` | Fixed |
| A-10 | Info | SATLIB `%` trailer unsupported | Documented limitation |
| A-11 | Low | Phase 6 deliverable 7 (literature note) missing | Fixed |
| A-12 | Low | CI not run on PRs into phase branches | Fixed |
| A-13 | Medium | Raw experimental data held only in expiring artifacts | Fixed (Phase 5 archive; Phase 3/4 archive in Phase 8) |
| A-14 | Info | Python and C++ generators differ for the same seed | Documented |
| A-15 | Low | `verify_assignment` accepts short assignments | Fixed |
| A-16 | Medium | Lean checker resolvent keeps duplicate literals; stack overflow on DAG certificates | Fixed |

## 2. Findings

### A-01 — `verify-resolution` crashes with a traceback on malformed input (Medium, fixed)

- **Location:** `python/pnp_lab/cli.py:179` (at `1f2c077`): `read_dimacs` was called outside the `try`; the handler did not catch `RecursionError`.
- **Explanation:** A malformed or non-ASCII DIMACS file, a missing formula file, or a deeply nested JSON proof made the command die with an uncaught Python exception instead of the documented diagnostic and exit status 2.
- **Why it matters:** A certificate checker is a trust boundary. Its behaviour on adversarial input must be specified, and an uncaught exception is not a specified outcome. Soundness was not affected: no input was ever *accepted* wrongly.
- **Reproduction:** `printf 'p cnf 1 2\n1 0\n-1\n' > bad.cnf; pnp-lab verify-resolution bad.cnf --proof p.json` gave `ValueError: unterminated clause` with a traceback. A proof made of `{"steps": [[[[…]]]]}` nested 100 000 deep gave `RecursionError`.
- **Fix:** commit `a39d650`. Regression tests in `tests/test_cli.py` cover malformed, non-ASCII and header-less DIMACS, missing files, nesting 200 000 deep, and non-integer JSON numbers (`1.0`, `NaN`, `Infinity`, `true`, `"1"`, `null`).

### A-02 — Phase 6 tests exercised only the completeness direction (Medium, fixed)

- **Location:** `tests/test_resolution.py:171-183`.
- **Explanation:** The bounded exhaustive test builds *valid* certificates for UNSAT formulas and checks that they are accepted. The property that justifies a checker, **accept ⇒ UNSAT**, was tested only through a few hand-written rejections. The protocol itself listed mutation testing as future work.
- **Fix:** commit `184eeea` adds `tests/test_resolution_soundness.py`:
  - 9 600 random and mutated certificates over formulas with at most 4 variables (including empty and tautological clauses). Each is checked against an independently written reference semantics. Every accepted certificate is confirmed UNSAT by truth table, and every derived clause is confirmed to be entailed by F. Observed: 3 419 accepted and 6 181 rejected, with zero disagreements (*experimentally observed*).
  - An exhaustive check that the resolvent does not depend on pivot orientation (see Lemma L1 in §3).

### A-03 — The Python DIMACS reader accepted tokens the C++ reader rejects (Medium, fixed)

- **Location:** `python/pnp_lab/dimacs.py:28,35` (at `1f2c077`).
- **Explanation:** Python's `int()` accepts `1_0` (= 10) and `+1`. The C++ reader rejects both. As a result, `p cnf 1_0 2 / 1_0 0 / -10 0` was read by Python as an UNSAT formula over 10 variables and rejected by C++. The header keyword was also checked only as a prefix (`px cnf …` was accepted).
- **Fix:** commit `4efa0ab`. Both readers now use the grammar `-?[0-9]+` for literals and `[0-9]+` for header counts, and the keyword must be exactly `p`. Ten new rejection tests were added.

### A-04 — The C++ reader rejected comment lines without a space (Low, fixed)

- **Location:** `cpp/src/main.cpp:42` (at `1f2c077`).
- **Explanation:** C++ treated only the exact token `c` as a comment, so `comment …` or `c-…` lines were errors. Python treats any line starting with `c` as a comment.
- **Fix:** commit `4823b17`, plus the CTest cases `attached_comment`, `plus_sign_literal` and `underscore_literal`.

### A-05 — UNSAT outcomes are never independently certified (High, methodology)

- **Location:** `python/pnp_lab/benchmark.py:77-80`, `structured.py:55-58` and `complexity.py:271-274` verify SAT models only. No code path checks an UNSAT claim.
- **Explanation:** Every SAT outcome in Phases 2–5 carries a checked model. Every UNSAT outcome (for example the 68 per runner in the Phase 5 random family, and all pigeonhole UNSAT rows) rests on trusting the solver. Phase 6 built a checker but no producer, so the checker has never been applied to the project's own results.
- **Evidence gathered in this audit:** differential fuzzing over 1 500 random formulas (n ≤ 7, m ≤ 25, including empty, duplicate and tautological clauses) found zero disagreements between Python DPLL, C++ DPLL and truth tables (*experimentally observed*). This supports the claims but is not a certificate.
- **Recommendation:** Phase 7: a proof-producing DPLL whose UNSAT answers carry tree-like resolution refutations, checked by the Phase 6 checker.

### A-06 — Phase 5 scaling fits are statistically uninformative in several strata (High, methodology)

- **Location:** `python/pnp_lab/complexity.py:155-237`; data in `results/phase-5/run-47099947185/*/random-scaling.csv`.
- **Explanation:**
  1. **Tiny cells.** Fits use per-cell medians split by *outcome*. For example, random/ratio 4.0/UNSAT is fitted from three medians computed from 1, 2 and 1 instances. Random/4.26/UNSAT at n = 100 has 2 instances. A two-parameter fit to three such points has one residual degree of freedom.
  2. **Selection bias.** Conditioning on the outcome selects instances by a property of the very random formula whose difficulty is being measured. P(SAT) at a fixed ratio changes with n, so the conditional distributions are not comparable across n. Slopes are therefore not estimates of any fixed population quantity.
  3. **Censoring.** UNKNOWN (budget-censored) instances are dropped. Dropping right-censored observations biases medians *downwards*, and the bias grows with n because censoring becomes more frequent.
- **Recommendation (Phase 8):** report unconditional medians per (family, ratio, n), treating UNKNOWN as right-censored at the budget. The sample median is still identified while fewer than half the observations are censored. Enforce a minimum cell size, bootstrap the fitted parameters, and increase the number of seeds. Keep outcome-conditioned tables only as clearly labelled secondary descriptions.

### A-07 — The planted generator has a provable literal–witness bias (Medium, methodology)

- **Location:** `python/pnp_lab/generator.py:14-32`.
- **Proven project-specific result.** For k = 3, each literal of a generated clause agrees with the planted witness with probability exactly **13/24 ≈ 0.5417**.
  *Proof.* Before repair, the number of true literals J ~ Bin(3, 1/2). Clauses with J = 0 (probability 1/8) are repaired by flipping exactly one literal, giving J = 1. After repair, P(J=1) = 3/8 + 1/8 = 1/2, P(J=2) = 3/8 and P(J=3) = 1/8. So E[J] = 1/2 + 3/4 + 3/8 = 13/8, and the per-literal agreement rate is (13/8)/3 = 13/24. ∎
- **Experimentally observed:** 0.54100 over 200 instances (n = 100, m = 426). A per-variable majority vote recovered 61.9 % of witness bits over 50 instances.
- **Consequence:** planted instances leak the witness through literal polarity. The C++ solver's preferred-value rule (majority polarity, `cpp/src/solver.cpp:284`) can exploit this, so the observed "easiness" of planted instances is not evidence about hidden-solution hardness. Barthel et al. (2002) designed generators specifically to avoid such correlations.
- **Recommendation:** label the current generator "naive single-flip planted" in the docs; add a balanced (q-hidden) or rejection-sampled planted family before drawing planted-vs-random conclusions.

### A-08 — Percentile-bootstrap CI for a median from n = 10 (Low)

- **Location:** `python/pnp_lab/experimental.py:24-35`.
- **Explanation:** The percentile bootstrap of a sample median is known to have poor coverage for small n and discrete data (here, integer decision counts with many ties). The intervals are reported as "95 % CI" without a coverage caveat.
- **Recommendation:** use the distribution-free order-statistic (binomial) interval for the median, or document the coverage caveat.

### A-09 — Undefined behaviour in C++ `write_dimacs` (Low, fixed)

- **Location:** `cpp/src/cnf.cpp:9` (at `1f2c077`): `lit < 0 ? -lit : lit` overflows for `INT_MIN`.
- **Fix:** commit `4823b17` widens to 64 bits before negating.

### A-10 — SATLIB `%` trailer (Info)

SATLIB `uf*/uuf*` files end with `%` and `0`. Both readers reject them. This is now recorded as a known limitation; strict rejection is the safer default for a checker.

### A-11 — Phase 6 deliverable 7 missing (Low, fixed)

`PHASE.md` promised "a literature note distinguishing resolution soundness/completeness from resolution proof size and from general SAT solving". The protocol cited only Robinson (1965) and Cook (1971). Fixed by `docs/research/proof-complexity-literature.md`, which states each theorem with what it does and does not establish.

### A-12 — CI did not run on pull requests into phase branches (Low, fixed)

`.github/workflows/ci.yml` restricted `pull_request` to `main`/`develop`, so stacked review PRs went unvalidated. Fixed in `0cad1e3`.

### A-13 — Raw data only in expiring Actions artifacts (Medium)

The Phase 5 results report links artifacts that expire on 2027-03-03. Fixed for Phase 5: `results/phase-5/run-47099947185/` holds byte-identical copies with `SHA256SUMS`. All 800 rows were reproduced independently with zero non-runtime differences (*experimentally observed*). Phase 4 artifacts should be archived the same way.

### A-14 — Python and C++ generators are different distributions per seed (Info)

The C++ generator uses `std::mt19937_64` plus `std::shuffle`; Python uses `random.Random.sample`. The same `(n, m, k, seed)` gives different formulas. Cross-language comparisons must exchange DIMACS files (as `tests/cross_language_solver_check.py` does), never seeds. The C++ generator also shuffles all n variables per clause (O(n·m)); this is a performance note, not a correctness issue.

### A-15 — `verify_assignment` accepts assignments shorter than n (Low, fixed)

`python/pnp_lab/verifier.py:5` treats out-of-range literals as false instead of rejecting a short assignment. The CLI path is protected by `parse_signed_assignment`, which requires every variable. Library callers are not protected.

- **Soundness impact:** none. An out-of-range literal counts as false, so the function could only wrongly *reject*. Accepting a short assignment that satisfies every clause is semantically correct for any extension. The defect is an unclear contract, not a false acceptance.
- **Fix:** optional `n_vars` argument. When it is given, the assignment length, value types and literal range are validated and violations raise `ValueError`. All in-repository callers (CLI `verify`, `benchmark`, `structured`) now pass `n_vars`. Tests in `tests/test_verifier.py`.

### A-16 — Lean checker resolvent kept duplicate literals (Medium, fixed; found in Phase 9b)

- **Location:** `lean/PnP/Resolution.lean`, `resolve` (as merged in #10): the resolvent was `remove x c ++ remove (-x) d`.
- **Explanation:** a literal present in both parents appeared twice in the resolvent. In tree-like certificates (Phases 7 and 9) every line is used once, so duplication stays bounded. In DAG-like CDCL certificates a learned line is reused many times, so duplicate counts can grow exponentially along reuse chains. The non-tail-recursive `remove` then overflowed the stack.
- **Impact:** availability only. `pnpcheck` aborted ("Stack overflow detected") on CDCL certificate seed 25261258 (n = 120) in CI run 47395980833, after accepting 220 DPLL and 114 CDCL certificates. **Soundness was never affected:** a crash cannot produce `ACCEPT`, and `lean-recheck` treats a crash as an error, not as a verdict.
- **Fix:** a duplicate-free resolvent (`addAll`, `resolvent`); the soundness proofs (`resolvent_sound`, then `check_sound` and `checkFast_sound` unchanged in statement) re-checked by Lean; a kernel-evaluated DAG example with a reused line.

## 3. Verified correctness arguments

These are the arguments behind the "no defect found" conclusions. A reviewer should check them.

- **L1 (Proven project-specific result): the resolvent is well defined.** If both orientations apply to (A, B, x), then x, ¬x ∈ A ∩ B, so both orientations yield A ∪ B. The checker's choice of the first orientation is therefore immaterial. Verified exhaustively over every clause on two variables (`test_resolvent_is_independent_of_pivot_orientation`).
- **Checker soundness.** The induction proof in `phase-6-resolution-soundness.md` was re-checked and found complete. Duplicate-literal normalisation preserves semantics. Retaining tautologies is sound because tautologies are valid.
- **DPLL with pure-literal elimination is satisfiability-preserving** (*established*; Davis & Putnam 1960, Davis–Logemann–Loveland 1962). Both implementations compute purity only over clauses not yet satisfied, which is the condition the argument needs.
- **C++ two-watched-literal invariant.** Unit clauses (watch slots {0,0}), duplicate-literal clauses and tautologies were traced by hand. Watches are not restored on backtrack; this is safe here because backtracking is chronological and decisions happen only after propagation reaches a fixpoint. The SAT branch assigns unassigned variables to false only when no unsatisfied clause contains an unassigned variable; because propagation never leaves a falsified clause unreported, every clause is then satisfied. Corroborated by the differential fuzzing in A-05 and by the ASan/UBSan CTest build.
- **Phase 6 complexity claim.** "No derived clause has more than M distinct literals" holds, because every derived clause is a subset of the set of literals occurring in F. The tighter bound min(M, 2n) also holds.

## 4. Reproduction

```bash
pip install -e ".[dev]" && pytest -q                    # 137 tests
cmake -S . -B build && cmake --build build && ctest --test-dir build   # 12 tests
# Sanitizers (as in CI):
cmake -S . -B bsan -DCMAKE_BUILD_TYPE=Debug \
  -DCMAKE_CXX_FLAGS="-fsanitize=address,undefined" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address,undefined" && cmake --build bsan && ctest --test-dir bsan
# Phase 5 re-run: see results/phase-5/run-47099947185/README.md
```

## 5. What this audit does not establish

It does not prove either solver correct; it gives arguments and finite evidence.
It does not certify any UNSAT result (that is Phase 7). It makes no statement
about P versus NP.
