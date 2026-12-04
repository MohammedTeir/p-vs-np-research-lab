# Phase 3/4 raw data archive

Byte-identical copies of every still-available Actions artifact cited in
`docs/experiments/phase-4-results-2026-12-02.md`, archived 2026-12-04 before
expiry (the pigeonhole smoke artifact would have expired 2027-01-01; the
others expire 2027-03). Audit finding A-13.

| Directory | Workflow run | Contents |
|---|---|---|
| `run-46934273072/` | Phase 4 benchmark (first full run) | random, planted |
| `run-46934273067/` | CI | pigeonhole smoke; Phase 3 benchmark, allocation and memory CSVs |
| `run-46940438857/` | Phase 4 cross-runner (attempt 4) | random/planted x ubuntu/macos |
| `run-47089326644/` | Phase 4 independent repeat | random/planted x ubuntu/macos |

Integrity: `sha256sum -c SHA256SUMS` from this directory.
