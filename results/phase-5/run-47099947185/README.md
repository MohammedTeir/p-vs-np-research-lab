# Phase 5 raw data archive — workflow run 47099947185

These files are byte-for-byte copies of the four GitHub Actions artifacts from
[Phase 5 workflow run #47099947185](https://github.com/MohammedTeir/p-vs-np-research-lab/actions/runs/47099947185)
(source commit `cb9a0ec8eea212ec2e51f2e12ab574e5cbeb697f`). They were committed on
2026-12-04 because Actions artifacts expire (these on 2027-03-03) and the
research standard requires raw experimental data to be preserved.

| Directory | Artifact id |
|---|---|
| `random-ubuntu-latest/` | 15715587526 |
| `random-macos-latest/` | 15714584749 |
| `planted-ubuntu-latest/` | 15714402548 |
| `planted-macos-latest/` | 15716062237 |

Integrity: `sha256sum -c SHA256SUMS` from this directory.

## Independent reproduction (2026-12-04)

The matrix was re-executed in a separate Linux x86_64 container (Python 3.13)
with:

```bash
pnp-lab experiment --vars 20,40,60,80,100 --ratios 3.0,4.0,4.26,5.0 \
  --seeds-per-group 10 --base-seed 20261203 --families random \
  --max-decisions 2000 --out random-raw.csv --summary-out random-summary.csv
# and the same with --families planted
```

All 800 archived raw rows (2 families x 2 runners x 200) matched the
re-execution exactly in every column except `runtime_ms`. This is an
*experimentally observed* reproducibility result for this implementation and
configuration; it is not evidence about asymptotic complexity.

Caveats recorded by the 2026-12-04 audit (see
`docs/audit/2026-12-04-repository-audit.md`): the 68 UNSAT outcomes per
random run are solver claims that were **not** independently certified, and
several scaling fits in `*-fits.csv` rest on medians of one to three
instances (findings A-05, A-06).
