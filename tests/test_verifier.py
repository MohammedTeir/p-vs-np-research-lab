import pytest
from pnp_lab.verifier import verify_assignment, parse_signed_assignment

def test_verifier():
    assert verify_assignment([(1, -2), (-1, 3)], (True, False, True))
    assert not verify_assignment([(1, -2), (-1, 3)], (False, True, False))

def test_parser():
    assert parse_signed_assignment("1,-2,3", 3) == (True, False, True)

def test_requires_complete_assignment():
    with pytest.raises(ValueError):
        parse_signed_assignment("1,-2", 3)


def test_short_assignment_rejected_when_n_vars_given():
    # A-15: without n_vars a short assignment is evaluated with missing variables false.
    assert verify_assignment([(1,), (-3, 1)], (True,))
    with pytest.raises(ValueError):
        verify_assignment([(1,), (-3, 1)], (True,), n_vars=3)


def test_n_vars_rejects_bad_values_and_literals():
    with pytest.raises(ValueError):
        verify_assignment([(1,)], (1,), n_vars=1)
    with pytest.raises(ValueError):
        verify_assignment([(2,)], (True,), n_vars=1)
    with pytest.raises(ValueError):
        verify_assignment([(0,)], (True,), n_vars=1)
    assert verify_assignment([(1, -2), (-1, 3)], (True, False, True), n_vars=3)
    assert not verify_assignment([(1, -2), (-1, 3)], (False, True, False), n_vars=3)
