// Phase 9b: a small CDCL solver whose UNSAT answers carry a DAG-like resolution
// refutation. Each learned clause is derived by the resolution chain of 1UIP conflict
// analysis; every later use of the clause reuses its certificate line, so the
// certificate is a DAG rather than a tree. See docs/experiments/phase-9b-cdcl-proof.md.
#include "pnp/solver.hpp"
#include "proof_builder.hpp"

#include <algorithm>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

namespace pnp {
namespace {

using detail::ProofBuilder;

constexpr std::size_t kNone = std::numeric_limits<std::size_t>::max();

std::size_t var_of(int literal) {
    return static_cast<std::size_t>(literal < 0 ? -static_cast<std::int64_t>(literal) : literal);
}

std::size_t lit_index(int literal) {
    return 2U * (var_of(literal) - 1U) + (literal < 0 ? 1U : 0U);
}

// Luby sequence 1,1,2,1,1,2,4,... (index from 0).
std::size_t luby(std::size_t i) {
    std::size_t size = 1, seq = 0;
    while (size < i + 1) { ++seq; size = 2 * size + 1; }
    while (size - 1 != i) { size = (size - 1) / 2; --seq; i %= size; }
    return std::size_t{1} << seq;
}

class Cdcl {
public:
    Cdcl(const Formula& formula, std::size_t n_vars, const SolverOptions& options,
         SolveResult& result)
        : formula_(formula), n_(n_vars), options_(options), result_(result),
          certify_(options.produce_certificate), value_(n_vars + 1U, -1),
          level_(n_vars + 1U, 0), reason_(n_vars + 1U, kNone), seen_(n_vars + 1U, 0),
          phase_(n_vars + 1U, 0), activity_(n_vars + 1U, 0.0), watches_(2U * n_vars),
          proof_(formula) {}

    SolveStatus run() {
        // Install the input clauses (duplicates removed, tautologies skipped).
        for (std::size_t cid = 0; cid < formula_.size(); ++cid) {
            std::vector<int> c = formula_[cid];
            std::sort(c.begin(), c.end());
            c.erase(std::unique(c.begin(), c.end()), c.end());
            bool tautology = false;
            for (std::size_t i = 0; i + 1 < c.size(); ++i)
                for (std::size_t j = i + 1; j < c.size(); ++j)
                    if (c[i] == -c[j]) tautology = true;
            if (c.empty()) {
                ++result_.conflicts;
                if (certify_) finish(proof_.input(cid));
                return SolveStatus::unsat;
            }
            const std::size_t id = add_clause(std::move(c), cid);
            if (tautology) continue;
            if (clauses_[id].size() == 1U) {
                const int unit = clauses_[id][0];
                if (value(unit) == 0) {
                    ++result_.conflicts;
                    if (certify_) finish(unwind_level0(line_of(id)));
                    return SolveStatus::unsat;
                }
                if (value(unit) == -1) enqueue(unit, id);
            } else {
                watch(id);
            }
        }

        std::size_t restart_index = 0;
        std::size_t conflicts_until_restart = 100U * luby(restart_index);
        for (;;) {
            const std::size_t conflict = propagate();
            if (conflict != kNone) {
                ++result_.conflicts;
                if (decision_level() == 0) {
                    if (certify_) finish(unwind_level0(line_of(conflict)));
                    return SolveStatus::unsat;
                }
                learn(conflict);
                if (--conflicts_until_restart == 0) {
                    backtrack(0);
                    ++result_.backtracks;
                    conflicts_until_restart = 100U * luby(++restart_index);
                }
                continue;
            }
            const int decision = choose();
            if (decision == 0) {
                result_.assignment.assign(n_ + 1U, 0);
                for (std::size_t v = 1; v <= n_; ++v)
                    result_.assignment[v] = static_cast<std::int8_t>(value_[v] == 1);
                return SolveStatus::sat;
            }
            if (result_.decisions >= options_.max_decisions) return SolveStatus::unknown;
            ++result_.decisions;
            trail_lim_.push_back(trail_.size());
            enqueue(decision, kNone);
        }
    }

private:
    // Value of a literal: 1 true, 0 false, -1 unassigned.
    int value(int literal) const {
        const int v = value_[var_of(literal)];
        if (v == -1) return -1;
        return literal > 0 ? v : 1 - v;
    }

    std::size_t decision_level() const { return trail_lim_.size(); }

    std::size_t add_clause(std::vector<int> literals, std::size_t input_index) {
        clauses_.push_back(std::move(literals));
        input_index_.push_back(input_index);
        learned_line_.push_back(kNone);
        return clauses_.size() - 1U;
    }

    std::size_t line_of(std::size_t id) {
        if (input_index_[id] != kNone) return proof_.input(input_index_[id]);
        return learned_line_[id];
    }

    void watch(std::size_t id) {
        watches_[lit_index(clauses_[id][0])].push_back(id);
        watches_[lit_index(clauses_[id][1])].push_back(id);
    }

    void enqueue(int literal, std::size_t reason) {
        const std::size_t v = var_of(literal);
        value_[v] = literal > 0 ? 1 : 0;
        level_[v] = decision_level();
        reason_[v] = reason;
        trail_.push_back(literal);
        if (reason != kNone) ++result_.propagations;
    }

    std::size_t propagate() {
        while (qhead_ < trail_.size()) {
            const int falsified = -trail_[qhead_++];
            auto& ws = watches_[lit_index(falsified)];
            std::size_t i = 0, j = 0;
            while (i < ws.size()) {
                const std::size_t id = ws[i++];
                auto& c = clauses_[id];
                if (c[0] == falsified) std::swap(c[0], c[1]);
                if (value(c[0]) == 1) { ws[j++] = id; continue; }
                bool moved = false;
                for (std::size_t k = 2; k < c.size(); ++k) {
                    if (value(c[k]) != 0) {
                        std::swap(c[1], c[k]);
                        watches_[lit_index(c[1])].push_back(id);
                        moved = true;
                        break;
                    }
                }
                if (moved) continue;
                ws[j++] = id;
                if (value(c[0]) == 0) {
                    while (i < ws.size()) ws[j++] = ws[i++];
                    ws.resize(j);
                    qhead_ = trail_.size();
                    return id;
                }
                enqueue(c[0], id);
            }
            ws.resize(j);
        }
        return kNone;
    }

    void bump(std::size_t v) {
        activity_[v] += activity_increment_;
        if (activity_[v] > 1e100) {
            for (auto& a : activity_) a *= 1e-100;
            activity_increment_ *= 1e-100;
        }
    }

    // 1UIP analysis. The certificate line is resolved with the reason of every
    // current-level literal that is removed, in reverse trail order; level-0 literals
    // are resolved away afterwards. The final line's clause must equal the learned clause.
    void learn(std::size_t conflict) {
        std::vector<int> learned{0};
        std::size_t line = certify_ ? line_of(conflict) : 0U;
        std::size_t counter = 0;
        bool has_level0 = false;
        auto absorb = [&](std::size_t id, int skip) {
            for (const int q : clauses_[id]) {
                if (q == skip) continue;
                const std::size_t v = var_of(q);
                if (seen_[v]) continue;
                if (level_[v] == 0) { has_level0 = true; continue; }
                seen_[v] = 1;
                bump(v);
                if (level_[v] == decision_level()) ++counter;
                else learned.push_back(q);
            }
        };
        absorb(conflict, 0);
        std::size_t index = trail_.size();
        int uip = 0;
        for (;;) {
            while (!seen_[var_of(trail_[--index])]) {}
            uip = trail_[index];
            const std::size_t v = var_of(uip);
            seen_[v] = 0;
            if (--counter == 0) break;
            if (certify_) line = proof_.resolve(line, line_of(reason_[v]), static_cast<int>(v));
            absorb(reason_[v], uip);
        }
        learned[0] = -uip;
        for (std::size_t k = 1; k < learned.size(); ++k) seen_[var_of(learned[k])] = 0;
        if (certify_) {
            if (has_level0) line = unwind_level0(line);
            std::vector<int> expected = learned;
            std::sort(expected.begin(), expected.end());
            if (proof_.clause(line) != expected)
                throw std::logic_error("learned clause differs from its derivation");
        }
        activity_increment_ /= 0.95;

        // Backjump to the second-highest level in the learned clause.
        std::size_t back = 0, second = 1;
        for (std::size_t k = 1; k < learned.size(); ++k)
            if (level_[var_of(learned[k])] > back) { back = level_[var_of(learned[k])]; second = k; }
        if (learned.size() > 1U) std::swap(learned[1], learned[second]);
        backtrack(back);
        ++result_.backtracks;
        const std::size_t id = add_clause(learned, kNone);
        learned_line_[id] = line;
        if (learned.size() > 1U) watch(id);
        enqueue(learned[0], id);
    }

    // Resolve away every level-0 literal of the line, newest first. All level-0
    // literals are implied (reason != kNone), and their reasons contain only older
    // level-0 literals besides the implied one.
    std::size_t unwind_level0(std::size_t line) {
        const std::size_t end = trail_lim_.empty() ? trail_.size() : trail_lim_[0];
        for (std::size_t i = end; i-- > 0;) {
            const int literal = trail_[i];
            if (proof_.contains(line, -literal))
                line = proof_.resolve(line, line_of(reason_[var_of(literal)]),
                                      static_cast<int>(var_of(literal)));
        }
        for (const int literal : proof_.clause(line))
            if (level_[var_of(literal)] == 0 && value_[var_of(literal)] != -1)
                throw std::logic_error("level-0 literal left in a derived clause");
        return line;
    }

    void backtrack(std::size_t level) {
        if (decision_level() <= level) return;
        for (std::size_t i = trail_.size(); i-- > trail_lim_[level];) {
            const std::size_t v = var_of(trail_[i]);
            phase_[v] = static_cast<unsigned char>(value_[v] == 1);
            value_[v] = -1;
            reason_[v] = kNone;
        }
        trail_.resize(trail_lim_[level]);
        trail_lim_.resize(level);
        qhead_ = trail_.size();
    }

    int choose() const {
        std::size_t best = 0;
        for (std::size_t v = 1; v <= n_; ++v)
            if (value_[v] == -1 && (best == 0 || activity_[v] > activity_[best])) best = v;
        if (best == 0) return 0;
        return phase_[best] ? static_cast<int>(best) : -static_cast<int>(best);
    }

    void finish(std::size_t line) {
        if (!proof_.clause(line).empty())
            throw std::logic_error("CDCL certificate does not end with the empty clause");
        result_.certificate_generated_lines = proof_.size();
        result_.certificate = proof_.extract(line);
    }

    const Formula& formula_;
    std::size_t n_;
    const SolverOptions& options_;
    SolveResult& result_;
    bool certify_;
    std::vector<int> value_;
    std::vector<std::size_t> level_;
    std::vector<std::size_t> reason_;
    std::vector<unsigned char> seen_;
    std::vector<unsigned char> phase_;
    std::vector<double> activity_;
    double activity_increment_ = 1.0;
    std::vector<std::vector<std::size_t>> watches_;
    std::vector<std::vector<int>> clauses_;
    std::vector<std::size_t> input_index_;
    std::vector<std::size_t> learned_line_;
    std::vector<int> trail_;
    std::vector<std::size_t> trail_lim_;
    std::size_t qhead_ = 0;
    ProofBuilder proof_;
};

} // namespace

SolveResult solve_cdcl(const Formula& formula, std::size_t n_vars, const SolverOptions& options) {
    if (n_vars > static_cast<std::size_t>(INT32_MAX))
        throw std::invalid_argument("variable count exceeds supported literal range");
    for (const auto& clause : formula)
        for (const int literal : clause)
            if (literal == 0 || var_of(literal) > n_vars)
                throw std::invalid_argument("literal outside declared variable range");
    SolveResult result;
    Cdcl solver(formula, n_vars, options, result);
    result.status = solver.run();
    if (result.status != SolveStatus::sat) result.assignment.clear();
    return result;
}

} // namespace pnp
