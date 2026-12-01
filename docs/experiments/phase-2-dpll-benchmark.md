# Phase 2 DPLL Benchmark Protocol

## Purpose

Measure the behavior of the Phase 2 Python DPLL implementation on reproducible
random k-SAT and planted k-SAT instances. These experiments characterize this
implementation; they do not establish a complexity-theoretic result about P
versus NP.

## Run

Install the project in editable mode, then run a small planted-instance sweep:

```bash
python -m pip install -e ".[dev]"
pnp-lab benchmark --vars 20,40,60 --ratio 4.0 --k 3 --seed 42 \
  --family planted --repeats 3 --max-decisions 100000 \
  --out results/phase-2-planted.csv
```

For unconstrained random instances, use `--family random`. The default family
is planted. The variable counts are comma-separated positive integers, and
`k` cannot exceed any selected variable count. Clause count is
`round(variables * ratio)`.

## Recorded fields

- Instance family, variable/clause counts, clause width, and deterministic seed.
- Repeat index, solver status, elapsed solver time in milliseconds.
- Decision-node and propagation counts.
- Whether a returned SAT assignment passed the independent verifier.

Instance generation is excluded from the timed interval. Repeats solve the
same generated instance; they are repeated measurements, not independent
instances. A distinct seed is derived deterministically for each requested
size. Runtime varies by machine, Python version, and system load, so compare
structural counters and report hardware/software context alongside timing.

The decision budget is per solver invocation. A budget-exhausted run is
reported as UNKNOWN, not UNSAT. No timing threshold is enforced in CI.

## Suggested first sweep

Start with modest sizes (20, 40, 60 variables) and inspect CSV output before
increasing the range. Random 3-SAT can be difficult near its phase-transition
region; use a decision budget and increase sizes gradually. Planted instances
are guaranteed satisfiable and are useful for checking model validation.

## Interpretation

This is an initial experimental harness, not a comprehensive benchmark suite.
Do not infer asymptotic complexity from a few finite measurements. Record the
commit SHA, OS, CPU, Python version, command line, family, ratio, and seed when
publishing results.
