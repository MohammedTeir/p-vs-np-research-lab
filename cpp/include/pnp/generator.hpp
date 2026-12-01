#pragma once
#include "pnp/cnf.hpp"
#include <cstddef>
#include <cstdint>
namespace pnp {
Formula random_k_sat(std::size_t, std::size_t, std::size_t, std::uint64_t);
}
