# Phase 3 allocation traffic — run 005

## Scope

This report analyzes the Linux allocation-traffic artifact from GitHub Actions run [#46705054182](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46705054182), on commit `8d83f0c23a56a8d740d9316f63e54655ce7fd244`.

The benchmark compares the preserved baseline DPLL solver with the optimized two-watched-literal implementation on 78 seeded 3-SAT instances. Each solver/instance pair was measured over three repetitions; the CSV reports the median allocated bytes and allocation calls.

The counter instruments ordinary global C++ `operator new` and `operator new[]` calls. It does not measure peak live memory and does not necessarily observe aligned allocation APIs or allocations that bypass these operators.

## Results

- 78 paired instances; baseline and optimized statuses agreed on all 78.
- Status distribution: 58 SAT, 18 UNSAT, 2 UNKNOWN.
- The timing artifact for the same run reports median speedup of 2.52x overall (2.84x random; 1.77x planted).

### Allocation traffic

| Metric | Baseline median | Optimized median | Median paired ratio (optimized / baseline) |
|---|---:|---:|---:|
| Requested allocation bytes | 39,993 B | 59,748.5 B | 1.50x |
| Allocation calls | 139.5 | 659 | 4.47x |

- Requested allocation bytes were higher for optimized in 75 cases, lower in 3, equal in 0.
- Allocation calls were higher for optimized in 76 cases, lower in 2, equal in 0.
- By family, median allocated-byte ratios were 1.52x for planted and 1.46x for random instances.
- By family, median allocation-call ratios were 4.63x for planted and 4.02x for random instances.

## Interpretation

The optimized solver demonstrates a repeatable timing advantage in this workload, but it also generates substantially more ordinary allocation traffic. The allocation data therefore identifies a concrete optimization opportunity and a speed/memory-management trade-off; it does not demonstrate lower memory consumption.

These figures must not be interpreted as peak RSS, peak live heap, or total process memory. The separate process-level RSS experiment remains the appropriate evidence for process peak memory, with its previously documented limitations.

## Validation notes

- All 78 solver status pairs agreed.
- The benchmark executable independently verifies SAT assignments.
- Two UNKNOWN outcomes reflect the configured decision budget and are not reclassified as UNSAT.
- Linux build, CTest, timing benchmark, allocation benchmark, isolated RSS benchmark, and ASan/UBSan tests passed in this run.
- The macOS CI job was still queued when this report was prepared; cross-platform validation is therefore pending.

Raw data: [GitHub Actions artifact — phase-3-allocation-Linux](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/46705054182).

## Conclusion

Run 005 supports the performance result but shows that the optimized implementation performs more allocation operations and requests more allocation bytes on this benchmark corpus. Phase 3 should not be described as a memory-allocation optimization. Further profiling should target allocation hot paths before making any claim of allocation efficiency.
