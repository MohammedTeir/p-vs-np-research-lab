import itertools

import pytest

from pnp_lab.resolution import verify_resolution_refutation


def test_accepts_resolution_of_complementary_unit_clauses():
    clauses = [(1,), (-1,)]
    proof = [
        {"kind": "input", "clause": 0},
        {"kind": "input", "clause": 1},
        {"kind": "resolve", "left": 0, "right": 1, "pivot": 1},
    ]
    assert verify_resolution_refutation(clauses, 1, proof)


def test_accepts_symmetric_pivot_orientation():
    clauses = [(-1,), (1,)]
    proof = [
        {"kind": "input", "clause": 0},
        {"kind": "input", "clause": 1},
        {"kind": "resolve", "left": 0, "right": 1, "pivot": 1},
    ]
    assert verify_resolution_refutation(clauses, 1, proof)


def test_accepts_input_empty_clause_as_refutation():
    assert verify_resolution_refutation([()], 0, [{"kind": "input", "clause": 0}])


def test_duplicate_literals_are_normalized():
    clauses = [(1, 1), (-1, -1)]
    proof = [
        {"kind": "input", "clause": 0},
        {"kind": "input", "clause": 1},
        {"kind": "resolve", "left": 0, "right": 1, "pivot": 1},
    ]
    assert verify_resolution_refutation(clauses, 1, proof)


@pytest.mark.parametrize(
    "clauses,n_vars,step",
    [
        ([(1,), (2,)], 2, {"kind": "resolve", "left": 0, "right": 1, "pivot": 1}),
        ([(1,), (1,)], 1, {"kind": "resolve", "left": 0, "right": 1, "pivot": 1}),
        ([(1,), (-1,)], 1, {"kind": "resolve", "left": 0, "right": 1, "pivot": 2}),
        ([(1,), (-1,)], 1, {"kind": "resolve", "left": 0, "right": 1, "pivot": 0}),
        ([(1,), (-1,)], 1, {"kind": "resolve", "left": 0, "right": 1, "pivot": True}),
        ([(1,), (-1,)], 1, {"kind": "resolve", "left": -1, "right": 1, "pivot": 1}),
        ([(1,), (-1,)], 1, {"kind": "resolve", "left": 2, "right": 1, "pivot": 1}),
    ],
)
def test_rejects_invalid_resolution_steps(clauses, n_vars, step):
    proof = [
        {"kind": "input", "clause": 0},
        {"kind": "input", "clause": 1},
        step,
    ]
    with pytest.raises(ValueError):
        verify_resolution_refutation(clauses, n_vars, proof)



def test_tautological_parent_is_retained_and_resolution_remains_sound():
    # Resolve (x1 or not-x1 or x2) with (not-x2), producing the
    # tautology (x1 or not-x1). An independent x3 / not-x3 pair
    # then supplies the final empty clause.
    clauses = [(1, -1, 2), (-2,), (3,), (-3,)]
    proof = [
        {"kind": "input", "clause": 0},
        {"kind": "input", "clause": 1},
        {"kind": "resolve", "left": 0, "right": 1, "pivot": 2},
        {"kind": "input", "clause": 2},
        {"kind": "input", "clause": 3},
        {"kind": "resolve", "left": 3, "right": 4, "pivot": 3},
    ]
    assert verify_resolution_refutation(clauses, 3, proof)

def test_rejects_out_of_range_input_clause_reference():
    with pytest.raises(ValueError, match="out of range"):
        verify_resolution_refutation([(1,)], 1, [{"kind": "input", "clause": 1}])


def test_rejects_non_empty_final_clause():
    with pytest.raises(ValueError, match="final"):
        verify_resolution_refutation([(1,)], 1, [{"kind": "input", "clause": 0}])


def test_rejects_unknown_or_extra_step_fields():
    with pytest.raises(ValueError, match="unknown"):
        verify_resolution_refutation([(1,)], 1, [{"kind": "guess", "clause": 0}])
    with pytest.raises(ValueError, match="fields"):
        verify_resolution_refutation(
            [(1,)], 1, [{"kind": "input", "clause": 0, "extra": 1}]
        )


@pytest.mark.parametrize(
    "clauses,n_vars",
    [
        ([(0,)], 1),
        ([(2,)], 1),
        ([(True,)], 1),
        ([(1.0,)], 1),
        ([(1,)], True),
        ([(1,)], -1),
    ],
)
def test_rejects_invalid_formula_literals_and_variable_counts(clauses, n_vars):
    with pytest.raises(ValueError):
        verify_resolution_refutation(clauses, n_vars, [{"kind": "input", "clause": 0}])


def _is_unsatisfiable(clauses, n_vars):
    for values in itertools.product((False, True), repeat=n_vars):
        if all(
            any(values[abs(lit) - 1] == (lit > 0) for lit in clause)
            for clause in clauses
        ):
            return False
    return True


def _build_small_resolution_refutation(clauses, n_vars):
    """Build a closure proof for tiny formulas; test helper, not production search."""
    proof = [{"kind": "input", "clause": i} for i in range(len(clauses))]
    known = {}
    derived = []
    for i, clause in enumerate(clauses):
        normalized = frozenset(clause)
        if normalized not in known:
            known[normalized] = i
            derived.append(normalized)

    if frozenset() in known:
        return proof[: known[frozenset()] + 1]

    cursor = 0
    while cursor < len(derived):
        left = derived[cursor]
        left_index = known[left]
        for right in tuple(derived):
            right_index = known[right]
            for pivot in range(1, n_vars + 1):
                if pivot in left and -pivot in right:
                    resolvent = frozenset((left - {pivot}) | (right - {-pivot}))
                elif -pivot in left and pivot in right:
                    resolvent = frozenset((left - {-pivot}) | (right - {pivot}))
                else:
                    continue
                if resolvent in known:
                    continue
                line_index = len(proof)
                known[resolvent] = line_index
                derived.append(resolvent)
                proof.append(
                    {
                        "kind": "resolve",
                        "left": left_index,
                        "right": right_index,
                        "pivot": pivot,
                    }
                )
                if not resolvent:
                    return proof
        cursor += 1
    return None


def test_bounded_exhaustive_two_variable_cnf_semantics():
    # Each variable is absent, positive, or negative: all 3^2 non-tautological clauses.
    possible_clauses = [
        tuple((i + 1) * sign for i, sign in enumerate(signs) if sign)
        for signs in itertools.product((0, 1, -1), repeat=2)
    ]
    for selected in itertools.product((False, True), repeat=len(possible_clauses)):
        formula = [clause for clause, include in zip(possible_clauses, selected) if include]
        if not _is_unsatisfiable(formula, 2):
            continue
        proof = _build_small_resolution_refutation(formula, 2)
        assert proof is not None
        assert verify_resolution_refutation(formula, 2, proof)
