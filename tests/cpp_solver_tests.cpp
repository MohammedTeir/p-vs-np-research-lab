#include "pnp/solver.hpp"

#include <algorithm>

#include <cstdint>
#include <iostream>
#include <random>
#include <set>
#include <stdexcept>
#include <vector>

namespace {

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

bool brute_force_sat(const pnp::Formula& formula, std::size_t variables) {
    const std::uint64_t limit = std::uint64_t{1} << variables;
    for (std::uint64_t mask = 0; mask < limit; ++mask) {
        std::vector<std::int8_t> assignment(variables + 1, 0);
        for (std::size_t v = 1; v <= variables; ++v)
            assignment[v] = static_cast<std::int8_t>((mask >> (v - 1)) & 1U);
        if (pnp::verify_assignment(formula, variables, assignment)) return true;
    }
    return false;
}

void test_edge_cases() {
    auto empty = pnp::solve_dpll({}, 0);
    require(empty.status == pnp::SolveStatus::sat, "empty CNF must be SAT");
    require(pnp::verify_assignment({}, 0, empty.assignment), "empty model must verify");

    auto contradiction = pnp::solve_dpll({{}}, 0);
    require(contradiction.status == pnp::SolveStatus::unsat, "empty clause must be UNSAT");

    auto unit = pnp::solve_dpll({{1}, {-2, 1}}, 2);
    require(unit.status == pnp::SolveStatus::sat, "unit formula must be SAT");
    require(pnp::verify_assignment({{1}, {-2, 1}}, 2, unit.assignment),
            "unit model must verify");

    pnp::SolverOptions no_search;
    no_search.max_decisions = 0;
    const pnp::Formula requires_branching{{1, 2}, {-1, 2}, {1, -2}, {-1, -2}};
    require(pnp::solve_dpll(requires_branching, 2, no_search).status ==
                pnp::SolveStatus::unknown,
            "zero decision budget must return UNKNOWN when branching is required");
    require(pnp::solve_dpll(requires_branching, 2).status == pnp::SolveStatus::unsat,
            "contradictory four-clause formula must be UNSAT");
}

void test_clause_edge_cases_and_option_parity() {
    // Repeated literals must not change satisfiability.
    const pnp::Formula repeated_literal{{1, 1}, {-1, -1}};
    auto repeated = pnp::solve_dpll(repeated_literal, 1);
    require(repeated.status == pnp::SolveStatus::unsat,
            "repeated literals must preserve clause semantics");

    // A tautological clause is always satisfied, including with either assignment.
    const pnp::Formula tautology{{1, -1}};
    auto tautological = pnp::solve_dpll(tautology, 1);
    require(tautological.status == pnp::SolveStatus::sat,
            "tautological clause must be SAT");
    require(pnp::verify_assignment(tautology, 1, tautological.assignment),
            "tautology SAT model must verify");

    // Contradictory unit clauses must be detected at the root.
    const pnp::Formula contradictory_units{{1}, {-1}};
    for (bool enable_pure_literals : {false, true}) {
        pnp::SolverOptions options;
        options.pure_literal_elimination = enable_pure_literals;
        const auto result = pnp::solve_dpll(contradictory_units, 1, options);
        require(result.status == pnp::SolveStatus::unsat,
                "contradictory unit clauses must be UNSAT with either PLE setting");
    }

    // The PLE toggle must not change the definitive answer on a mixed formula.
    const pnp::Formula mixed{{1, 2}, {-1, 2}, {1, -2}};
    pnp::SolverOptions with_ple;
    pnp::SolverOptions without_ple;
    without_ple.pure_literal_elimination = false;
    const auto enabled = pnp::solve_dpll(mixed, 2, with_ple);
    const auto disabled = pnp::solve_dpll(mixed, 2, without_ple);
    require(enabled.status == disabled.status,
            "pure-literal elimination toggle must preserve solver status");
    if (enabled.status == pnp::SolveStatus::sat) {
        require(pnp::verify_assignment(mixed, 2, enabled.assignment),
                "PLE-enabled model must verify");
        require(pnp::verify_assignment(mixed, 2, disabled.assignment),
                "PLE-disabled model must verify");
    }
}

void test_exhaustive_two_variable_corpus() {
    const std::vector<pnp::Clause> candidates{
        {1}, {-1}, {2}, {-2}, {1, 2}, {1, -2}, {-1, 2}, {-1, -2}
    };
    for (unsigned mask = 0; mask < 256; ++mask) {
        pnp::Formula formula;
        for (unsigned bit = 0; bit < candidates.size(); ++bit)
            if ((mask & (1U << bit)) != 0) formula.push_back(candidates[bit]);
        const bool expected = brute_force_sat(formula, 2);
        const auto actual = pnp::solve_dpll(formula, 2);
        require((actual.status == pnp::SolveStatus::sat) == expected,
                "DPLL disagrees with brute-force oracle");
        if (actual.status == pnp::SolveStatus::sat)
            require(pnp::verify_assignment(formula, 2, actual.assignment),
                    "solver returned an invalid SAT assignment");
    }
}


void test_watched_literal_backtracking_corpus() {
    std::mt19937_64 rng(0x5A17D11ULL);
    for (unsigned sample = 0; sample < 500; ++sample) {
        constexpr std::size_t variables = 5;
        pnp::Formula formula;
        for (unsigned clause_index = 0; clause_index < 18; ++clause_index) {
            std::vector<int> pool{1, 2, 3, 4, 5};
            std::shuffle(pool.begin(), pool.end(), rng);
            pnp::Clause clause;
            for (std::size_t j = 0; j < 3; ++j) {
                const int variable = pool[j];
                clause.push_back((rng() & 1U) ? variable : -variable);
            }
            formula.push_back(std::move(clause));
        }
        const bool expected = brute_force_sat(formula, variables);
        const auto actual = pnp::solve_dpll(formula, variables);
        require((actual.status == pnp::SolveStatus::sat) == expected,
                "watched-literal solver disagrees with brute-force 3-SAT oracle");
        if (actual.status == pnp::SolveStatus::sat)
            require(pnp::verify_assignment(formula, variables, actual.assignment),
                    "watched-literal solver returned invalid model");
    }
}

void test_long_unit_propagation_chain() {
    constexpr std::size_t variables = 3000;
    pnp::Formula formula;
    formula.push_back({1});
    for (std::size_t variable = 1; variable < variables; ++variable)
        formula.push_back({-static_cast<int>(variable),
                            static_cast<int>(variable + 1)});
    const auto result = pnp::solve_dpll(formula, variables);
    require(result.status == pnp::SolveStatus::sat,
            "long implication chain must be SAT");
    require(pnp::verify_assignment(formula, variables, result.assignment),
            "long implication chain model must verify");
    require(result.decisions == 0,
            "unit propagation chain should not require decisions");
}

void test_validation() {
    bool rejected_zero = false;
    try { (void)pnp::solve_dpll({{0}}, 1); }
    catch (const std::invalid_argument&) { rejected_zero = true; }
    require(rejected_zero, "zero literal must be rejected");

    bool rejected_range = false;
    try { (void)pnp::solve_dpll({{2}}, 1); }
    catch (const std::invalid_argument&) { rejected_range = true; }
    require(rejected_range, "out-of-range literal must be rejected");
}

// Independent set-based checker (Phase 6 semantics), used only by the tests.
bool check_certificate(const pnp::Formula& formula, const std::vector<pnp::ProofStep>& proof) {
    if (proof.empty()) return false;
    std::vector<std::set<int>> lines;
    for (std::size_t i = 0; i < proof.size(); ++i) {
        const auto& step = proof[i];
        if (step.is_input) {
            if (step.clause >= formula.size()) return false;
            lines.emplace_back(formula[step.clause].begin(), formula[step.clause].end());
            continue;
        }
        if (step.left >= i || step.right >= i || step.pivot <= 0) return false;
        const auto& a = lines[step.left];
        const auto& b = lines[step.right];
        const int x = step.pivot;
        int from_a;
        if (a.count(x) && b.count(-x)) from_a = x;
        else if (a.count(-x) && b.count(x)) from_a = -x;
        else return false;
        std::set<int> r;
        for (int l : a) if (l != from_a) r.insert(l);
        for (int l : b) if (l != -from_a) r.insert(l);
        lines.push_back(std::move(r));
    }
    return lines.back().empty();
}

void test_certificates() {
    std::mt19937_64 rng(0xCE27ULL);
    std::size_t certified = 0;
    for (unsigned sample = 0; sample < 3000; ++sample) {
        const std::size_t variables = 1 + rng() % 7;
        pnp::Formula formula;
        const unsigned clauses = static_cast<unsigned>(rng() % 36);
        for (unsigned c = 0; c < clauses; ++c) {
            pnp::Clause clause;
            const unsigned width = (rng() % 50 == 0) ? 0U : 1U + static_cast<unsigned>(rng() % 4);
            for (unsigned j = 0; j < width; ++j) {
                const int v = 1 + static_cast<int>(rng() % variables);
                clause.push_back((rng() & 1U) ? v : -v);
            }
            formula.push_back(std::move(clause));
        }
        for (const int mode : {0, 1, 2, 3}) {
            const bool pure = (mode & 1) == 0;
            pnp::SolverOptions plain;
            plain.pure_literal_elimination = pure;
            plain.majority_polarity = (mode & 2) == 0;
            pnp::SolverOptions certifying = plain;
            certifying.produce_certificate = true;
            const auto a = pnp::solve_dpll(formula, variables, plain);
            const auto b = pnp::solve_dpll(formula, variables, certifying);
            require(a.status == b.status && a.decisions == b.decisions &&
                    a.propagations == b.propagations && a.conflicts == b.conflicts &&
                    a.backtracks == b.backtracks,
                    "certificate production changed the search");
            require((b.status == pnp::SolveStatus::sat) == brute_force_sat(formula, variables),
                    "certifying solver disagrees with brute force");
            require(a.certificate.empty(), "certificate produced without request");
            if (b.status == pnp::SolveStatus::unsat) {
                require(check_certificate(formula, b.certificate), "certificate rejected");
                ++certified;
            } else {
                require(b.certificate.empty(), "certificate attached to a non-UNSAT result");
            }
        }
    }
    require(certified > 1000, "too few UNSAT samples to exercise the certificate path");

    pnp::SolverOptions certifying;
    certifying.produce_certificate = true;
    const auto empty_clause = pnp::solve_dpll({{1}, {}}, 1, certifying);
    require(empty_clause.certificate.size() == 1 && empty_clause.certificate[0].is_input &&
            empty_clause.certificate[0].clause == 1, "empty input clause certificate");
    require(pnp::certificate_json({{true, 0, 0, 0, 0}, {false, 0, 0, 1, 2}}) ==
            "{\"steps\":[{\"clause\":0,\"kind\":\"input\"},"
            "{\"kind\":\"resolve\",\"left\":0,\"pivot\":2,\"right\":1}]}",
            "certificate JSON format");
}

void test_cdcl_certificates() {
    std::mt19937_64 rng(0xCDC1ULL);
    std::size_t certified = 0;
    for (unsigned sample = 0; sample < 3000; ++sample) {
        const std::size_t variables = 1 + rng() % 8;
        pnp::Formula formula;
        const unsigned clauses = static_cast<unsigned>(rng() % 40);
        for (unsigned c = 0; c < clauses; ++c) {
            pnp::Clause clause;
            const unsigned width = (rng() % 60 == 0) ? 0U : 1U + static_cast<unsigned>(rng() % 4);
            for (unsigned j = 0; j < width; ++j) {
                const int v = 1 + static_cast<int>(rng() % variables);
                clause.push_back((rng() & 1U) ? v : -v);
            }
            formula.push_back(std::move(clause));
        }
        pnp::SolverOptions certifying;
        certifying.produce_certificate = true;
        const auto a = pnp::solve_cdcl(formula, variables);
        const auto b = pnp::solve_cdcl(formula, variables, certifying);
        require(a.status == b.status && a.decisions == b.decisions &&
                a.conflicts == b.conflicts && a.propagations == b.propagations,
                "CDCL certificate production changed the search");
        require((b.status == pnp::SolveStatus::sat) == brute_force_sat(formula, variables),
                "CDCL disagrees with brute force");
        if (b.status == pnp::SolveStatus::sat)
            require(pnp::verify_assignment(formula, variables, b.assignment), "CDCL invalid model");
        else {
            require(check_certificate(formula, b.certificate), "CDCL certificate rejected");
            ++certified;
        }
    }
    require(certified > 1000, "too few UNSAT samples for CDCL");

    // Larger random 3-SAT near the threshold: exercises learning, backjumps and restarts.
    for (unsigned sample = 0; sample < 40; ++sample) {
        constexpr std::size_t variables = 60;
        pnp::Formula formula;
        for (unsigned c = 0; c < 256; ++c) {
            pnp::Clause clause;
            for (unsigned j = 0; j < 3; ++j) {
                const int v = 1 + static_cast<int>(rng() % variables);
                clause.push_back((rng() & 1U) ? v : -v);
            }
            formula.push_back(std::move(clause));
        }
        pnp::SolverOptions certifying;
        certifying.produce_certificate = true;
        const auto c = pnp::solve_cdcl(formula, variables, certifying);
        const auto d = pnp::solve_dpll(formula, variables);
        require(c.status == d.status, "CDCL and DPLL disagree");
        if (c.status == pnp::SolveStatus::unsat)
            require(check_certificate(formula, c.certificate), "CDCL certificate rejected (n=60)");
        else
            require(pnp::verify_assignment(formula, variables, c.assignment), "CDCL invalid model (n=60)");
    }
}

} // namespace

int main() {
    try {
        test_edge_cases();
        test_clause_edge_cases_and_option_parity();
        test_exhaustive_two_variable_corpus();
        test_watched_literal_backtracking_corpus();
        test_long_unit_propagation_chain();
        test_validation();
        test_certificates();
        test_cdcl_certificates();
        std::cout << "All C++ DPLL tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Test failure: " << error.what() << '\n';
        return 1;
    }
}
