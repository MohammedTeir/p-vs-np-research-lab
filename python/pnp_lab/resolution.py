"""Independent checker for propositional resolution refutation certificates.

Certificate line indices are zero-based. An input step has the shape
{"kind": "input", "clause": INPUT_INDEX}. A resolution step has the shape
{"kind": "resolve", "left": EARLIER_LINE, "right": EARLIER_LINE, "pivot": VAR}.

The checker validates a supplied derivation; it does not search for one.
"""
from collections.abc import Mapping, Sequence


def _normalize_clause(clause, n_vars: int) -> frozenset[int]:
    try:
        literals = tuple(clause)
    except TypeError as exc:
        raise ValueError("each clause must be an iterable of integer literals") from exc

    normalized = set()
    for literal in literals:
        if isinstance(literal, bool) or not isinstance(literal, int):
            raise ValueError("literals must be integers, not booleans")
        if literal == 0 or abs(literal) > n_vars:
            raise ValueError(f"literal outside declared variable range: {literal}")
        normalized.add(literal)
    return frozenset(normalized)


def _require_index(value, *, current_line: int, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    if value < 0 or value >= current_line:
        raise ValueError(f"{field} must reference a strictly earlier certificate line")
    return value


def _resolve(left: frozenset[int], right: frozenset[int], pivot: int) -> frozenset[int]:
    positive, negative = pivot, -pivot
    if positive in left and negative in right:
        return frozenset((left - {positive}) | (right - {negative}))
    if negative in left and positive in right:
        return frozenset((left - {negative}) | (right - {positive}))
    raise ValueError("parent clauses do not contain complementary literals for the pivot")


def verify_resolution_refutation(clauses, n_vars: int, proof: Sequence[Mapping]) -> bool:
    """Return True iff *proof* is a valid resolution refutation of *clauses*.

    Raises ValueError for malformed formulas, malformed certificates, invalid
    inferences, or certificates whose final line is not the empty clause.
    Duplicate literals are normalized away. Tautological clauses are retained.
    """
    if isinstance(n_vars, bool) or not isinstance(n_vars, int) or n_vars < 0:
        raise ValueError("n_vars must be a non-negative integer")

    try:
        formula = tuple(_normalize_clause(clause, n_vars) for clause in clauses)
    except TypeError as exc:
        raise ValueError("clauses must be an iterable of clauses") from exc

    if not isinstance(proof, Sequence) or isinstance(proof, (str, bytes, bytearray)):
        raise ValueError("proof must be an ordered sequence of steps")
    if not proof:
        raise ValueError("proof must contain a final empty-clause line")

    derived: list[frozenset[int]] = []
    for line_number, step in enumerate(proof):
        if not isinstance(step, Mapping):
            raise ValueError(f"certificate line {line_number} must be an object")

        kind = step.get("kind")
        if kind == "input":
            if set(step) != {"kind", "clause"}:
                raise ValueError(f"input line {line_number} has unexpected or missing fields")
            clause_index = step["clause"]
            if isinstance(clause_index, bool) or not isinstance(clause_index, int):
                raise ValueError(f"input clause index on line {line_number} must be an integer")
            if clause_index < 0 or clause_index >= len(formula):
                raise ValueError(f"input clause index out of range on line {line_number}")
            derived.append(formula[clause_index])
        elif kind == "resolve":
            if set(step) != {"kind", "left", "right", "pivot"}:
                raise ValueError(f"resolution line {line_number} has unexpected or missing fields")
            left_index = _require_index(
                step["left"], current_line=line_number, field="left parent"
            )
            right_index = _require_index(
                step["right"], current_line=line_number, field="right parent"
            )
            pivot = step["pivot"]
            if isinstance(pivot, bool) or not isinstance(pivot, int):
                raise ValueError(f"pivot on line {line_number} must be an integer")
            if pivot <= 0 or pivot > n_vars:
                raise ValueError(f"pivot outside declared variable range on line {line_number}")
            derived.append(_resolve(derived[left_index], derived[right_index], pivot))
        else:
            raise ValueError(f"unknown certificate step kind on line {line_number}")

    if derived[-1]:
        raise ValueError("final certificate line is not the empty clause")
    return True
