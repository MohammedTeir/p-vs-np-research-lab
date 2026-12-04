#pragma once
// Internal: shared by the DPLL (solver.cpp) and CDCL (cdcl.cpp) certificate producers.

#include "pnp/solver.hpp"

#include <algorithm>
#include <array>
#include <cstddef>
#include <limits>
#include <stdexcept>
#include <utility>
#include <vector>

namespace pnp {
namespace detail {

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

} // namespace detail
} // namespace pnp
