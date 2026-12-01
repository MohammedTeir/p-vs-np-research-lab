#include "pnp/solver.hpp"

#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <utility>

namespace pnp {
namespace {

using Assignment = std::vector<std::int8_t>;

void validate_formula(const Formula& formula, std::size_t n_vars) {
    if (n_vars > static_cast<std::size_t>(INT32_MAX)) {
        throw std::invalid_argument("variable count exceeds supported literal range");
    }
    for (const auto& clause : formula) {
        for (const int literal : clause) {
            const auto variable = literal < 0
                ? static_cast<std::uint64_t>(-static_cast<std::int64_t>(literal))
                : static_cast<std::uint64_t>(literal);
            if (literal == 0 || variable > n_vars) {
                throw std::invalid_argument("literal outside declared variable range");
            }
        }
    }
}

bool literal_true(int literal, const Assignment& assignment) {
    const auto variable = static_cast<std::size_t>(
        literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
    return literal > 0 ? assignment[variable] == 1
                       : assignment[variable] == 0;
}

bool propagate(const Formula& formula, Assignment& assignment,
               const SolverOptions& options, SolveResult& result) {
    for (;;) {
        bool changed = false;

        // Unit propagation. Restart after each assignment to keep the rule simple
        // and deterministic; watched literals will replace this scan in a later step.
        for (const auto& clause : formula) {
            bool satisfied = false;
            std::size_t unassigned = 0;
            int last_unassigned = 0;
            for (const int literal : clause) {
                const auto variable = static_cast<std::size_t>(
                    literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
                if (assignment[variable] == -1) {
                    ++unassigned;
                    last_unassigned = literal;
                } else if (literal_true(literal, assignment)) {
                    satisfied = true;
                    break;
                }
            }
            if (satisfied) continue;
            if (unassigned == 0) {
                ++result.conflicts;
                return false;
            }
            if (unassigned == 1) {
                const auto variable = static_cast<std::size_t>(
                    last_unassigned < 0 ? -static_cast<std::int64_t>(last_unassigned)
                                        : last_unassigned);
                assignment[variable] = last_unassigned > 0 ? 1 : 0;
                ++result.propagations;
                changed = true;
                break;
            }
        }
        if (changed) continue;

        if (options.pure_literal_elimination) {
            // Bit 0 records negative occurrence; bit 1 records positive occurrence.
            std::vector<unsigned char> polarity(assignment.size(), 0);
            for (const auto& clause : formula) {
                bool satisfied = false;
                for (const int literal : clause) {
                    const auto variable = static_cast<std::size_t>(
                        literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
                    if (assignment[variable] != -1 && literal_true(literal, assignment)) {
                        satisfied = true;
                        break;
                    }
                }
                if (satisfied) continue;
                for (const int literal : clause) {
                    const auto variable = static_cast<std::size_t>(
                        literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
                    if (assignment[variable] == -1) {
                        polarity[variable] |= literal > 0 ? 2U : 1U;
                    }
                }
            }
            for (std::size_t variable = 1; variable < assignment.size(); ++variable) {
                if (assignment[variable] == -1 &&
                    (polarity[variable] == 1U || polarity[variable] == 2U)) {
                    assignment[variable] = polarity[variable] == 2U ? 1 : 0;
                    ++result.propagations;
                    changed = true;
                    break;
                }
            }
            if (changed) continue;
        }

        return true;
    }
}

} // namespace

namespace {
bool formula_satisfied(const Formula& formula, const Assignment& assignment) {
    for (const auto& clause : formula) {
        bool satisfied = false;
        for (const int literal : clause) {
            const auto variable = static_cast<std::size_t>(
                literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
            if (assignment[variable] != -1 && literal_true(literal, assignment)) {
                satisfied = true;
                break;
            }
        }
        if (!satisfied) return false;
    }
    return true;
}

int choose_variable(const Formula& formula, const Assignment& assignment,
                    bool& preferred_value) {
    std::vector<std::size_t> positive(assignment.size(), 0);
    std::vector<std::size_t> negative(assignment.size(), 0);
    for (const auto& clause : formula) {
        bool satisfied = false;
        for (const int literal : clause) {
            const auto variable = static_cast<std::size_t>(
                literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
            if (assignment[variable] != -1 && literal_true(literal, assignment)) {
                satisfied = true;
                break;
            }
        }
        if (satisfied) continue;
        for (const int literal : clause) {
            const auto variable = static_cast<std::size_t>(
                literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
            if (assignment[variable] == -1) {
                if (literal > 0) ++positive[variable];
                else ++negative[variable];
            }
        }
    }

    int best = 0;
    std::size_t best_score = 0;
    for (std::size_t variable = 1; variable < assignment.size(); ++variable) {
        const auto score = positive[variable] + negative[variable];
        if (assignment[variable] == -1 && score > best_score) {
            best = static_cast<int>(variable);
            best_score = score;
            preferred_value = positive[variable] >= negative[variable];
        }
    }
    return best;
}

} // namespace

SolveResult solve_dpll_baseline(const Formula& formula, std::size_t n_vars,
                       const SolverOptions& options) {
    validate_formula(formula, n_vars);
    SolveResult result;
    result.assignment.assign(n_vars + 1, -1);

    std::vector<Assignment> pending;
    pending.push_back(result.assignment);
    bool budget_exhausted = false;

    while (!pending.empty()) {
        Assignment current = std::move(pending.back());
        pending.pop_back();

        if (!propagate(formula, current, options, result)) {
            if (!pending.empty()) ++result.backtracks;
            continue;
        }
        if (formula_satisfied(formula, current)) {
            for (std::size_t variable = 1; variable < current.size(); ++variable) {
                if (current[variable] == -1) current[variable] = 0;
            }
            result.status = SolveStatus::sat;
            result.assignment = std::move(current);
            return result;
        }

        bool preferred_value = true;
        const int variable = choose_variable(formula, current, preferred_value);
        if (variable == 0) {
            ++result.conflicts;
            continue;
        }
        if (result.decisions >= options.max_decisions) {
            budget_exhausted = true;
            continue;
        }

        ++result.decisions;
        Assignment alternative = current;
        alternative[static_cast<std::size_t>(variable)] = preferred_value ? 0 : 1;
        current[static_cast<std::size_t>(variable)] = preferred_value ? 1 : 0;
        pending.push_back(std::move(alternative));
        pending.push_back(std::move(current));
    }

    result.status = budget_exhausted ? SolveStatus::unknown : SolveStatus::unsat;
    result.assignment.clear();
    return result;
}

bool verify_assignment(const Formula& formula, std::size_t n_vars,
                      const std::vector<std::int8_t>& assignment) {
    validate_formula(formula, n_vars);
    if (assignment.size() != n_vars + 1) return false;
    for (std::size_t variable = 1; variable <= n_vars; ++variable) {
        if (assignment[variable] != 0 && assignment[variable] != 1) return false;
    }
    for (const auto& clause : formula) {
        bool satisfied = false;
        for (const int literal : clause) {
            const auto variable = static_cast<std::size_t>(
                literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
            if (literal > 0 ? assignment[variable] == 1 : assignment[variable] == 0) {
                satisfied = true;
                break;
            }
        }
        if (!satisfied) return false;
    }
    return true;
}

} // namespace pnp
