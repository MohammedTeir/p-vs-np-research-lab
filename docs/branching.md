# Git branching strategy

## Branch roles

| Branch | Purpose | Merge target |
|---|---|---|
| `main` | Stable releases only | None |
| `develop` | Integration of completed work | `main` through a release PR |
| `phase-1-sat-foundation` | SAT foundations and data formats | `develop` |
| `phase-2-dpll-solver` | Correct reference DPLL solver | `develop` |
| `phase-3-cpp-optimization` | Native optimized solver implementation | `develop` |
| `phase-4-benchmarking` | Reproducible benchmark infrastructure | `develop` |
| `phase-5-complexity-analysis` | Empirical scaling and statistical analysis | `develop` |
| `phase-6-mathematical-research` | Formal definitions, proof attempts, and literature-backed research | `develop` |

## Required flow

`phase-* -> develop -> main`

- Create work commits only on the matching phase branch.
- Keep each pull request focused on one phase.
- Run unit tests, regression tests, and relevant benchmarks before requesting review.
- A phase PR targets `develop`, never `main`.
- A release PR targets `main` from `develop`.
- Do not force-push shared branches or bypass failing required checks.
- Do not merge a PR solely because it is mergeable; inspect CI and review the diff.

## Branch lifecycle

Phase branches are long-lived workstreams. After a phase is integrated, keep its branch available for follow-up fixes in that scope. Start new work from the latest `develop` when appropriate and avoid merging stale branch history.

## Scientific integrity

Benchmarks are evidence about tested instances and implementations, not mathematical proofs of worst-case complexity. Any claimed theorem must include precise definitions, assumptions, and a complete proof that can be independently checked.
