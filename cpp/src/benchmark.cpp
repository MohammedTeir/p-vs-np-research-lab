#include "pnp/generator.hpp"
#include "pnp/solver.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

#if defined(__linux__)
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

namespace pnp {
SolveResult solve_dpll_baseline(const Formula&, std::size_t, const SolverOptions&);
}

namespace {

using Clock = std::chrono::steady_clock;
constexpr std::size_t kDefaultTrials = 5;
constexpr std::size_t kLargeInstanceTrials = 3;
constexpr std::size_t kDecisionBudget = 1500;

const char* status_name(pnp::SolveStatus status) {
    switch (status) {
        case pnp::SolveStatus::sat: return "SAT";
        case pnp::SolveStatus::unsat: return "UNSAT";
        case pnp::SolveStatus::unknown: return "UNKNOWN";
    }
    return "INVALID";
}

struct Measurement {
    double baseline_us = 0.0;
    double optimized_us = 0.0;
};

struct Outcome {
    pnp::SolveResult baseline;
    pnp::SolveResult optimized;
};

template <typename Function>
double measure_us(Function&& function) {
    const auto start = Clock::now();
    function();
    const auto end = Clock::now();
    return std::chrono::duration<double, std::micro>(end - start).count();
}

double median(std::vector<double> values) {
    if (values.empty()) throw std::invalid_argument("median requires samples");
    std::sort(values.begin(), values.end());
    const auto middle = values.size() / 2U;
    if (values.size() % 2U != 0U) return values[middle];
    return (values[middle - 1U] + values[middle]) / 2.0;
}

double minimum(const std::vector<double>& values) {
    return *std::min_element(values.begin(), values.end());
}

double maximum(const std::vector<double>& values) {
    return *std::max_element(values.begin(), values.end());
}

// Measure each implementation in a fresh child process so its peak RSS high-water
// mark is not contaminated by the other solver's allocations.
long measure_peak_rss_kb(const std::function<void()>& function) {
#if defined(__linux__)
    int pipe_fds[2];
    if (::pipe(pipe_fds) != 0) throw std::runtime_error("pipe failed for RSS measurement");
    const pid_t child = ::fork();
    if (child < 0) {
        ::close(pipe_fds[0]);
        ::close(pipe_fds[1]);
        throw std::runtime_error("fork failed for RSS measurement");
    }
    if (child == 0) {
        ::close(pipe_fds[0]);
        long peak_kb = -1;
        try {
            function();
            struct rusage usage {};
            if (::getrusage(RUSAGE_SELF, &usage) != 0) ::_exit(3);
            peak_kb = usage.ru_maxrss;
        } catch (...) {
            ::_exit(4);
        }
        const auto written = ::write(pipe_fds[1], &peak_kb, sizeof(peak_kb));
        ::close(pipe_fds[1]);
        ::_exit(written == static_cast<ssize_t>(sizeof(peak_kb)) ? 0 : 5);
    }
    ::close(pipe_fds[1]);
    long peak_kb = -1;
    const auto received = ::read(pipe_fds[0], &peak_kb, sizeof(peak_kb));
    ::close(pipe_fds[0]);
    int status = 0;
    if (::waitpid(child, &status, 0) < 0 || !WIFEXITED(status) || WEXITSTATUS(status) != 0 ||
        received != static_cast<ssize_t>(sizeof(peak_kb)))
        throw std::runtime_error("isolated RSS measurement child failed");
    return peak_kb;
#else
    (void)function;
    return -1;
#endif
}

pnp::Formula planted_3_sat(std::size_t variables, std::size_t clauses,
                           std::uint64_t seed) {
    if (variables < 3U) throw std::invalid_argument("planted 3-SAT needs at least 3 variables");
    std::mt19937_64 rng(seed);
    std::vector<int> planted(variables + 1U, 1);
    for (std::size_t variable = 1; variable <= variables; ++variable)
        planted[variable] = (rng() & 1U) != 0U ? 1 : 0;

    std::vector<std::size_t> order(variables);
    for (std::size_t i = 0; i < variables; ++i) order[i] = i + 1U;

    pnp::Formula formula;
    formula.reserve(clauses);
    for (std::size_t c = 0; c < clauses; ++c) {
        std::shuffle(order.begin(), order.end(), rng);
        pnp::Clause clause;
        clause.reserve(3U);
        bool satisfied = false;
        for (std::size_t j = 0; j < 3U; ++j) {
            const auto variable = order[j];
            const bool positive = (rng() & 1U) != 0U;
            const int literal = positive ? static_cast<int>(variable)
                                         : -static_cast<int>(variable);
            clause.push_back(literal);
            const bool literal_satisfied = positive ? planted[variable] == 1
                                                    : planted[variable] == 0;
            satisfied = satisfied || literal_satisfied;
        }
        if (!satisfied) clause[0] = planted[order[0]] == 1
            ? static_cast<int>(order[0]) : -static_cast<int>(order[0]);
        formula.push_back(std::move(clause));
    }
    return formula;
}

void verify_outcome(const pnp::Formula& formula, std::size_t variables,
                    const Outcome& outcome) {
    if (outcome.baseline.status == pnp::SolveStatus::sat &&
        !pnp::verify_assignment(formula, variables, outcome.baseline.assignment))
        throw std::runtime_error("baseline returned an invalid SAT model");
    if (outcome.optimized.status == pnp::SolveStatus::sat &&
        !pnp::verify_assignment(formula, variables, outcome.optimized.assignment))
        throw std::runtime_error("optimized solver returned an invalid SAT model");
    if (outcome.baseline.status != pnp::SolveStatus::unknown &&
        outcome.optimized.status != pnp::SolveStatus::unknown &&
        outcome.baseline.status != outcome.optimized.status)
        throw std::runtime_error("solvers disagree on a definitive result");
}

} // namespace

int main(int argc, char** argv) {
    try {
        const std::string output_path = argc > 1 ? argv[1] : "phase-3-benchmark.csv";
        std::ofstream output(output_path);
        if (!output) throw std::runtime_error("cannot open benchmark output file");

        output << "family,variables,clauses,ratio,seed,trials,decision_budget,"
                  "status_baseline,status_optimized,baseline_median_us,baseline_min_us,"
                  "baseline_max_us,optimized_median_us,optimized_min_us,optimized_max_us,"
                  "median_speedup,baseline_decisions,optimized_decisions,"
                  "baseline_propagations,optimized_propagations,baseline_conflicts,"
                  "optimized_conflicts,baseline_backtracks,optimized_backtracks,"
                  "baseline_peak_rss_kb,optimized_peak_rss_kb\n";

        constexpr std::size_t sizes[] = {40, 60, 80, 100, 120};
        constexpr double ratios[] = {3.0, 4.26, 5.0};
        constexpr std::uint64_t seeds[] = {101, 202, 303};
        constexpr const char* families[] = {"random", "planted"};

        std::size_t instance_count = 0;
        std::size_t comparable = 0;
        std::size_t unknown_samples = 0;
        std::size_t sat_count = 0;
        std::size_t unsat_count = 0;

        std::cout << "Repeated Phase 3 benchmark; trials=5 (3 for n>=100)"
                  << ", decision_budget=" << kDecisionBudget
                  << ", warmup=1 per solver and instance\n";

        for (const auto* family : families) {
            for (const auto variables : sizes) {
                const std::size_t ratio_count = variables >= 100U ? 2U : 3U;
                for (std::size_t ratio_index = 0; ratio_index < ratio_count; ++ratio_index) {
                    const auto ratio = ratios[ratio_index];
                    for (const auto seed : seeds) {
                        const std::size_t trials = variables >= 100U
                            ? kLargeInstanceTrials : kDefaultTrials;
                        const auto clauses = static_cast<std::size_t>(
                            std::llround(static_cast<double>(variables) * ratio));
                        const auto formula = std::string(family) == "random"
                            ? pnp::random_k_sat(variables, clauses, 3, seed)
                            : planted_3_sat(variables, clauses, seed);
                        pnp::SolverOptions options;
                        options.max_decisions = kDecisionBudget;
                        options.pure_literal_elimination = true;

                        Outcome outcome;
                        // Warm both implementations once; these timings are discarded.
                        outcome.baseline = pnp::solve_dpll_baseline(formula, variables, options);
                        outcome.optimized = pnp::solve_dpll(formula, variables, options);
                        verify_outcome(formula, variables, outcome);

                        std::vector<double> baseline_times;
                        std::vector<double> optimized_times;
                        baseline_times.reserve(trials);
                        optimized_times.reserve(trials);

                        for (std::size_t trial = 0; trial < trials; ++trial) {
                            if ((trial % 2U) == 0U) {
                                baseline_times.push_back(measure_us([&] {
                                    outcome.baseline = pnp::solve_dpll_baseline(formula, variables, options);
                                }));
                                optimized_times.push_back(measure_us([&] {
                                    outcome.optimized = pnp::solve_dpll(formula, variables, options);
                                }));
                            } else {
                                optimized_times.push_back(measure_us([&] {
                                    outcome.optimized = pnp::solve_dpll(formula, variables, options);
                                }));
                                baseline_times.push_back(measure_us([&] {
                                    outcome.baseline = pnp::solve_dpll_baseline(formula, variables, options);
                                }));
                            }
                            verify_outcome(formula, variables, outcome);
                        }

                        const double baseline_median = median(baseline_times);
                        const double optimized_median = median(optimized_times);
                        const double speedup = optimized_median > 0.0
                            ? baseline_median / optimized_median : 0.0;

                        const long baseline_peak_rss_kb = measure_peak_rss_kb([&] {
                            const auto result = pnp::solve_dpll_baseline(formula, variables, options);
                            if (result.status == pnp::SolveStatus::sat &&
                                !pnp::verify_assignment(formula, variables, result.assignment))
                                throw std::runtime_error("baseline RSS child produced invalid model");
                        });
                        const long optimized_peak_rss_kb = measure_peak_rss_kb([&] {
                            const auto result = pnp::solve_dpll(formula, variables, options);
                            if (result.status == pnp::SolveStatus::sat &&
                                !pnp::verify_assignment(formula, variables, result.assignment))
                                throw std::runtime_error("optimized RSS child produced invalid model");
                        });

                        if (outcome.baseline.status == pnp::SolveStatus::unknown ||
                            outcome.optimized.status == pnp::SolveStatus::unknown) {
                            ++unknown_samples;
                        } else {
                            ++comparable;
                            if (outcome.baseline.status == pnp::SolveStatus::sat) ++sat_count;
                            else ++unsat_count;
                        }

                        output << family << ',' << variables << ',' << clauses << ','
                               << std::fixed << std::setprecision(2) << ratio << ','
                               << seed << ',' << trials << ',' << kDecisionBudget << ','
                               << status_name(outcome.baseline.status) << ','
                               << status_name(outcome.optimized.status) << ','
                               << std::setprecision(3)
                               << baseline_median << ',' << minimum(baseline_times) << ','
                               << maximum(baseline_times) << ',' << optimized_median << ','
                               << minimum(optimized_times) << ',' << maximum(optimized_times) << ','
                               << std::setprecision(4) << speedup << ','
                               << outcome.baseline.decisions << ',' << outcome.optimized.decisions << ','
                               << outcome.baseline.propagations << ',' << outcome.optimized.propagations << ','
                               << outcome.baseline.conflicts << ',' << outcome.optimized.conflicts << ','
                               << outcome.baseline.backtracks << ',' << outcome.optimized.backtracks << ','
                               << baseline_peak_rss_kb << ',' << optimized_peak_rss_kb << '\n';

                        ++instance_count;
                        std::cout << family << " n=" << variables << " ratio=" << ratio
                                  << " seed=" << seed << " status="
                                  << status_name(outcome.optimized.status)
                                  << " median_us=" << baseline_median << '/'
                                  << optimized_median << " speedup=" << speedup << "x\n";
                    }
                }
            }
        }

        output.close();
        if (!output) throw std::runtime_error("failed while writing benchmark output");
        std::cout << "Instances: " << instance_count
                  << "; comparable: " << comparable
                  << "; SAT: " << sat_count << "; UNSAT: " << unsat_count
                  << "; with UNKNOWN: " << unknown_samples
                  << "\nCSV: " << output_path << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
