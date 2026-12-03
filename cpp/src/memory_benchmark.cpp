#include "pnp/generator.hpp"
#include "pnp/solver.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <random>
#include <utility>
#include <stdexcept>
#include <string>
#include <vector>

#if defined(__linux__)
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#else
#error "pnp_memory_benchmark currently requires Linux wait4/getrusage semantics"
#endif

namespace pnp {
SolveResult solve_dpll_baseline(const Formula&, std::size_t, const SolverOptions&);
}

namespace {

pnp::Formula planted_3_sat(std::size_t variables, std::size_t clauses,
                           std::uint64_t seed) {
    if (variables < 3U) throw std::invalid_argument("planted 3-SAT needs at least 3 variables");
    std::mt19937_64 rng(seed);
    std::vector<int> planted(variables + 1U, 1);
    for (std::size_t v = 1; v <= variables; ++v)
        planted[v] = (rng() & 1U) != 0U ? 1 : 0;

    std::vector<std::size_t> order(variables);
    for (std::size_t i = 0; i < variables; ++i) order[i] = i + 1U;
    pnp::Formula formula;
    formula.reserve(clauses);
    for (std::size_t c = 0; c < clauses; ++c) {
        std::shuffle(order.begin(), order.end(), rng);
        pnp::Clause clause;
        bool satisfied = false;
        for (std::size_t j = 0; j < 3U; ++j) {
            const auto v = order[j];
            const bool positive = (rng() & 1U) != 0U;
            clause.push_back(positive ? static_cast<int>(v) : -static_cast<int>(v));
            satisfied = satisfied || (positive ? planted[v] == 1 : planted[v] == 0);
        }
        if (!satisfied)
            clause[0] = planted[order[0]] == 1 ? static_cast<int>(order[0])
                                                : -static_cast<int>(order[0]);
        formula.push_back(std::move(clause));
    }
    return formula;
}

std::size_t parse_size(const char* value, const char* label) {
    std::size_t consumed = 0;
    const auto parsed = std::stoull(value, &consumed);
    if (consumed != std::string(value).size())
        throw std::invalid_argument(std::string("invalid ") + label);
    return static_cast<std::size_t>(parsed);
}

double parse_double(const char* value, const char* label) {
    std::size_t consumed = 0;
    const double parsed = std::stod(value, &consumed);
    if (consumed != std::string(value).size())
        throw std::invalid_argument(std::string("invalid ") + label);
    return parsed;
}

int child_main(int argc, char** argv) {
    if (argc != 8) throw std::invalid_argument("invalid memory benchmark child arguments");
    const std::string solver = argv[2];
    const std::string family = argv[3];
    const auto variables = parse_size(argv[4], "variables");
    const auto ratio = parse_double(argv[5], "ratio");
    const auto seed = static_cast<std::uint64_t>(parse_size(argv[6], "seed"));
    const auto budget = parse_size(argv[7], "decision budget");
    const auto clauses = static_cast<std::size_t>(
        std::llround(static_cast<double>(variables) * ratio));

    const auto formula = family == "random"
        ? pnp::random_k_sat(variables, clauses, 3, seed)
        : planted_3_sat(variables, clauses, seed);
    pnp::SolverOptions options;
    options.max_decisions = budget;
    options.pure_literal_elimination = true;
    const auto result = solver == "baseline"
        ? pnp::solve_dpll_baseline(formula, variables, options)
        : pnp::solve_dpll(formula, variables, options);
    if (result.status == pnp::SolveStatus::sat &&
        !pnp::verify_assignment(formula, variables, result.assignment))
        throw std::runtime_error("memory child solver returned an invalid SAT model");
    return 0;
}

long run_child_peak_rss(const char* executable, const char* solver,
                        const char* family, std::size_t variables,
                        double ratio, std::uint64_t seed, std::size_t budget) {
    const std::string variables_arg = std::to_string(variables);
    const std::string ratio_arg = std::to_string(ratio);
    const std::string seed_arg = std::to_string(seed);
    const std::string budget_arg = std::to_string(budget);
    const pid_t child = ::fork();
    if (child < 0) throw std::runtime_error("fork failed");
    if (child == 0) {
        ::execl(executable, executable, "--child", solver, family,
                variables_arg.c_str(), ratio_arg.c_str(), seed_arg.c_str(),
                budget_arg.c_str(), static_cast<char*>(nullptr));
        ::_exit(127);
    }
    int status = 0;
    struct rusage usage {};
    if (::wait4(child, &status, 0, &usage) < 0)
        throw std::runtime_error("wait4 failed");
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0)
        throw std::runtime_error(std::string("memory child failed for ") + solver);
    return usage.ru_maxrss; // Linux reports ru_maxrss in KiB.
}

long median(std::vector<long> values) {
    std::sort(values.begin(), values.end());
    const auto mid = values.size() / 2U;
    if (values.size() % 2U != 0U) return values[mid];
    return (values[mid - 1U] + values[mid]) / 2L;
}

} // namespace

int main(int argc, char** argv) {
    try {
        if (argc > 1 && std::string(argv[1]) == "--child")
            return child_main(argc, argv);

        const std::string output_path = argc > 1 ? argv[1] : "phase-3-memory.csv";
        std::ofstream output(output_path);
        if (!output) throw std::runtime_error("cannot open memory output CSV");
        output << "family,variables,clauses,ratio,seed,decision_budget,repeats,"
                  "baseline_peak_rss_kb,optimized_peak_rss_kb\n";

        constexpr std::size_t sizes[] = {40, 60, 80, 100, 120};
        constexpr double ratios[] = {3.0, 4.26, 5.0};
        constexpr std::uint64_t seeds[] = {101, 202, 303};
        constexpr const char* families[] = {"random", "planted"};
        constexpr std::size_t budget = 1500;
        constexpr std::size_t repeats = 3;

        std::size_t count = 0;
        for (const auto* family : families) {
            for (const auto variables : sizes) {
                const std::size_t ratio_count = variables >= 100U ? 2U : 3U;
                for (std::size_t ri = 0; ri < ratio_count; ++ri) {
                    const auto ratio = ratios[ri];
                    const auto clauses = static_cast<std::size_t>(
                        std::llround(static_cast<double>(variables) * ratio));
                    for (const auto seed : seeds) {
                        std::vector<long> baseline_samples;
                        std::vector<long> optimized_samples;
                        for (std::size_t repeat = 0; repeat < repeats; ++repeat) {
                            baseline_samples.push_back(run_child_peak_rss(
                                argv[0], "baseline", family, variables, ratio, seed, budget));
                            optimized_samples.push_back(run_child_peak_rss(
                                argv[0], "optimized", family, variables, ratio, seed, budget));
                        }
                        const long baseline_peak = median(baseline_samples);
                        const long optimized_peak = median(optimized_samples);
                        output << family << ',' << variables << ',' << clauses << ','
                               << ratio << ',' << seed << ',' << budget << ',' << repeats << ','
                               << baseline_peak << ',' << optimized_peak << '\n';
                        ++count;
                    }
                }
            }
        }
        output.close();
        if (!output) throw std::runtime_error("failed writing memory CSV");
        std::cout << "Measured " << count << " instances; " << repeats
                  << " fresh-process repetitions per solver and instance. CSV: "
                  << output_path << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Memory benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
