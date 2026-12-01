# Architecture

Python handles orchestration, parsing, verification, and analysis. C++20 provides a native
generation engine and will host optimized solvers in later phases. DIMACS CNF is the interchange
format. Verification is independent of generation.

Phase 1 deliberately excludes solving: first establish trustworthy generation, serialization,
parsing, and witness checking.
