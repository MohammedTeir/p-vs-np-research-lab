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
