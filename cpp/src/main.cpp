#include "pnp/cnf.hpp"
#include "pnp/generator.hpp"
#include "pnp/solver.hpp"

#include <charconv>
#include <fstream>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::size_t parse_size(const std::string& text, const char* label) {
    std::size_t value{};
    const auto result = std::from_chars(text.data(), text.data() + text.size(), value);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size()) {
        throw std::invalid_argument(std::string("invalid ") + label + ": " + text);
    }
    return value;
}

struct DimacsInput {
    pnp::Formula formula;
    std::size_t variables = 0;
};

DimacsInput read_dimacs(const std::string& path) {
    std::ifstream input(path);
    if (!input) throw std::runtime_error("cannot open DIMACS input: " + path);

    DimacsInput parsed;
    std::size_t declared_clauses = 0;
    bool has_header = false;
    pnp::Clause clause;
    std::string line;
    while (std::getline(input, line)) {
        std::istringstream stream(line);
        std::string first;
        // A comment line is any line whose first non-blank character is 'c'
        // (matching the Python reader, audit finding A-04).
        if (!(stream >> first) || first.front() == 'c') continue;
        if (first == "p") {
            if (has_header) throw std::runtime_error("duplicate DIMACS header");
            std::string format, vars, clauses, extra;
            if (!(stream >> format >> vars >> clauses) || format != "cnf" ||
                (stream >> extra)) {
                throw std::runtime_error("invalid DIMACS header");
            }
            parsed.variables = parse_size(vars, "variable count");
            declared_clauses = parse_size(clauses, "clause count");
            has_header = true;
            continue;
        }
        if (!has_header) throw std::runtime_error("DIMACS data appears before header");
        std::string token = first;
        do {
            // DIMACS literals are plain decimal tokens: optional '-', then digits.
            const std::size_t digits_from = token.front() == '-' ? 1U : 0U;
            if (token.size() == digits_from ||
                token.find_first_not_of("0123456789", digits_from) != std::string::npos)
                throw std::runtime_error("invalid DIMACS literal: " + token);
            std::size_t consumed = 0;
            long long value = 0;
            try { value = std::stoll(token, &consumed); }
            catch (...) { throw std::runtime_error("invalid DIMACS literal: " + token); }
            if (consumed != token.size() ||
                value < std::numeric_limits<int>::min() ||
                value > std::numeric_limits<int>::max()) {
                throw std::runtime_error("DIMACS literal is outside supported integer range");
            }
            if (value == 0) {
                parsed.formula.push_back(clause);
                clause.clear();
            } else {
                clause.push_back(static_cast<int>(value));
            }
        } while (stream >> token);
    }
    if (!has_header) throw std::runtime_error("missing DIMACS header");
    if (!clause.empty()) throw std::runtime_error("unterminated DIMACS clause");
    if (parsed.formula.size() != declared_clauses) {
        throw std::runtime_error("DIMACS clause count does not match header");
    }
    return parsed;
}

void usage() {
    std::cerr << "Usage: pnp_cpp solve --in FILE [--max-decisions N] [--certificate FILE] [--polarity majority|true] [--algorithm dpll|cdcl]\n"
              << "       pnp_cpp generate --vars N --clauses M --k K --seed S --out FILE\n";
}

} // namespace

int main(int argc, char** argv) {
    try {
        if (argc < 2) { usage(); return 2; }
        const std::string command = argv[1];
        if (command == "solve") {
            std::string input_path, certificate_path, algorithm = "dpll";
            pnp::SolverOptions options;
            for (int i = 2; i < argc; ++i) {
                const std::string key = argv[i];
                if (key == "--in" && i + 1 < argc) input_path = argv[++i];
                else if (key == "--max-decisions" && i + 1 < argc)
                    options.max_decisions = parse_size(argv[++i], "decision budget");
                else if (key == "--algorithm" && i + 1 < argc) {
                    algorithm = argv[++i];
                    if (algorithm != "dpll" && algorithm != "cdcl")
                        throw std::invalid_argument("--algorithm must be dpll or cdcl");
                }
                else if (key == "--polarity" && i + 1 < argc) {
                    const std::string mode = argv[++i];
                    if (mode == "majority") options.majority_polarity = true;
                    else if (mode == "true") options.majority_polarity = false;
                    else throw std::invalid_argument("--polarity must be majority or true");
                }
                else if (key == "--certificate" && i + 1 < argc) {
                    certificate_path = argv[++i];
                    options.produce_certificate = true;
                }
                else throw std::invalid_argument("unknown or incomplete option: " + key);
            }
            if (input_path.empty()) throw std::invalid_argument("--in is required");
            const auto instance = read_dimacs(input_path);
            const auto result = algorithm == "cdcl"
                ? pnp::solve_cdcl(instance.formula, instance.variables, options)
                : pnp::solve_dpll(instance.formula, instance.variables, options);
            if (result.status == pnp::SolveStatus::sat) {
                std::cout << "s SATISFIABLE\nv";
                for (std::size_t variable = 1; variable < result.assignment.size(); ++variable)
                    std::cout << ' ' << (result.assignment[variable] ? static_cast<int>(variable)
                                                                     : -static_cast<int>(variable));
                std::cout << " 0\n";
            } else if (result.status == pnp::SolveStatus::unsat) {
                std::cout << "s UNSATISFIABLE\n";
                if (!certificate_path.empty()) {
                    // Written only for UNSAT; the file is a Phase 6 JSON certificate.
                    std::ofstream out(certificate_path, std::ios::binary);
                    out << pnp::certificate_json(result.certificate) << "\n";
                    if (!out) throw std::runtime_error("cannot write certificate: " + certificate_path);
                    std::cout << "c certificate lines " << result.certificate.size()
                              << " generated " << result.certificate_generated_lines << "\n";
                }
            } else {
                std::cout << "s UNKNOWN\n";
            }
            std::cout << "c decisions " << result.decisions
                      << " propagations " << result.propagations
                      << " conflicts " << result.conflicts
                      << " backtracks " << result.backtracks << "\n";
            return result.status == pnp::SolveStatus::sat ? 10
                 : result.status == pnp::SolveStatus::unsat ? 20 : 0;
        }

        if (command == "generate") {
            if (argc != 12) { usage(); return 2; }
            std::size_t variables = 0, clauses = 0, width = 0, seed = 0;
            std::string output;
            for (int i = 2; i < argc; i += 2) {
                const std::string key = argv[i];
                if (key == "--vars") variables = parse_size(argv[i + 1], "variable count");
                else if (key == "--clauses") clauses = parse_size(argv[i + 1], "clause count");
                else if (key == "--k") width = parse_size(argv[i + 1], "clause width");
                else if (key == "--seed") seed = parse_size(argv[i + 1], "seed");
                else if (key == "--out") output = argv[i + 1];
                else throw std::invalid_argument("unknown option: " + key);
            }
            if (output.empty()) throw std::invalid_argument("--out is required");
            const auto formula = pnp::random_k_sat(variables, clauses, width, seed);
            pnp::write_dimacs(formula, variables, output);
            std::cout << "Generated " << clauses << " clauses over "
                      << variables << " variables: " << output << "\n";
            return 0;
        }
        usage();
        return 2;
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << "\n";
        return 1;
    }
}
