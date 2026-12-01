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
