# Experiments

Store experiment definitions, scripts, and reproducibility metadata here.

Each experiment should document:
- Research question and hypothesis.
- Instance family and generator parameters.
- Solver name, version, and configuration.
- Random seeds and repetition count.
- Hardware, operating system, compiler, and Python versions.
- Metrics, timeouts, and memory limits.
- Exact command used to reproduce the run.

Keep generated raw outputs in `results/`. Do not commit large generated instance corpora unless explicitly justified; use a documented external artifact location when needed.
