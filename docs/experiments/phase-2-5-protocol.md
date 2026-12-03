# Phase 2.5 — Independent SAT Experiment Protocol

## Research question
Measure how formula family, variable count, and clause/variable ratio affect this specific Phase 2 DPLL implementation. This is an empirical implementation study; it cannot resolve P versus NP or establish asymptotic complexity.

## Default design
- Random 3-SAT and planted 3-SAT, analyzed separately.
- Variables: 20, 40, 60, 80, 100.
- Clauses/variable ratios: 3.00, 4.00, 4.26, 5.00.
- 10 independent seeds per family/size/ratio cell (400 instances total).
- One solve per generated instance; decision-node budget 2,000.
- Record the exact seed for reproducibility.

A budget-exhausted result is UNKNOWN, never UNSAT. SAT assignments are independently verified. Planted instances are satisfiable by construction and must not be treated as a random-SAT sample.

## Outputs
Raw CSV: one row per instance, including family, size, clause count, ratio, seed, status, runtime, decisions, propagations, and model verification.
Summary CSV: instance count, SAT/UNSAT/UNKNOWN counts, observed SAT rate, median and P90 runtime, decisions, and propagations. P90 uses linear interpolation.

## Run
```bash
python -m pip install -e ".[dev]"
pnp-lab experiment --vars 20,40,60,80,100 --ratios 3.0,4.0,4.26,5.0 \
  --seeds-per-group 10 --base-seed 20261201 --max-decisions 2000 \
  --out results/phase-2-5-raw.csv --summary-out results/phase-2-5-summary.csv
```
Smoke test: use --vars 20,40 --ratios 3.0,4.26 --seeds-per-group 2.

## Interpretation
1. Compare only within matching family, size, and ratio cells.
2. Report UNKNOWN alongside SAT/UNSAT. SAT rate is the observed fraction returned SAT, not an estimate of satisfiability probability when UNKNOWN exists.
3. Prefer medians/P90 and preserve raw per-instance rows.
4. Runtime is machine/load dependent; counters are solver-specific.
5. 4.26 is a reference ratio for random 3-SAT, not a universal threshold.
6. Do not infer asymptotic runtime from this finite experiment.
