# P vs NP Research Lab

A reproducible Python + C++20 research scaffold for SAT experimentation and proof-certificate research.

**Scientific limitation:** finite experiments and proof-checking software do not by themselves prove `P = NP` or `P != NP`.

## Repository workflow

- `main`: stable, reviewed releases only.
- `develop`: integration branch for completed phase work.
- `phase-*`: isolated phase workstreams.

Branch flow: `phase-* -> develop -> main`. Phase pull requests target `develop`; release pull requests target `main`. See [branching strategy](docs/branching.md).

## Existing capabilities

The repository includes:
- Random and planted k-SAT generation, DIMACS parsing, and independent SAT assignment verification.
- Python DPLL and C++20 solver implementations.
- Reproducible benchmark tooling, including structured pigeonhole instances.
- Phase 5 CNF structural metrics and descriptive empirical scaling analysis.

## Phase 5 — Complexity analysis

Phase 5 is **completed and merged into develop**. It added structural CNF metrics and descriptive power-law/log-log plus exponential/log-linear scaling analysis. The full predeclared matrix ran on Ubuntu x86_64 and macOS ARM64. See the [Phase 5 protocol](docs/experiments/phase-5-complexity-protocol.md) and [results audit](docs/experiments/phase-5-results-2026-12-03.md).

These finite, implementation-specific observations are descriptive. They are not asymptotic lower bounds and do not resolve P versus NP.

Run the Phase 5 analysis against a raw experiment CSV:

```bash
pnp-lab complexity-analyze --input results/phase-5-random-raw.csv \
  --structure-out results/phase-5-structure.csv \
  --scaling-out results/phase-5-scaling.csv \
  --fits-out results/phase-5-fits.csv
```

## Phase 6 — Mathematical research

Phase 6 focuses on **resolution proof certificates**: specify a certificate format for UNSAT proofs, implement an independent checker, prove checker soundness, and account for verification complexity.

See [Phase 6 scope](PHASE.md), the [Phase 6 protocol](docs/experiments/phase-6-proof-certificates-protocol.md), and the [resolution soundness proof](docs/experiments/phase-6-resolution-soundness.md). The project will distinguish proof verification from proof discovery and will not claim a resolution-size bound or a solution to P versus NP.

## Development and testing

Python requirements and test commands are documented in the project configuration. For a clean checkout:

```bash
python -m pip install -e ".[dev]"
pytest
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
```
