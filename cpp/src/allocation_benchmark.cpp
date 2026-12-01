#include "pnp/generator.hpp"
#include "pnp/solver.hpp"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <new>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace allocation_probe {
std::atomic<bool> enabled{false};
std::atomic<std::uint64_t> bytes{0};
std::atomic<std::uint64_t> calls{0};
void begin() { bytes.store(0, std::memory_order_relaxed); calls.store(0, std::memory_order_relaxed); enabled.store(true, std::memory_order_release); }
void end() { enabled.store(false, std::memory_order_release); }
}

void* operator new(std::size_t size) {
    if (void* p = std::malloc(size == 0 ? 1 : size)) {
        if (allocation_probe::enabled.load(std::memory_order_acquire)) {
            allocation_probe::bytes.fetch_add(size, std::memory_order_relaxed);
            allocation_probe::calls.fetch_add(1, std::memory_order_relaxed);
        }
        return p;
    }
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* p) noexcept { std::free(p); }
void operator delete[](void* p) noexcept { ::operator delete(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }

namespace pnp {
SolveResult solve_dpll_baseline(const Formula&, std::size_t, const SolverOptions&);
}

namespace {
pnp::Formula planted_3_sat(std::size_t variables, std::size_t clauses, std::uint64_t seed) {
    std::mt19937_64 rng(seed);
    std::vector<int> planted(variables + 1U, 1);
    for (std::size_t v = 1; v <= variables; ++v) planted[v] = (rng() & 1U) ? 1 : 0;
    std::vector<std::size_t> order(variables);
    for (std::size_t i = 0; i < variables; ++i) order[i] = i + 1U;
    pnp::Formula formula; formula.reserve(clauses);
    for (std::size_t c = 0; c < clauses; ++c) {
        std::shuffle(order.begin(), order.end(), rng);
        pnp::Clause clause; clause.reserve(3U); bool satisfied = false;
        for (std::size_t j = 0; j < 3U; ++j) {
            const auto v = order[j]; const bool positive = (rng() & 1U) != 0U;
            clause.push_back(positive ? static_cast<int>(v) : -static_cast<int>(v));
            satisfied = satisfied || (positive ? planted[v] == 1 : planted[v] == 0);
        }
        if (!satisfied) clause[0] = planted[order[0]] == 1 ? static_cast<int>(order[0]) : -static_cast<int>(order[0]);
        formula.push_back(std::move(clause));
    }
    return formula;
}
template<class Fn> std::pair<std::uint64_t,std::uint64_t> measure(Fn&& fn) {
    allocation_probe::begin();
    try { fn(); } catch (...) { allocation_probe::end(); throw; }
    allocation_probe::end();
    return {allocation_probe::bytes.load(std::memory_order_relaxed), allocation_probe::calls.load(std::memory_order_relaxed)};
}
}

int main(int argc, char** argv) {
    try {
        const std::string path = argc > 1 ? argv[1] : "phase-3-allocation.csv";
        std::ofstream out(path); if (!out) throw std::runtime_error("cannot open allocation CSV");
        out << "family,variables,clauses,ratio,seed,solver,repeats,median_allocated_bytes,median_allocation_calls,status\n";
        constexpr std::size_t sizes[] = {40,60,80,100,120};
        constexpr double ratios[] = {3.0,4.26,5.0};
        constexpr std::uint64_t seeds[] = {101,202,303};
        constexpr const char* families[] = {"random","planted"};
        constexpr std::size_t repeats = 3, budget = 1500;
        for (const char* family : families) for (auto n : sizes) {
            const std::size_t ratio_count = n >= 100U ? 2U : 3U;
            for (std::size_t ri=0; ri<ratio_count; ++ri) for (auto seed : seeds) {
                const double ratio = ratios[ri];
                const auto m = static_cast<std::size_t>(std::llround(static_cast<double>(n)*ratio));
                const auto formula = std::string(family)=="random" ? pnp::random_k_sat(n,m,3,seed) : planted_3_sat(n,m,seed);
                pnp::SolverOptions options; options.max_decisions=budget; options.pure_literal_elimination=true;
                for (const char* solver : {"baseline","optimized"}) {
                    std::vector<std::uint64_t> byte_samples, call_samples;
                    pnp::SolveStatus status = pnp::SolveStatus::unknown;
                    for (std::size_t r=0; r<repeats; ++r) {
                        const auto sample = measure([&] {
                            const auto result = std::string(solver)=="baseline"
                                ? pnp::solve_dpll_baseline(formula,n,options) : pnp::solve_dpll(formula,n,options);
                            status = result.status;
                            if (status==pnp::SolveStatus::sat && !pnp::verify_assignment(formula,n,result.assignment))
                                throw std::runtime_error("invalid SAT assignment");
                        });
                        byte_samples.push_back(sample.first); call_samples.push_back(sample.second);
                    }
                    std::sort(byte_samples.begin(),byte_samples.end()); std::sort(call_samples.begin(),call_samples.end());
                    const char* status_name = status==pnp::SolveStatus::sat ? "SAT" : status==pnp::SolveStatus::unsat ? "UNSAT" : "UNKNOWN";
                    out << family << "," << n << "," << m << "," << ratio << "," << seed << "," << solver << ","
                        << repeats << "," << byte_samples[1] << "," << call_samples[1] << "," << status_name << "\n";
                }
            }
        }
        out.close(); if (!out) throw std::runtime_error("failed writing allocation CSV");
        std::cout << "Allocation profile written to " << path << "\n"; return 0;
    } catch (const std::exception& e) { std::cerr << "Allocation benchmark failed: " << e.what() << "\n"; return 1; }
}
