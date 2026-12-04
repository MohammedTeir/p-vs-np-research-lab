#include "pnp/cnf.hpp"
#include <cstdint>
#include <fstream>
#include <stdexcept>
namespace pnp {
void write_dimacs(const Formula& formula, std::size_t n_vars,
                  const std::filesystem::path& path) {
    for (const auto& clause : formula)
        for (int lit : clause)
            // Widen before negating: -INT_MIN is undefined behaviour (audit A-09).
            if (lit == 0 || static_cast<std::uint64_t>(
                    lit < 0 ? -static_cast<std::int64_t>(lit) : lit) > n_vars)
                throw std::invalid_argument("literal outside declared variable range");
    if (!path.parent_path().empty())
        std::filesystem::create_directories(path.parent_path());
    std::ofstream out(path);
    if (!out) throw std::runtime_error("cannot open output file");
    out << "p cnf " << n_vars << " " << formula.size() << "\n";
    for (const auto& clause : formula) {
        for (int lit : clause) out << lit << " ";
        out << "0\n";
    }
    if (!out) throw std::runtime_error("failed while writing DIMACS");
}
}
