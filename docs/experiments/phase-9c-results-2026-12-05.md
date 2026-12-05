# Phase 9c results — CaDiCaL LRAT proofs checked through resolution (2026-12-05)

Protocol: [phase-9c-lrat-protocol.md](phase-9c-lrat-protocol.md), frozen in commit `fe30441` before any matrix data. Conversion theory: [phase-9c-lrat-conversion.md](phase-9c-lrat-conversion.md). There are no deviations from the protocol.

## 1. Setup

- **Formulas:** the 500 Phase 9b formulas (random 3-CNF, density 4.26, n = 20, 40, …, 200, 50 per n, base seed 20261205), regenerated and matched by SHA-256 (500/500 matched).
- **Solver:** CaDiCaL 3.1.0, commit `e4d9bd93af444c6575a908a24da2c4130cb2a1c7`, `cadical -q --lrat --no-binary`. Binary SHA-256 `51b159f4…ae948b` (g++, Linux x86-64 container, 4 jobs).
- **Pipeline:** `pnp_lab.lrat_experiment`: reference LRAT checker → converter → Python resolution checker → Lean `pnpcheck` (`checkFast`, soundness machine-checked). Wall time for the whole matrix: 73 s.
- **Raw data:** `results/phase-9c/cadical-raw.csv`. Analysis: `results/phase-9c/size-analysis.json`.

## 2. Preregistered hypotheses

### H9c.1 (correctness) — supported

| | count |
|---|---|
| formulas | 500 |
| status agreement with Phase 9b | 500 / 500 |
| SAT, model verified | 280 / 280 |
| UNSAT | 220 |
| LRAT accepted by the reference checker | 220 / 220 |
| converted to resolution | 220 / 220 |
| accepted by the Python checker | 220 / 220 |
| accepted by the Lean checker | 220 / 220 |
| runner errors | 0 |

So every one of the 220 UNSAT answers of an external, production solver is now backed by a resolution refutation accepted by a checker whose soundness is machine-checked in Lean. The converter, the LRAT parser and CaDiCaL itself are outside the trusted base. **Label: experimentally observed** (on these 500 formulas).

### H9c.2 (RAT incidence) — the expectation held

0 of 220 proofs contain RAT steps (negative hints), and no proof mentions a variable outside the formula (no extension variables). Under this configuration and on these formulas, CaDiCaL's LRAT is RUP-only. Other options, such as aggressive factorisation, and other formula families may differ. **Label: experimentally observed.**

### H9c.3 (directional: converted CaDiCaL certificates shorter than the project's CDCL) — falsified

The estimators are those of Phase 9b (`pnp_lab.dag_analysis`), with log ratio = log(project-CDCL lines / converted-CaDiCaL lines), so positive values mean CaDiCaL is shorter.

| n | UNSAT | median project-CDCL lines | median converted-CaDiCaL lines | median log ratio | 95 % CI |
|---|---|---|---|---|---|
| 20 | 12 | 119 | 142.5 | −0.126 | [−0.367, −0.033] |
| 40 | 14 | 491.5 | 625.5 | −0.152 | [−0.504, 0.014] |
| 60 | 21 | 1 215 | 2 109 | −0.435 | [−0.741, −0.355] |
| 80 | 19 | 2 752 | 4 664 | −0.484 | [−0.642, −0.418] |
| 100 | 30 | 6 296 | 12 225.5 | −0.613 | [−0.863, −0.414] |
| 120 | 24 | 12 030 | 25 523 | −0.749 | [−0.813, −0.631] |
| 140 | 29 | 25 550 | 57 005 | −0.693 | [−0.813, −0.614] |
| 160 | 24 | 71 258.5 | 108 255 | −0.468 | [−0.603, −0.395] |
| 180 | 22 | 123 567 | 207 602 | −0.441 | [−0.591, −0.415] |
| 200 | 25 | 248 538 | 357 658 | **−0.409** | **[−0.504, −0.313]** |

At n = 200 the CI lies entirely below 0, so by the decision rule **H9c.3 is falsified**. The converted CaDiCaL certificates are about e^0.41 ≈ 1.5 times *longer* than the project's own CDCL certificates. The direction is the same at every n.

The fitted exponential growth rates are 0.0410 (project CDCL, CI [0.0401, 0.0424]) and 0.0421 (converted CaDiCaL, CI [0.0414, 0.0435]). The difference is −0.0012, CI [−0.0023, −0.0002]. That is a small and barely detectable difference in the same direction. No direction was preregistered for growth in Phase 9c, so this is descriptive.

As announced in the frozen protocol, the pilot had already pointed this way. The hypothesis was kept rather than reversed after the pilot. The falsification is therefore a genuine test outcome, not a post-hoc framing.

## 3. Exploratory observations (not preregistered)

| n | median project conflicts | median CaDiCaL LRAT lemmas | lines per conflict (project) | lines per lemma (CaDiCaL) | median solve ms (project / CaDiCaL) |
|---|---|---|---|---|---|
| 100 | 512 | 960.5 | 12.8 | 12.9 | 5.6 / 8.7 |
| 140 | 1 919 | 4 169 | 13.8 | 14.0 | 25.6 / 39.8 |
| 200 | 15 967 | 22 935 | 15.5 | 15.8 | 558 / 314 |

- The number of resolution lines per derived clause is almost identical for the two solvers. The difference in certificate length comes from CaDiCaL's proofs containing more lemmas. These include inprocessing lemmas (for example vivification and probing), not only conflict clauses. "LRAT lemmas" and "conflicts" are not the same quantity, so this is a description, not a causal account.
- CaDiCaL is faster in wall time at n = 200 (median 314 ms vs 558 ms). Shorter solving does not imply shorter proofs. The project's H9c.3 motivation (clause minimisation shortens certificates) conflated the two.
- No lemma was strengthened during conversion (0 in 220 proofs). CaDiCaL's hint chains apparently never contain units implied by smaller derived clauses. The strengthening path of the converter is exercised only by the tests.
- Cost of checking. The converter needs a median of 2.4 s at n = 200. The Lean checker needs a median of 0.48 s and at most 1.09 s.
- Reproducibility. Re-running the whole matrix with the same binary gave 220/220 byte-identical certificates and identical verdicts (`--compare`). CI rebuilds CaDiCaL at the pinned commit (`lrat-matrix.yml`). On GitHub's runner this produced a *different* binary (SHA-256 `0303a627…203151`), yet it reproduced all 500 verdicts and **all 220 certificates byte for byte** (run on `f5a8932`). Before the data were committed, a run on `fe30441` had independently obtained the same summary (220/220 converted and Lean-accepted).

## 4. What this does and does not show

- **Shows:** for these 220 formulas, the UNSAT claims of a production solver are certified by a machine-checked checker, through a conversion whose completeness is proved. The project's own CDCL yields shorter resolution certificates than converted CaDiCaL proofs on this family and range.
- **Does not show:** anything about minimum proof size, about CaDiCaL in other configurations or on structured formulas, or about asymptotics. Both producers grow exponentially, as Chvátal–Szemerédi requires (literature note C4). Nothing here bears on P vs NP.

## 5. Reproduction

```bash
# CaDiCaL at commit e4d9bd93af444c6575a908a24da2c4130cb2a1c7: ./configure && make
python -m pnp_lab.lrat_experiment --solver $CADICAL \
  --rows results/phase-9b/random-cdcl-raw.csv --lean lean/.lake/build/bin/pnpcheck \
  --jobs 4 --out cadical-raw.csv --compare results/phase-9c/cadical-raw.csv
python -m pnp_lab.dag_analysis --dpll results/phase-9b/random-cdcl-raw.csv \
  --cdcl results/phase-9c/cadical-raw.csv --out size-analysis.json
```

The analysis reproduces `results/phase-9c/size-analysis.json` byte for byte from the committed raw data.
