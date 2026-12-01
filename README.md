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


## Phase 2 — DPLL solver

Solve a DIMACS CNF instance with the Python DPLL implementation:

```bash
pnp-lab solve results/sample.cnf
pnp-lab solve results/sample.cnf --max-decisions 10000
```

The solver reports SAT, UNSAT, or UNKNOWN. A decision limit that prevents a conclusive search returns UNKNOWN, never a guessed UNSAT. SAT models are printed as signed DIMACS literals and can be checked with:

```bash
pnp-lab verify results/sample.cnf --assignment "1 -2 3"
```
