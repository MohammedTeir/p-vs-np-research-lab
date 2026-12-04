#include "pnp/solver.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace pnp {
namespace {

using Assignment = std::vector<std::int8_t>;

void validate_formula(const Formula& formula, std::size_t n_vars) {
    if (n_vars > static_cast<std::size_t>(INT32_MAX))
        throw std::invalid_argument("variable count exceeds supported literal range");
    for (const auto& clause : formula) {
        for (const int literal : clause) {
            const auto variable = literal < 0
                ? static_cast<std::uint64_t>(-static_cast<std::int64_t>(literal))
                : static_cast<std::uint64_t>(literal);
            if (literal == 0 || variable > n_vars)
                throw std::invalid_argument("literal outside declared variable range");
        }
    }
}

std::size_t literal_index(int literal) {
    const auto variable = static_cast<std::size_t>(
        literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
    return 2U * (variable - 1U) + (literal < 0 ? 1U : 0U);
}

bool literal_true(int literal, const Assignment& values) {
    const auto variable = static_cast<std::size_t>(
        literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
    return literal > 0 ? values[variable] == 1 : values[variable] == 0;
}

bool literal_false(int literal, const Assignment& values) {
    const auto variable = static_cast<std::size_t>(
        literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
    return values[variable] != -1 && !literal_true(literal, values);
}

struct DecisionFrame {
    std::size_t trail_limit;
    int variable;
    bool preferred_value;
    bool tried_alternative = false;
    std::size_t first_line = 0;  // certificate line refuting the preferred branch
};

constexpr std::int64_t kNoReason = -3;
constexpr std::int64_t kDecision = -2;
constexpr std::int64_t kPure = -1;

int variable_of(int literal) {
    return literal < 0 ? -literal : literal;
}

// Append-only certificate lines plus the (sorted, duplicate-free) clause of each.
// Mirrors pnp_lab.certified._Proof; see docs/experiments/phase-7-construction-proof.md.
class ProofBuilder {
public:
    explicit ProofBuilder(const Formula& formula)
        : formula_(formula), input_line_(formula.size(), kUnset) {}

    std::size_t input(std::size_t cid) {
        if (input_line_[cid] != kUnset) return input_line_[cid];
        std::vector<int> clause = formula_[cid];
        std::sort(clause.begin(), clause.end());
        clause.erase(std::unique(clause.begin(), clause.end()), clause.end());
        input_line_[cid] = push({true, cid, 0U, 0U, 0}, std::move(clause), kUnset, kUnset);
        return input_line_[cid];
    }

    std::size_t resolve(std::size_t left, std::size_t right, int pivot) {
        const auto& a = clauses_[left];
        const auto& b = clauses_[right];
        int from_a = 0, from_b = 0;
        if (contains(left, pivot) && contains(right, -pivot)) { from_a = pivot; from_b = -pivot; }
        else if (contains(left, -pivot) && contains(right, pivot)) { from_a = -pivot; from_b = pivot; }
        else throw std::logic_error("certificate construction produced an illegal resolution step");
        std::vector<int> merged;
        merged.reserve(a.size() + b.size());
        std::size_t i = 0, j = 0;
        while (i < a.size() || j < b.size()) {
            if (i < a.size() && a[i] == from_a) { ++i; continue; }
            if (j < b.size() && b[j] == from_b) { ++j; continue; }
            if (j >= b.size() || (i < a.size() && a[i] < b[j])) merged.push_back(a[i++]);
            else if (i >= a.size() || b[j] < a[i]) merged.push_back(b[j++]);
            else { merged.push_back(a[i]); ++i; ++j; }
        }
        return push({false, 0U, left, right, pivot}, std::move(merged), left, right);
    }

    bool contains(std::size_t line, int literal) const {
        const auto& c = clauses_[line];
        return std::binary_search(c.begin(), c.end(), literal);
    }

    const std::vector<int>& clause(std::size_t line) const { return clauses_[line]; }
    std::size_t size() const { return steps_.size(); }

    std::vector<ProofStep> extract(std::size_t final_line) const {
        std::vector<char> needed(steps_.size(), 0);
        needed[final_line] = 1;
        for (std::size_t line = final_line + 1; line-- > 0;) {
            if (!needed[line]) continue;
            if (parents_[line][0] != kUnset) needed[parents_[line][0]] = 1;
            if (parents_[line][1] != kUnset) needed[parents_[line][1]] = 1;
        }
        std::vector<std::size_t> renumber(steps_.size(), kUnset);
        std::vector<ProofStep> out;
        for (std::size_t line = 0; line <= final_line; ++line) {
            if (!needed[line]) continue;
            renumber[line] = out.size();
            ProofStep step = steps_[line];
            if (!step.is_input) {
                step.left = renumber[step.left];
                step.right = renumber[step.right];
            }
            out.push_back(step);
        }
        return out;
    }

private:
    static constexpr std::size_t kUnset = std::numeric_limits<std::size_t>::max();

    std::size_t push(ProofStep step, std::vector<int> clause, std::size_t l, std::size_t r) {
        steps_.push_back(step);
        clauses_.push_back(std::move(clause));
        parents_.push_back({l, r});
        return steps_.size() - 1U;
    }

    const Formula& formula_;
    std::vector<std::size_t> input_line_;
    std::vector<ProofStep> steps_;
    std::vector<std::vector<int>> clauses_;
    std::vector<std::array<std::size_t, 2>> parents_;
};

class WatchedDpll {
public:
    WatchedDpll(const Formula& formula, std::size_t n_vars,
                const SolverOptions& options, SolveResult& result)
        : formula_(formula), options_(options), result_(result),
          values_(n_vars + 1U, -1), watches_(2U * n_vars),
          watch_positions_(formula.size(), std::array<std::size_t, 2>{0U, 0U}),
          positive_counts_(n_vars + 1U, 0U), negative_counts_(n_vars + 1U, 0U),
          polarity_(n_vars + 1U, 0U), watch_counts_(2U * n_vars, 0U),
          certify_(options.produce_certificate), reasons_(n_vars + 1U, kNoReason),
          trail_position_(n_vars + 1U, 0U), proof_(formula) {
        trail_.reserve(n_vars);
        decisions_.reserve(n_vars);
    }

    SolveStatus run() {
        // Reserve each watch bucket from its initial population.
        for (const auto& clause : formula_) {
            if (clause.empty()) continue;
            ++watch_counts_[literal_index(clause[0])];
            if (clause.size() > 1U)
                ++watch_counts_[literal_index(clause[1])];
        }
        for (std::size_t i = 0; i < watches_.size(); ++i)
            watches_[i].reserve(watch_counts_[i]);

        for (std::size_t cid = 0; cid < formula_.size(); ++cid) {
            const auto& clause = formula_[cid];
            if (clause.empty()) {
                ++result_.conflicts;
                if (certify_) finish_certificate(proof_.input(cid));
                return SolveStatus::unsat;
            }
            const std::size_t second = clause.size() > 1U ? 1U : 0U;
            watch_positions_[cid] = {0U, second};
            watches_[literal_index(clause[0])].push_back(cid);
            if (second != 0U)
                watches_[literal_index(clause[second])].push_back(cid);
            else if (!enqueue(clause[0], static_cast<std::int64_t>(cid))) {
                ++result_.conflicts;
                if (certify_) finish_certificate(unwind(proof_.input(cid), 0U));
                return SolveStatus::unsat;
            }
        }

        if (!propagate()) {
            ++result_.conflicts;
            if (certify_) finish_certificate(unwind(proof_.input(conflict_cid_), 0U));
            return SolveStatus::unsat;
        }

        for (;;) {
            bool preferred = true;
            const int variable = choose_variable(preferred);
            if (variable == 0) {
                for (std::size_t v = 1; v < values_.size(); ++v)
                    if (values_[v] == -1) values_[v] = 0;
                result_.assignment = values_;
                return SolveStatus::sat;
            }

            if (result_.decisions >= options_.max_decisions)
                return SolveStatus::unknown;

            ++result_.decisions;
            decisions_.push_back({trail_.size(), variable, preferred, false});
            if (!enqueue(preferred ? variable : -variable, kDecision))
                throw std::logic_error("decision enqueue contradicted an unassigned variable");

            for (;;) {
                if (propagate()) break;

                ++result_.conflicts;
                // Certificate line falsified by the current trail (Phase 7 theorem).
                std::size_t line = certify_ ? proof_.input(conflict_cid_) : 0U;
                bool resumed = false;
                while (!decisions_.empty()) {
                    auto& frame = decisions_.back();
                    if (certify_) line = unwind(line, frame.trail_limit + 1U);
                    undo_to(frame.trail_limit);
                    ++result_.backtracks;
                    if (!frame.tried_alternative) {
                        frame.tried_alternative = true;
                        frame.first_line = line;
                        const int alternative = frame.preferred_value
                            ? -frame.variable : frame.variable;
                        if (!enqueue(alternative, kDecision))
                            throw std::logic_error("alternative decision unexpectedly conflicts");
                        resumed = true;
                        break;
                    }
                    if (certify_) line = combine(frame, line);
                    decisions_.pop_back();
                }
                if (!resumed) {
                    if (certify_) finish_certificate(unwind(line, 0U));
                    return SolveStatus::unsat;
                }
            }
        }
    }

private:
    bool enqueue(int literal, std::int64_t reason) {
        const auto variable = static_cast<std::size_t>(
            literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
        const std::int8_t wanted = literal > 0 ? 1 : 0;
        if (values_[variable] != -1) return values_[variable] == wanted;
        values_[variable] = wanted;
        if (certify_) {
            reasons_[variable] = reason;
            trail_position_[variable] = trail_.size();
        }
        trail_.push_back(literal);
        return true;
    }

    // Lemma U / Lemma P: unwind trail positions >= stop, last first. On entry the
    // line is falsified by the whole trail; on exit by trail[0, stop).
    std::size_t unwind(std::size_t line, std::size_t stop) {
        for (std::size_t i = trail_.size(); i-- > stop;) {
            const int literal = trail_[i];
            const auto variable = static_cast<std::size_t>(variable_of(literal));
            const std::int64_t reason = reasons_[variable];
            if (reason == kPure) {
                if (proof_.contains(line, -literal))
                    throw std::logic_error("pure-literal lemma violated");
                continue;
            }
            if (reason < 0) throw std::logic_error("unwinding reached a decision literal");
            if (proof_.contains(line, -literal))
                line = proof_.resolve(line, proof_.input(static_cast<std::size_t>(reason)),
                                      variable_of(literal));
        }
        require_falsified(line, stop);
        return line;
    }

    // Decision node on x: D1 refutes the preferred branch, D0 the alternative.
    std::size_t combine(const DecisionFrame& frame, std::size_t d0) {
        const int p = frame.preferred_value ? frame.variable : -frame.variable;
        const std::size_t d1 = frame.first_line;
        std::size_t line;
        if (proof_.contains(d1, -p) && proof_.contains(d0, p))
            line = proof_.resolve(d1, d0, frame.variable);
        else if (!proof_.contains(d1, -p)) line = d1;
        else line = d0;
        require_falsified(line, frame.trail_limit);
        return line;
    }

    // Defensive check of the construction invariant: every literal of the line is
    // false under trail[0, stop).
    void require_falsified(std::size_t line, std::size_t stop) const {
        for (const int literal : proof_.clause(line)) {
            const auto variable = static_cast<std::size_t>(variable_of(literal));
            if (values_[variable] == -1 || trail_position_[variable] >= stop ||
                !literal_false(literal, values_))
                throw std::logic_error("certificate invariant violated");
        }
    }

    void finish_certificate(std::size_t line) {
        if (!proof_.clause(line).empty())
            throw std::logic_error("certificate does not end with the empty clause");
        result_.certificate_generated_lines = proof_.size();
        result_.certificate = proof_.extract(line);
    }

    void undo_to(std::size_t limit) {
        while (trail_.size() > limit) {
            const int literal = trail_.back();
            trail_.pop_back();
            const auto variable = static_cast<std::size_t>(
                literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
            values_[variable] = -1;
        }
        queue_head_ = trail_.size();
    }

    bool propagate_watched_literals() {
        while (queue_head_ < trail_.size()) {
            const int assigned = trail_[queue_head_++];
            const int falsified = -assigned;
            auto& list = watches_[literal_index(falsified)];
            std::size_t position = 0;

            while (position < list.size()) {
                const std::size_t cid = list[position];
                const auto& clause = formula_[cid];
                auto& watched = watch_positions_[cid];
                std::size_t slot = clause[watched[0]] == falsified ? 0U : 1U;
                const std::size_t other_slot = 1U - slot;
                const std::size_t other_position = watched[other_slot];
                const int other_literal = clause[other_position];

                if (literal_true(other_literal, values_)) {
                    ++position;
                    continue;
                }

                bool moved = false;
                for (std::size_t candidate = 0; candidate < clause.size(); ++candidate) {
                    if (candidate == watched[0] || candidate == watched[1]) continue;
                    if (!literal_false(clause[candidate], values_)) {
                        watched[slot] = candidate;
                        watches_[literal_index(clause[candidate])].push_back(cid);
                        list[position] = list.back();
                        list.pop_back();
                        moved = true;
                        break;
                    }
                }
                if (moved) continue;

                if (literal_false(other_literal, values_)) {
                    conflict_cid_ = cid;
                    return false;
                }
                if (!enqueue(other_literal, static_cast<std::int64_t>(cid))) {
                    conflict_cid_ = cid;
                    return false;
                }
                ++result_.propagations;
                ++position;
            }
        }
        return true;
    }

    bool eliminate_pure_literals() {
        if (!options_.pure_literal_elimination) return false;
        std::fill(polarity_.begin(), polarity_.end(), 0U);
        for (const auto& clause : formula_) {
            bool satisfied = false;
            for (const int literal : clause) {
                const auto variable = static_cast<std::size_t>(
                    literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
                if (values_[variable] != -1 && literal_true(literal, values_)) {
                    satisfied = true;
                    break;
                }
            }
            if (satisfied) continue;
            for (const int literal : clause) {
                const auto variable = static_cast<std::size_t>(
                    literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
                if (values_[variable] == -1)
                    polarity_[variable] |= literal > 0 ? 2U : 1U;
            }
        }

        bool changed = false;
        for (std::size_t variable = 1; variable < values_.size(); ++variable) {
            if (values_[variable] == -1 &&
                (polarity_[variable] == 1U || polarity_[variable] == 2U)) {
                const int literal = polarity_[variable] == 2U
                    ? static_cast<int>(variable) : -static_cast<int>(variable);
                if (enqueue(literal, kPure)) {
                    ++result_.propagations;
                    changed = true;
                }
            }
        }
        return changed;
    }

    bool propagate() {
        for (;;) {
            if (!propagate_watched_literals()) return false;
            if (!eliminate_pure_literals()) return true;
        }
    }

    int choose_variable(bool& preferred_value) {
        std::fill(positive_counts_.begin(), positive_counts_.end(), 0U);
        std::fill(negative_counts_.begin(), negative_counts_.end(), 0U);
        for (const auto& clause : formula_) {
            bool satisfied = false;
            for (const int literal : clause) {
                const auto variable = static_cast<std::size_t>(
                    literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
                if (values_[variable] != -1 && literal_true(literal, values_)) {
                    satisfied = true;
                    break;
                }
            }
            if (satisfied) continue;
            for (const int literal : clause) {
                const auto variable = static_cast<std::size_t>(
                    literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
                if (values_[variable] == -1) {
                    if (literal > 0) ++positive_counts_[variable];
                    else ++negative_counts_[variable];
                }
            }
        }

        int best = 0;
        std::size_t best_score = 0;
        for (std::size_t variable = 1; variable < values_.size(); ++variable) {
            const auto score = positive_counts_[variable] + negative_counts_[variable];
            if (values_[variable] == -1 && score > best_score) {
                best = static_cast<int>(variable);
                best_score = score;
                preferred_value = !options_.majority_polarity ||
                    positive_counts_[variable] >= negative_counts_[variable];
            }
        }
        return best;
    }

    const Formula& formula_;
    const SolverOptions& options_;
    SolveResult& result_;
    Assignment values_;
    std::vector<std::vector<std::size_t>> watches_;
    std::vector<std::array<std::size_t, 2>> watch_positions_;
    std::vector<std::size_t> positive_counts_;
    std::vector<std::size_t> negative_counts_;
    std::vector<unsigned char> polarity_;
    std::vector<std::size_t> watch_counts_;
    std::vector<int> trail_;
    std::size_t queue_head_ = 0;
    std::vector<DecisionFrame> decisions_;
    bool certify_;
    std::vector<std::int64_t> reasons_;
    std::vector<std::size_t> trail_position_;
    std::size_t conflict_cid_ = 0;
    ProofBuilder proof_;
};

} // namespace

SolveResult solve_dpll(const Formula& formula, std::size_t n_vars,
                       const SolverOptions& options) {
    validate_formula(formula, n_vars);
    SolveResult result;
    WatchedDpll solver(formula, n_vars, options, result);
    result.status = solver.run();
    if (result.status != SolveStatus::sat) result.assignment.clear();
    return result;
}

std::string certificate_json(const std::vector<ProofStep>& steps) {
    std::string out = "{\"steps\":[";
    for (std::size_t i = 0; i < steps.size(); ++i) {
        if (i) out += ',';
        const auto& s = steps[i];
        if (s.is_input)
            out += "{\"clause\":" + std::to_string(s.clause) + ",\"kind\":\"input\"}";
        else
            out += "{\"kind\":\"resolve\",\"left\":" + std::to_string(s.left) +
                   ",\"pivot\":" + std::to_string(s.pivot) +
                   ",\"right\":" + std::to_string(s.right) + "}";
    }
    out += "]}";
    return out;
}

bool verify_assignment(const Formula& formula, std::size_t n_vars,
                      const std::vector<std::int8_t>& assignment) {
    validate_formula(formula, n_vars);
    if (assignment.size() != n_vars + 1U) return false;
    for (std::size_t variable = 1; variable <= n_vars; ++variable)
        if (assignment[variable] != 0 && assignment[variable] != 1) return false;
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
