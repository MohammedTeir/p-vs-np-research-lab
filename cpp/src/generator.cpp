#include "pnp/generator.hpp"
#include <algorithm>
#include <numeric>
#include <random>
#include <stdexcept>
namespace pnp {
Formula random_k_sat(std::size_t n_vars, std::size_t n_clauses,
                     std::size_t k, std::uint64_t seed) {
    if (n_vars == 0 || k == 0 || k > n_vars)
        throw std::invalid_argument("require n_vars >= 1 and 1 <= k <= n_vars");
    std::mt19937_64 rng(seed);
    Formula result;
    result.reserve(n_clauses);
    std::vector<int> vars(n_vars);
    std::iota(vars.begin(), vars.end(), 1);
    for (std::size_t i = 0; i < n_clauses; ++i) {
        std::shuffle(vars.begin(), vars.end(), rng);
        Clause clause;
        clause.reserve(k);
        for (std::size_t j = 0; j < k; ++j) {
            int v = vars[j];
            clause.push_back((rng() & 1ULL) ? v : -v);
        }
        result.push_back(std::move(clause));
    }
    return result;
}
}
