#include "pnp/generator.hpp"
#include "pnp/solver.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace pnp {
SolveResult solve_dpll_baseline(const Formula&, std::size_t, const SolverOptions&);
}

namespace {

const char* status_name(pnp::SolveStatus status) {
    switch (status) {
        case pnp::SolveStatus::sat: return "SAT";
        case pnp::SolveStatus::unsat: return "UNSAT";
        case pnp::SolveStatus::unknown: return "UNKNOWN";
    }
    return "INVALID";
}

double median(std::vector<double> values) {
    std::sort(values.begin(), values.end());
    const auto middle = values.size() / 2U;
    if (values.size() % 2U != 0U) return values[middle];
    return (values[middle - 1U] + values[middle]) / 2.0;
}

struct Sample {
    double baseline_us;
    double optimized_us;
    pnp::SolveStatus baseline_status;
    pnp::SolveStatus optimized_status;
};

} // namespace

int main(int argc, char** argv) {
    try {
        const std::string output_path = argc > 1 ? argv[1] : "phase-3-benchmark.csv";
        std::ofstream output(output_path);
        if (!output) throw std::runtime_error("cannot open benchmark output file");

        output << "variables,clauses,ratio,seed,status_baseline,status_optimized,"
                  "baseline_us,optimized_us,speedup,baseline_decisions,optimized_decisions,"
                  "baseline_propagations,optimized_propagations\n";

        constexpr std::size_t sizes[] = {40, 60, 80};
        constexpr double ratios[] = {3.0, 4.26, 5.0};
        constexpr std::uint64_t seeds[] = {101, 202, 303};
        constexpr std::size_t decision_budget = 1500;
        std::size_t comparable = 0;
        std::size_t unknown_samples = 0;

        std::cout << "Phase 3 baseline vs watched-literal/trail benchmark\n"
                  << "Compiler build mode is supplied by CMake; decision budget="
                  << decision_budget << "\n";

        for (const auto variables : sizes) {
            for (const auto ratio : ratios) {
                for (const auto seed : seeds) {
                    const auto clauses = static_cast<std::size_t>(
                        std::llround(static_cast<double>(variables) * ratio));
                    const auto formula = pnp::random_k_sat(variables, clauses, 3, seed);
                    pnp::SolverOptions options;
                    options.max_decisions = decision_budget;
                    options.pure_literal_elimination = true;

                    const auto baseline_start = std::chrono::steady_clock::now();
                    const auto baseline = pnp::solve_dpll_baseline(formula, variables, options);
                    const auto baseline_end = std::chrono::steady_clock::now();

                    const auto optimized_start = std::chrono::steady_clock::now();
                    const auto optimized = pnp::solve_dpll(formula, variables, options);
                    const auto optimized_end = std::chrono::steady_clock::now();

                    const double baseline_us =
                        std::chrono::duration<double, std::micro>(baseline_end - baseline_start).count();
                    const double optimized_us =
                        std::chrono::duration<double, std::micro>(optimized_end - optimized_start).count();

                    if (baseline.status == pnp::SolveStatus::sat &&
                        !pnp::verify_assignment(formula, variables, baseline.assignment))
                        throw std::runtime_error("baseline returned an invalid SAT model");
                    if (optimized.status == pnp::SolveStatus::sat &&
                        !pnp::verify_assignment(formula, variables, optimized.assignment))
                        throw std::runtime_error("optimized solver returned an invalid SAT model");

                    if (baseline.status != pnp::SolveStatus::unknown &&
                        optimized.status != pnp::SolveStatus::unknown) {
                        if (baseline.status != optimized.status)
                            throw std::runtime_error("baseline and optimized solver disagree on a definitive result");
                        ++comparable;
                    } else {
                        ++unknown_samples;
                    }

                    const double speedup = optimized_us > 0.0 ? baseline_us / optimized_us : 0.0;
                    output << variables << ',' << clauses << ',' << ratio << ',' << seed << ','
                           << status_name(baseline.status) << ',' << status_name(optimized.status) << ','
                           << std::fixed << std::setprecision(3)
                           << baseline_us << ',' << optimized_us << ',' << speedup << ','
                           << baseline.decisions << ',' << optimized.decisions << ','
                           << baseline.propagations << ',' << optimized.propagations << '\n';

                    std::cout << "n=" << variables << " ratio=" << ratio << " seed=" << seed
                              << " baseline=" << status_name(baseline.status)
                              << " optimized=" << status_name(optimized.status)
                              << " time_us=" << baseline_us << '/' << optimized_us << '\n';
                }
            }
        }

        output.close();
        std::cout << "Comparable definitive samples: " << comparable
                  << "; samples with at least one UNKNOWN: " << unknown_samples
                  << "\nCSV: " << output_path << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
