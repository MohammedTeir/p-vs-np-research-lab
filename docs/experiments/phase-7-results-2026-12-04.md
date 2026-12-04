# Phase 7 results — certified UNSAT (2026-12-04)

Environment: Linux x86_64 container, Python 3.13. All quantities except wall time are deterministic. Raw tables: `results/phase-7/`.

## H7.2 — archived Phase 5 random corpus

Input: `results/phase-5/run-47099947185/random-ubuntu-latest/random-raw.csv` (decision budget 2 000).

| Quantity | Value |
|---|---:|
| Recorded UNSAT rows | 68 |
| Formula hashes reproduced | 68 |
| Re-runs reproducing recorded `decisions` and `propagations` | 68 |
| Certificates accepted by the Phase 6 checker | **68** |
| Certificates re-checked in a separate `pnp-lab verify-resolution` process | 8 (sample) |

Running the macOS artifact through the same pipeline produced a byte-identical certification table. The 131 SAT rows already had verified models, and the single UNKNOWN row stays UNKNOWN. **Every conclusive outcome in the Phase 5 random corpus is now independently checkable.** *(Experimentally observed.)*

Descriptive certificate statistics (per cell: number of certified instances, then medians):

| ratio | n | certified | lines | decisions | max width |
|---|---:|---:|---:|---:|---:|
| 4.00 | 20 | 1 | 121 | 12 | 6 |
| 4.00 | 40 | 2 | 628.5 | 47.5 | 11 |
| 4.00 | 60 | 1 | 1 596 | 100 | 17 |
| 4.26 | 20 | 3 | 108 | 9 | 7 |
| 4.26 | 40 | 4 | 562 | 35 | 10.5 |
| 4.26 | 60 | 5 | 1 829 | 105 | 15 |
| 4.26 | 80 | 3 | 5 687 | 305 | 19 |
| 4.26 | 100 | 2 | 18 384 | 951 | 25.5 |
| 5.00 | 20 | 8 | 127 | 7 | 6.5 |
| 5.00 | 40 | 9 | 485 | 31 | 10 |
| 5.00 | 60 | 10 | 1 116 | 61 | 14.5 |
| 5.00 | 80 | 10 | 3 055 | 148 | 19 |
| 5.00 | 100 | 10 | 11 256.5 | 518.5 | 22 |

These are UNSAT-conditioned cells, so audit finding A-06 applies: several cells contain 1–3 instances. No growth model is fitted here.

## H7.2 — pigeonhole PHP^{p}_{p−1}, 2 ≤ p ≤ 8 (budget 100 000)

| p | vars | clauses | decisions | propagations | certificate lines | max width | verified |
|---:|---:|---:|---:|---:|---:|---:|:---:|
| 2 | 2 | 3 | 0 | 2 | 5 | 2 | ✔ |
| 3 | 6 | 12 | 1 | 10 | 19 | 2 | ✔ |
| 4 | 12 | 34 | 6 | 56 | 74 | 5 | ✔ |
| 5 | 20 | 75 | 30 | 297 | 315 | 11 | ✔ |
| 6 | 30 | 141 | 163 | 1 732 | 1 643 | 19 | ✔ |
| 7 | 42 | 238 | 1 027 | 11 654 | 10 590 | 29 | ✔ |
| 8 | 56 | 372 | 7 487 | 89 505 | 79 970 | 41 | ✔ |

From p = 5 to p = 8, consecutive line counts grow by factors of 5.2, 6.4 and 7.6. *Experimentally observed and descriptive only.* Super-polynomial growth of resolution refutations of PHP is an established theorem for the standard encoding (Haken 1985). These seven points neither confirm nor extend it. The project's encoding adds functional clauses (literature note C2), which these runs do not address.

## Size proposition check

For every certificate: resolution lines ≤ propagations + decisions (Proposition, construction proof). It holds in all 75 runs above and in 2 000 fuzz formulas (`tests/test_certified.py`).

## Adversarial review

- *Could the checker and producer share a bug?* They share no code. The checker (`resolution.py`) recomputes every resolvent from the input formula; the producer's own clause bookkeeping is never serialised. Phase 6 soundness tests attack the checker separately.
- *Does certification certify the recorded run, or a different search?* Formula hashes and both work counters match the recorded rows exactly, so it is the same deterministic search.
- *Is the pure-literal case actually exercised?* Yes: `test_pure_literals_occur_in_certified_unsat_runs` requires more than 10 UNSAT runs containing pure assignments, each certified.
- *Failure mode of the claim:* if a solver change altered the search, the CI regression diff would fail. This is intended: it signals that recorded results no longer correspond to the code.

## Not established

Minimum refutation sizes, any lower bound, hardness of random 3-SAT at finite n, or anything about P vs NP.
