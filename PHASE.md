# Phase 5 — Complexity analysis

## Objective
Characterize empirical scaling of the existing SAT solvers on controlled instance families while keeping empirical observations separate from asymptotic complexity claims.

## Research questions
1. How do DPLL decision and propagation counts change with variable count within a fixed generator family, clause ratio, solver version, and outcome class?
2. How do structural features (literal occurrences, clause widths, variable degrees, and primal-graph density) relate to observed solver work?
3. How do random 3-SAT, planted 3-SAT, and structured pigeonhole instances differ when analyzed separately?
4. How sensitive are empirical trends to seeds, decision budgets, solver implementation, and runner environment?
5. Which conclusions are descriptive, which are supported by statistical models, and which require mathematical proof beyond experiments?

## Planned deliverables
- A reproducible Phase 5 scaling protocol with predeclared families, sizes, ratios, seeds, budgets, and exclusion rules.
- Formula-structure metrics independent of solver timing.
- Scaling summaries for decisions and propagations, stratified by family, ratio, and conclusive outcome.
- Power-law (log-log) and exponential (log-linear) regression utilities with sample-size checks and residual diagnostics; fitted parameters are descriptive estimates, not proofs of polynomial or exponential complexity.
- Runtime distributions reported separately by runner and execution; no cross-runner pooling without a justified model.
- Structured-family analysis kept separate from random/planted 3-SAT.
- A report containing raw-data provenance, uncertainty, censored UNKNOWN observations, limitations, and reproducible commands.
- A mathematical note distinguishing P, NP, NP-completeness, verification complexity, and the exponential worst-case search-tree bound of basic DPLL.

## Analysis contract
- The formula is the sampling unit; repeated timings of one formula are not independent instances.
- Compare only matched generator family, clause ratio, solver version/configuration, decision budget, and runner stratum.
- Analyze SAT and UNSAT work separately where sample sizes permit. UNKNOWN is censored by the decision budget and is never recoded as UNSAT or silently included in completed-solve scaling fits.
- Report the number of formulas contributing to every statistic and regression.
- Include only positive x/y values in log-log fits; disclose excluded points and require at least three distinct sizes.
- Report fit residuals and R-squared. Do not select a scaling model solely because it has the largest R-squared.
- Runtime is noisy and environment-dependent. Decisions and propagations are implementation-specific work counters, not machine-independent complexity measures.
- Do not infer a universal SAT threshold, a worst-case lower bound, P = NP, or P != NP from finite experiments.

## Acceptance criteria
- [x] Phase 5 protocol reviewed and fixed before the main scaling run.
- [x] Formula-structure metrics have deterministic unit tests and documented definitions.
- [x] Scaling analysis is tested on synthetic power-law and exponential sequences with known fitted parameters.
- [x] UNKNOWN remains distinct from UNSAT and is reported; no timeout or infrastructure-failure rows occurred in the successful full matrix.
- [x] Results are stratified by family, ratio, outcome, and runner; raw metadata records solver revision/configuration and environment.
- [x] At least three distinct variable sizes are required for every reported power-law or exponential fit.
- [x] Reports include fit residual diagnostics, sample sizes, per-cell median confidence intervals, and limitations; fit-parameter confidence intervals remain a documented future improvement.
- [x] Clean-checkout CI (run #47099947126) and full Phase 5 workflow (run #47099947185) pass on all jobs.
- [x] Results are explicitly descriptive and do not claim to resolve P versus NP.

## Implementation sequence
1. Establish the protocol, analysis contract, and mathematical scope.
2. Implement deterministic formula-structure metrics and log-log scaling primitives with tests.
3. Add a reproducible analysis command and a manually dispatched Phase 5 workflow.
4. Run a bounded smoke matrix; audit raw rows and UNKNOWN handling.
5. Run the predeclared scaling matrix and generate the report.
6. Review the report and acceptance checklist before proposing the phase PR for merge.

## Current status
The full predeclared matrix completed successfully on Ubuntu x86_64 and macOS ARM64 (Phase 5 run #47099947185); all CI jobs also passed (run #47099947126). Each runner processed 200 random and 200 planted formulas. For each family, all 200 formula hashes and deterministic solver-work fields matched across runners; all SAT models verified. Random outcomes per runner: 131 SAT, 68 UNSAT, 1 UNKNOWN. Planted outcomes per runner: 200 SAT. Full audit: [docs/experiments/phase-5-results-2026-12-03.md](docs/experiments/phase-5-results-2026-12-03.md). Regression coefficient confidence intervals are not bootstrapped and remain a limitation. Phase 5 is ready for PR review, not yet merged.
