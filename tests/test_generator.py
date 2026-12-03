import pytest
from pnp_lab.generator import random_k_sat, planted_k_sat
from pnp_lab.verifier import verify_assignment

def test_reproducible():
    assert random_k_sat(8, 20, 3, 123) == random_k_sat(8, 20, 3, 123)

def test_clause_shape():
    cs = random_k_sat(10, 50, 3, 7)
    assert len(cs) == 50
    assert all(len(c) == 3 and len({abs(x) for x in c}) == 3 for c in cs)

def test_planted_witness_satisfies_formula():
    cs, witness = planted_k_sat(12, 100, 3, 99)
    assert verify_assignment(cs, witness)

def test_bad_k():
    with pytest.raises(ValueError):
        random_k_sat(2, 5, 3)


def test_pigeonhole_cnf_satisfiable_and_unsatisfiable_cases():
    from pnp_lab.generator import pigeonhole_cnf
    from pnp_lab.solver import solve

    sat_clauses, sat_vars = pigeonhole_cnf(2, 2)
    sat_result = solve(sat_clauses, sat_vars)
    assert sat_result.status == "SAT"
    assert verify_assignment(sat_clauses, sat_result.assignment)

    unsat_clauses, unsat_vars = pigeonhole_cnf(3, 2)
    assert solve(unsat_clauses, unsat_vars).status == "UNSAT"


def test_pigeonhole_cnf_is_deterministic_and_validates_dimensions():
    from pnp_lab.generator import pigeonhole_cnf
    assert pigeonhole_cnf(4, 3) == pigeonhole_cnf(4, 3)
    clauses, n_vars = pigeonhole_cnf(4, 3)
    assert n_vars == 12
    assert all(lit != 0 and abs(lit) <= n_vars for clause in clauses for lit in clause)
    with pytest.raises(ValueError):
        pigeonhole_cnf(0, 2)
    with pytest.raises(ValueError):
        pigeonhole_cnf(2, 0)
