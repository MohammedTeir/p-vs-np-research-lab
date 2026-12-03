# Phase 3 allocation optimization — run 006

## Scope

This report evaluates the scratch-buffer and watch-list reservation changes in commit `8e19f106614f22639bc7e3e74fcf7a4586a3195e`, using GitHub Actions run [#46705819329](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46705819329).

The Linux allocation and timing artifacts contain the same 78 seeded random/planted 3-SAT cases as the preceding run on the previous implementation. Each allocation row reports the median of three solver-call repetitions. Timing rows report the median of five trials.

## Allocation traffic

| Metric | Previous implementation | Scratch-buffer optimization | Change |
|---|---:|---:|---:|
| Baseline median requested bytes | 39,993 B | 39,993 B | unchanged |
| Optimized median requested bytes | 59,748.5 B | 24,131 B | -59.6% |
| Median paired optimized/baseline byte ratio | 1.501x | 0.611x | improved |
| Baseline median allocation calls | 139.5 | 139.5 | unchanged |
| Optimized median allocation calls | 659 | 251 | -61.9% |
| Median paired optimized/baseline call ratio | 4.470x | 1.848x | improved |

Across the 78 paired instances in the new run:
- Optimized requested bytes were lower than baseline in 59 cases and higher in 19.
- Optimized allocation calls were lower than baseline in 24 cases and higher in 54.
- Baseline and optimized solver statuses agreed in all 78 cases.

The optimized solver still has higher median allocation-call traffic than baseline. This change materially reduces the previous allocation overhead; it does not eliminate it.

## Timing

| Metric | Previous run | New run |
|---|---:|---:|
| Overall median speedup | 2.525x | 2.649x |
| Random-family median speedup | 2.844x | 3.223x |
| Planted-family median speedup | 1.766x | 1.724x |
| Status disagreements | 0 | 0 |

The overall median speedup improved modestly. Random instances improved; planted instances were slightly slower by this median measure. No solver status disagreements were observed.

Status distribution remained 58 SAT, 18 UNSAT, and 2 UNKNOWN. UNKNOWN continues to represent decision-budget exhaustion, not UNSAT.

## Process peak RSS

The isolated process-level RSS artifact reports:
- Previous run: baseline median 3,788 KiB; optimized median 3,880 KiB; median paired difference +104 KiB.
- New run: baseline median 3,796 KiB; optimized median 3,816 KiB; median paired difference +88 KiB.
- New run paired comparisons: optimized peak RSS was higher in 54 cases, lower in 21, equal in 3.

The new result is modestly better than the previous run, but optimized process peak RSS remains higher in the median. RSS includes process/runtime overhead and is not solver-only live heap.

## CI validation

For run #46705819329:
- Ubuntu Release configure/build: passed.
- CTest: passed.
- Timing benchmark: passed.
- Allocation benchmark: passed.
- Isolated peak-RSS benchmark: passed.
- ASan/UBSan build and tests: passed.
- Python tests: passed.
- macOS job was still queued at report time; cross-platform validation is pending.

## Interpretation and conclusion

The scratch-buffer and watch-list reservation changes successfully reduced ordinary allocation traffic on the tested Linux corpus: median optimized requested bytes fell by about 59.6%, and median allocation calls fell by about 61.9% compared with the immediately preceding implementation. Overall median speedup increased from 2.525x to 2.649x, while all 78 status comparisons remained consistent.

This is evidence for reduced allocation traffic, not proof of lower peak memory or universal speed improvement. The optimized solver still has a higher median allocation-call count than baseline, and its median process peak RSS remains slightly higher. The planted-family median speedup also dipped slightly.

Do not describe this as a memory-footprint reduction. Keep the macOS matrix job pending until its result is available.

## Artifacts

- [Run #46705819329 — allocation, timing, and RSS artifacts](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46705819329)
- [Previous run #46705054182](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46705054182)
