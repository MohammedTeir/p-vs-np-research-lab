# Phase 2.5 — Experiment Run 001

## Execution metadata

- Workflow: [Phase 2.5 SAT Experiments run](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46661095949)
- Source commit: `46de284f835b2b10d44d6f27a2772dfabb5f4ae4`
- Environment: GitHub-hosted `ubuntu-latest`, CPython 3.12
- Families: random 3-SAT and planted 3-SAT
- Variable counts: 20, 40, 60, 80, 100
- Clause/variable ratios: 3.00, 4.00, 4.26, 5.00
- Independent instances: 10 per family/size/ratio cell
- Decision budget: 2,000 per solve
- Total: 400 generated instances (200 per family)
- Each row is one solve of one generated formula; no repeated timing samples are treated as independent instances.

## Validation

- Python tests and C++20/CMake build passed: [CI push run](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46661107954) and [CI pull-request run](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46661095511).
- Both experiment jobs completed successfully and uploaded raw and summary CSV files.
- Every SAT result passed the independent assignment verifier.
- UNKNOWN was retained for runs that exhausted the decision budget; it was not converted to UNSAT.

## Aggregate results by clause/variable ratio

Each row below aggregates 50 independent instances across the five variable counts.

### Random 3-SAT

| Ratio | SAT | UNSAT | UNKNOWN | Median runtime (ms) | Median decisions |
|---:|---:|---:|---:|---:|---:|
| 3.00 | 50 | 0 | 0 | 2.86 | 10.0 |
| 4.00 | 45 | 4 | 1 | 13.08 | 26.0 |
| 4.26 | 32 | 17 | 1 | 50.04 | 62.0 |
| 5.00 | 3 | 47 | 0 | 41.81 | 53.0 |

### Planted 3-SAT

| Ratio | SAT | UNSAT | UNKNOWN | Median runtime (ms) | Median decisions |
|---:|---:|---:|---:|---:|---:|
| 3.00 | 50 | 0 | 0 | 3.75 | 9.0 |
| 4.00 | 50 | 0 | 0 | 12.90 | 19.0 |
| 4.26 | 50 | 0 | 0 | 20.71 | 23.0 |
| 5.00 | 50 | 0 | 0 | 30.62 | 33.5 |

## Overall outcome counts

| Family | Instances | SAT | UNSAT | UNKNOWN |
|---|---:|---:|---:|---:|
| Random | 200 | 130 | 68 | 2 |
| Planted | 200 | 200 | 0 | 0 |
| Total | 400 | 330 | 68 | 2 |

Both UNKNOWN outcomes occurred in random 3-SAT at 100 variables: one at ratio 4.00 and one at ratio 4.26. Both reached the 2,000-decision budget. The other 398 instances were solved conclusively.

## Artifacts

- [Random raw and summary CSV](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46661095949/artifacts/15493959282)
- [Planted raw and summary CSV](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46661095949/artifacts/15492824872)

GitHub Actions retains these artifacts for 90 days from the run.

## Interpretation

1. For this generator and this DPLL implementation, the random 3-SAT sample shifted from all SAT at ratio 3.00 toward mostly UNSAT at ratio 5.00. The ratio-4.26 group had a mixed outcome and the largest median runtime among the four random groups in this finite sample.
2. Planted instances were SAT in all 200 cases, as expected from their construction. Their search cost still increased with formula size and density; satisfiability by construction does not imply trivial solving.
3. The two UNKNOWN results demonstrate why the decision budget and three-valued outcome are necessary. They are censored observations, not evidence of UNSAT.
4. The random and planted populations are different distributions. Their observed SAT rates must not be pooled as if they were samples from one population.
5. These are finite-sample observations for one solver, generator, seed schedule, and GitHub-hosted environment. They do not establish an asymptotic growth rate, a universal SAT phase boundary, or any result about P versus NP.

## Next research step

Before treating Phase 2.5 as accepted, review the per-instance CSVs, verify seed/formula reproducibility, and decide whether the next study should improve the solver (for example watched literals/CDCL) or broaden the instance distributions. Do not interpret this run as a proof or disproof of P = NP.
