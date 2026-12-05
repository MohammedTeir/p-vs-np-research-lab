# P vs NP Research Lab

A reproducible Python + C++20 research scaffold for SAT experimentation.

**Scientific limitation:** finite experiments can compare implementations and measure scaling, but cannot prove `P = NP` or `P != NP`.

## Phase 1
- Generate random k-SAT and planted k-SAT instances.
- Write and parse DIMACS CNF.
- Independently verify complete Boolean assignments.
- Provide Python and C++20 generators.
- Test correctness and reproducibility.

## Requirements
Python 3.10+, pytest, C++20 compiler, CMake 3.16+.

## Python
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
python -m pnp_lab.cli generate --vars 20 --clauses 80 --k 3 --seed 42 --out results/sample.cnf
python -m pnp_lab.cli inspect results/sample.cnf
python -m pnp_lab.cli generate --vars 20 --clauses 80 --k 3 --seed 42 --planted --out results/planted.cnf
```

## C++
```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
./build/pnp_cpp generate --vars 20 --clauses 80 --k 3 --seed 42 --out results/cpp-sample.cnf
```

Python and C++ use different PRNGs, so equal seeds do not imply byte-identical instances. Record generator, parameters, seed, software versions, and machine details for every experiment.


## Repository workflow

- `main`: stable, reviewed releases only.
- `develop`: integration branch for completed phase work.
- `phase-1-sat-foundation` through `phase-6-mathematical-research`: isolated phase branches.

### Branch flow

`phase-* -> develop -> main`

1. Implement one scoped phase on its matching `phase-*` branch.
2. Run the relevant tests and update the phase documentation.
3. Open a pull request from the phase branch into `develop`.
4. Review and merge only after CI passes.
5. When a coherent release is ready, open a separate pull request from `develop` into `main`.

Do not develop directly on `main`. Do not merge a phase branch directly into `main`.

See [docs/branching.md](docs/branching.md) and [docs/phases](docs/phases/) for the workflow and phase acceptance criteria.

Solve a DIMACS CNF instance with the Python DPLL implementation:

```bash
pnp-lab solve results/sample.cnf
pnp-lab solve results/sample.cnf --max-decisions 10000
```

The solver reports SAT, UNSAT, or UNKNOWN. A decision limit that prevents a conclusive search returns UNKNOWN, never a guessed UNSAT. SAT models are printed as signed DIMACS literals and can be checked with:

```bash
pnp-lab verify results/sample.cnf --assignment "1 -2 3"
```


## Phase 2 DPLL benchmarks

Run a reproducible planted 3-SAT sweep and write measurements to CSV:

```bash
pnp-lab benchmark --vars 20,40,60 --ratio 4.0 --k 3 --seed 42 \
  --family planted --repeats 3 --max-decisions 100000 \
  --out results/phase-2-planted.csv
```

Use `--family random` for unconstrained random k-SAT instances. The benchmark
records solver runtime, decisions, propagations, status, and SAT-model
verification. See [the Phase 2 benchmark protocol](docs/experiments/phase-2-dpll-benchmark.md)
for methodology and interpretation limits.


## Phase 4 benchmarking

The Phase 4 experiment protocol broadens the earlier small benchmark runs into an independently seeded matrix across random and planted 3-SAT families. It preserves raw per-instance observations, grouped median/P90 summaries, explicit UNKNOWN outcomes, and execution metadata.

See [the Phase 4 benchmark protocol](docs/experiments/phase-4-benchmark-protocol.md). The manual [Phase 4 Benchmark workflow](.github/workflows/phase-4-benchmark.yml) uploads separate raw and summary CSV artifacts plus machine/configuration metadata for each family.


### Structured pigeonhole benchmark

Run the structured family separately, including UNSAT instances (p pigeons, p−1 holes) and SAT controls (p pigeons, p holes):

```bash
pnp-lab pigeonhole-benchmark --pigeons 2,3,4,5,6,7,8 \
  --hole-offsets=-1,0 --max-decisions 100000 \
  --out results/pigeonhole-raw.csv \
  --summary-out results/pigeonhole-summary.csv \
  --metadata-out results/pigeonhole-metadata.json
```

See the separate [Phase 4 Structured Benchmark workflow](.github/workflows/phase-4-structured-benchmark.yml). Pigeonhole results are not pooled with the random/planted 3-SAT ratio matrix.


### First Phase 4 results

The first full default execution produced 400 formulas (200 random and 200 planted), plus a 10-instance pigeonhole smoke suite. See the [Phase 4 execution report](docs/experiments/phase-4-results-2026-12-02.md) for outcome counts, runtime summaries, UNKNOWN handling, artifact provenance, and limitations.


## Phase 5 — Complexity analysis (completed in develop)

Phase 5 added structural CNF metrics and descriptive power-law/log-log plus exponential/log-linear scaling analysis. The analysis keeps random, planted, and structured formula families separate; stratifies by outcome; and excludes decision-budget UNKNOWN cases from completed-solve scaling fits while retaining them in outcome counts.

The completed predeclared matrix and cross-runner audit are documented in the [Phase 5 protocol](docs/experiments/phase-5-complexity-protocol.md) and [Phase 5 results report](docs/experiments/phase-5-results-2026-12-03.md). The analysis primitives are in `python/pnp_lab/complexity.py`, with tests in `tests/test_complexity.py`.

A fitted slope is an empirical summary of a finite, matched dataset. It is not a proof of an asymptotic complexity class or a lower bound, and these experiments cannot resolve P versus NP.

Run the Phase 5 analysis against a raw experiment CSV:

```bash
pnp-lab complexity-analyze --input results/phase-5-random-raw.csv \
  --structure-out results/phase-5-structure.csv \
  --scaling-out results/phase-5-scaling.csv \
  --fits-out results/phase-5-fits.csv
```

The [Phase 5 Complexity Scaling workflow](.github/workflows/phase-5-scaling.yml) retains raw, structural, scaling, fit, and metadata artifacts.


## Phase 6 — Mathematical research (in progress)

Phase 6 implements a strict resolution-refutation certificate checker for propositional CNF, a soundness proof by induction, and an explicit verification-complexity analysis. The checker verifies a supplied proof; it does not discover one. See [Phase 6 scope](PHASE.md), the [certificate protocol](docs/experiments/phase-6-proof-certificates-protocol.md), and the [soundness proof](docs/experiments/phase-6-resolution-soundness.md).

Verify a resolution certificate with:

```bash
pnp-lab verify-resolution results/unsat.cnf --proof results/proof.json
```

A successful result certifies that the supplied resolution derivation ends in the empty clause. Rejection means only that the supplied certificate is invalid; it does not establish SAT. This work does not resolve P versus NP.


## Phase 7 — Certified UNSAT

UNSAT answers from the reference DPLL solver can now carry a tree-like resolution refutation, checked by the independent Phase 6 checker. See [Phase 7 scope](docs/phases/phase-7-certified-unsat.md), the [construction proof](docs/experiments/phase-7-construction-proof.md) and the [results](docs/experiments/phase-7-results-2026-12-04.md). All 68 recorded Phase 5 random UNSAT outcomes and pigeonhole UNSAT instances with 2–8 pigeons are certified.

```bash
pnp-lab solve formula.cnf --certificate proof.json
pnp-lab verify-resolution formula.cnf --proof proof.json
pnp-lab certify-experiments --input results/phase-5/run-47099947185/random-ubuntu-latest/random-raw.csv \
  --max-decisions 2000 --out certification.csv
```

The central research tracker is [docs/roadmap.md](docs/roadmap.md); the 2026-12-04 audit is [docs/audit/2026-12-04-repository-audit.md](docs/audit/2026-12-04-repository-audit.md).


## Phase 8 — Scaling methodology

Censoring-aware, outcome-unconditional scaling estimates; a literal-unbiased planted generator; and a preregistered 2 250-instance matrix in which every SAT and UNSAT outcome is independently verified. See [Phase 8 scope](docs/phases/phase-8-scaling-methodology.md), the [protocol](docs/experiments/phase-8-scaling-protocol.md) and the [results](docs/experiments/phase-8-results-2026-12-04.md).

```bash
pnp-lab scaling-analyze --input results/phase-8/*-raw.csv --out analysis.json
```

## Phase 10 — Lean 4 formalisation

The soundness of the resolution-certificate checker is proved in Lean 4 (`lean/PnP/Resolution.lean`, `theorem check_sound`), using only Lean's standard axioms `propext` and `Quot.sound`. The executable `pnpcheck` runs the proved function. In CI it agrees with the Python checker on every case of a mutation-based differential corpus. See [Phase 10 scope](docs/phases/phase-10-lean-formalization.md) and the [results](docs/experiments/phase-10-results-2026-12-04.md).

```bash
cd lean && lake build && cd ..
python -m pnp_lab.lean_bridge --checker lean/.lake/build/bin/pnpcheck --out lean-differential.csv
```

## Phase 9 — Certified C++ solving

The C++ solver attaches a tree-like resolution refutation to every UNSAT answer (`pnp_cpp solve --in F --certificate C.json`) without changing its search. An array-based Lean checker (`checkFast`, soundness machine-checked) handles certificates with millions of lines. A preregistered matrix of 1 500 instances up to n = 200 has every outcome verified. See [Phase 9 scope](PHASE.md), the [protocol](docs/experiments/phase-9-cpp-certificates-protocol.md) and the [results](docs/experiments/phase-9-results-2026-12-04.md).

```bash
python -m pnp_lab.cpp_certificates matrix --binary build/pnp_cpp --families random \
  --vars 20,40,60 --instances 10 --base-seed 1 --max-decisions 100000 --out runs.csv
```

## Phase 9b — DAG-like certificates from CDCL

`pnp_cpp solve --algorithm cdcl --certificate C.json` runs a clause-learning solver whose refutations reuse learned-clause lines (a DAG). On the same 500 formulas, these certificates are about 9.4 times shorter than the tree-like DPLL certificates at n = 200, and grow more slowly. All 220 are accepted by the Lean checker. See [Phase 9b scope](docs/phases/phase-9b-cdcl-dag-proofs.md) and the [results](docs/experiments/phase-9b-results-2026-12-04.md).

## Phase 9c — LRAT import

`pnp-lab lrat-to-resolution F.cnf --lrat P.lrat --out C.json` converts a RUP-only LRAT proof, the format written by production solvers such as CaDiCaL, into a Phase 6 resolution certificate. Each hint chain becomes a trivial-resolution derivation. The converter is not trusted: its output is re-checked by the Python checker, and can be re-checked by the Lean checker (`--lean-steps`). Completeness is proved: every proof accepted by a standard RUP-only LRAT checker converts. RAT steps are rejected, because they cannot be translated into resolution in general. `pnp-lab verify-lrat` is a reference LRAT checker. On the 500 Phase 9b formulas, all 220 CaDiCaL refutations converted and were accepted by the Lean checker. The converted certificates turned out about 1.5 times longer than the project's own CDCL certificates at n = 200, which falsifies the preregistered prediction. See [Phase 9c scope](docs/phases/phase-9c-lrat-import.md), the [conversion note](docs/experiments/phase-9c-lrat-conversion.md) and the [results](docs/experiments/phase-9c-results-2026-12-05.md).

## Phase 11 — The Phase 7 construction, machine-checked

`lean/PnP/Construction.lean` implements DPLL (unit propagation, pure literals, branching) with the Phase 7 certificate construction, and proves in Lean that it is correct. Every UNSAT answer comes with a certificate accepted by `checkFast`, and every SAT answer is a model. Only Lean's standard axioms are used. The executable `lean/.lake/build/bin/pnpsolve F.cnf P.steps` runs exactly this function. The theorem covers the Lean implementation; the Python and C++ solvers stay certified run by run. See [Phase 11 scope](PHASE.md).
