import itertools
import random
import sys
import pytest

from pnp_lab.solver import solve
from pnp_lab.verifier import verify_assignment


def brute_force(clauses, n_vars):
    for values in itertools.product((False, True), repeat=n_vars):
        if verify_assignment(clauses, values):
            return values
    return None


@pytest.mark.parametrize(
    "clauses,n_vars,expected",
    [
        ([], 0, "SAT"),
        ([], 3, "SAT"),
        ([()], 0, "UNSAT"),
        ([(1,), (-1,)], 1, "UNSAT"),
        ([(1, 2), (-1, 2), (1, -2)], 2, "SAT"),
        ([(1, 2), (-1, 2), (1, -2), (-1, -2)], 2, "UNSAT"),
        ([(1,), (2, 3)], 3, "SAT"),
    ],
)
def test_known_formulas(clauses, n_vars, expected):
    result = solve(clauses, n_vars)
    assert result.status == expected
    if expected == "SAT":
        assert result.assignment is not None
        assert verify_assignment(clauses, result.assignment)
    else:
        assert result.assignment is None


def test_exhaustive_two_variable_formulas_match_brute_force():
    candidate_clauses = [
        (1,), (-1,), (2,), (-2,),
        (1, 2), (1, -2), (-1, 2), (-1, -2),
    ]
    for mask in range(1 << len(candidate_clauses)):
        formula = [clause for bit, clause in enumerate(candidate_clauses)
                   if mask & (1 << bit)]
        expected = brute_force(formula, 2)
        result = solve(formula, 2)
        assert result.status == ("SAT" if expected is not None else "UNSAT")
        if result.status == "SAT":
            assert verify_assignment(formula, result.assignment)


def test_decision_limit_returns_unknown_when_search_is_needed():
    result = solve([(1, 2), (-1, 2), (1, -2), (-1, -2)], 2,
                   max_decisions=0)
    assert result.status == "UNKNOWN"
    assert result.assignment is None


def test_decision_limit_allows_propagation_solution():
    clauses = [(1,), (1, 2)]
    result = solve(clauses, 2, max_decisions=0)
    assert result.status == "SAT"
    assert verify_assignment(clauses, result.assignment)


def test_deep_search_does_not_depend_on_python_recursion_limit():
    # Each independent 2-variable component requires one DPLL decision.
    # With 600 components, recursive search exceeds a deliberately low limit.
    clauses = []
    component_count = 600
    for index in range(component_count):
        first = 2 * index + 1
        second = first + 1
        clauses.extend(((first, second), (-first, second), (first, -second)))

    previous_limit = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(100)
        result = solve(clauses, component_count * 2)
    finally:
        sys.setrecursionlimit(previous_limit)

    assert result.status == "SAT"
    assert result.decisions == component_count
    assert verify_assignment(clauses, result.assignment)


@pytest.mark.parametrize("clauses,n_vars", [([(0,)], 1), ([(2,)], 1), ([(-2,)], 1)])
def test_rejects_invalid_literals(clauses, n_vars):
    with pytest.raises(ValueError):
        solve(clauses, n_vars)


def test_rejects_invalid_decision_limit():
    with pytest.raises(ValueError):
        solve([], 0, max_decisions=-1)


def test_seeded_random_formulas_match_brute_force():
    rng = random.Random(20261201)
    for _ in range(500):
        n_vars = rng.randint(0, 4)
        if n_vars == 0:
            clauses = [[]] if rng.random() < 0.2 else []
        else:
            clauses = []
            for _ in range(rng.randint(0, 12)):
                width = rng.randint(0, min(5, n_vars * 2))
                clauses.append([
                    rng.choice((-1, 1)) * rng.randint(1, n_vars)
                    for _ in range(width)
                ])
        expected = brute_force(clauses, n_vars)
        result = solve(clauses, n_vars)
        assert result.status == ("SAT" if expected is not None else "UNSAT")
        if result.status == "SAT":
            assert len(result.assignment) == n_vars
            assert verify_assignment(clauses, result.assignment)


@pytest.mark.parametrize(
    "clauses,n_vars,max_decisions",
    [
        ([], True, None),
        ([(1.5,)], 1, None),
        ([("1",)], 1, None),
        ([], 0, True),
    ],
)
def test_rejects_non_integer_inputs(clauses, n_vars, max_decisions):
    with pytest.raises(ValueError):
        solve(clauses, n_vars, max_decisions)
