#pragma once
#include <cstddef>
#include <filesystem>
#include <vector>
namespace pnp {
using Clause = std::vector<int>;
using Formula = std::vector<Clause>;
void write_dimacs(const Formula&, std::size_t, const std::filesystem::path&);
}
