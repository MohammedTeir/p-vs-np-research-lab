#include "pnp/cnf.hpp"
#include "pnp/generator.hpp"
#include <charconv>
#include <iostream>
#include <stdexcept>
#include <string>

static std::size_t number(const char* s) {
    std::size_t value{};
    std::string text{s};
    auto [ptr, ec] = std::from_chars(text.data(), text.data()+text.size(), value);
    if (ec != std::errc{} || ptr != text.data()+text.size())
        throw std::invalid_argument("invalid non-negative integer: " + text);
    return value;
}
int main(int argc, char** argv) {
    try {
        if (argc != 12 || std::string(argv[1]) != "generate") {
            std::cerr << "Usage: pnp_cpp generate --vars N --clauses M --k K --seed S --out FILE\n";
            return 2;
        }
        std::size_t n=0, m=0, k=0, seed=0;
        std::string out;
        for (int i=2; i<argc; i+=2) {
            std::string key=argv[i];
            if (key=="--vars") n=number(argv[i+1]);
            else if (key=="--clauses") m=number(argv[i+1]);
            else if (key=="--k") k=number(argv[i+1]);
            else if (key=="--seed") seed=number(argv[i+1]);
            else if (key=="--out") out=argv[i+1];
            else throw std::invalid_argument("unknown option: "+key);
        }
        if (out.empty()) throw std::invalid_argument("--out is required");
        auto formula=pnp::random_k_sat(n,m,k,seed);
        pnp::write_dimacs(formula,n,out);
        std::cout << "Generated " << m << " clauses over " << n << " variables: " << out << "\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << "\n";
        return 1;
    }
}
