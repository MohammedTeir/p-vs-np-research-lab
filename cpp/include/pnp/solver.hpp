#pragma once

#include "pnp/cnf.hpp"

#include <cstddef>
#include <cstdint>
#include <limits>
#include <vector>

namespace pnp {

enum class SolveStatus { sat, unsat, unknown };

struct SolverOptions {
    std::size_t max_decisions = std::numeric_limits<std::size_t>::max();
    bool pure_literal_elimination = true;
};

struct SolveResult {
    SolveStatus status = SolveStatus::unknown;
    // Index zero is unused. Values are 0 (false) or 1 (true) for SAT.
    std::vector<std::int8_t> assignment;
    std::size_t decisions = 0;
    std::size_t propagations = 0;
    std::size_t conflicts = 0;
    std::size_t backtracks = 0;
};

SolveResult solve_dpll(const Formula& formula, std::size_t n_vars,
                       const SolverOptions& options = {});
bool verify_assignment(const Formula& formula, std::size_t n_vars,
                      const std::vector<std::int8_t>& assignment);

} // namespace pnp
