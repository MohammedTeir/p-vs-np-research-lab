# Phase 8 — Censoring-aware, outcome-unconditional scaling methodology

Earlier phase scopes: [Phase 6](docs/phases/phase-6-mathematical-research.md), [Phase 7](docs/phases/phase-7-certified-unsat.md).

## Research questions

1. How does the population median of DPLL decisions grow with n for random 3-SAT at densities 3.0, 4.26 and 5.0, estimated over *all* instances with censored runs handled correctly?
2. Does the naive planted generator's proven literal bias (13/24) make instances easier for the reference solver than a literal-unbiased planted generator?
3. How do the Phase 5 conclusions change under the corrected estimators?

## Motivation

Audit findings A-06 (outcome conditioning, dropped censored runs, cells of 1–3 instances), A-07 (planted literal bias) and A-08 (bootstrap CIs for medians with n = 10). See `docs/audit/2026-12-04-repository-audit.md`.

## Deliverables and acceptance criteria

- [x] Preregistered protocol, committed before any data: [phase-8-scaling-protocol.md](docs/experiments/phase-8-scaling-protocol.md).
- [x] `pnp_lab.censored`: censored medians with an explicit identification rule; distribution-free order-statistic CIs; within-size bootstrap of power and exponential fits; leave-largest-out check; balanced-vs-naive log-ratio bootstrap; `pnp-lab scaling-analyze`.
- [x] `balanced_planted_3_sat` (Proposition B: agreement exactly 1/2, proved), registered as family `planted-balanced`; a single `generate_family` dispatch with all existing hashes unchanged.
- [x] Tests (`tests/test_censored.py`): identification rule; exact CI coverage by enumeration; exact 13/24 and 3/2 identities with rational arithmetic; empirical generator checks; CLI.
- [x] Full matrix executed (2 250 instances). Every outcome independently verified: 1 640 models and 610 resolution certificates.
- [x] Results report with hypothesis decisions and Phase 5 re-analysis: [phase-8-results-2026-12-04.md](docs/experiments/phase-8-results-2026-12-04.md).
- [x] Phase 3/4 raw artifacts archived (`results/phase-4/`, audit A-13).
- [ ] Green CI on the PR.

## Results (labelled)

- **Proven project-specific:** Proposition B; order-statistic CI coverage formula (exactly verified for n = 10).
- **Experimentally observed:** H8.1 supported descriptively (exponential summarises random 3-SAT at densities 4.26 and 5.0 better than a power law for n ≤ 100; the reverse holds at density 3.0). H8.2 not supported (CI at n = 100 contains 0). Phase 5's outcome-conditioned slopes bracket the unconditional estimate.
- **Not established:** any asymptotic rate, lower bound, or statement about P vs NP.

## Limitations

- n ≤ 100 (Python solver cost); nine sizes; one solver implementation.
- No censoring occurred in the new matrix (budget at least 10 times the largest observed count), so the censored estimator was exercised only on the Phase 5 data and in tests.
- Percentile-bootstrap CIs of fitted parameters built from discrete medians are approximate.

## Reproduction

See section 4 of the protocol. Each command is deterministic; `scaling-analyze` reproduces `results/phase-8/analysis.json` byte for byte.
