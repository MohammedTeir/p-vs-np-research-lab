#pragma once

#include "pnp/cnf.hpp"

#include <cstddef>
#include <cstdint>
#include <limits>
#include <string>
#include <vector>

namespace pnp {

enum class SolveStatus { sat, unsat, unknown };

struct SolverOptions {
    std::size_t max_decisions = std::numeric_limits<std::size_t>::max();
    bool pure_literal_elimination = true;
    // Phase 9: record reasons and build a tree-like resolution refutation on UNSAT.
    // Does not change the search or any counter.
    bool produce_certificate = false;
    // Branching polarity: true = majority polarity (default, Phase 3); false = always
    // try the positive literal first (the Phase 9 polarity ablation).
    bool majority_polarity = true;
};

// One line of a Phase 6 resolution certificate (zero-based indices).
struct ProofStep {
    bool is_input = true;
    std::size_t clause = 0;  // input: formula clause index
    std::size_t left = 0;    // resolve: earlier line
    std::size_t right = 0;   // resolve: earlier line
    int pivot = 0;           // resolve: positive variable
};

struct SolveResult {
    SolveStatus status = SolveStatus::unknown;
    // Index zero is unused. Values are 0 (false) or 1 (true) for SAT.
    std::vector<std::int8_t> assignment;
    std::size_t decisions = 0;
    std::size_t propagations = 0;
    std::size_t conflicts = 0;
    std::size_t backtracks = 0;
    // Non-empty only for UNSAT with produce_certificate. Pruned to the lines the
    // final (empty) line depends on.
    std::vector<ProofStep> certificate;
    std::size_t certificate_generated_lines = 0;
};

SolveResult solve_dpll(const Formula& formula, std::size_t n_vars,
                       const SolverOptions& options = {});
// Phase 9b: conflict-driven clause learning (1UIP, VSIDS, phase saving, Luby
// restarts). With produce_certificate, an UNSAT answer carries a DAG-like resolution
// refutation in which every learned clause is one derived line. Ignores the
// DPLL-specific options (pure_literal_elimination, majority_polarity).
SolveResult solve_cdcl(const Formula& formula, std::size_t n_vars,
                       const SolverOptions& options = {});

// Serialise in the Phase 6 JSON grammar, byte-identical to Python's
// json.dumps({"steps": ...}, separators=(",", ":"), sort_keys=True).
std::string certificate_json(const std::vector<ProofStep>& steps);

bool verify_assignment(const Formula& formula, std::size_t n_vars,
                      const std::vector<std::int8_t>& assignment);

} // namespace pnp
