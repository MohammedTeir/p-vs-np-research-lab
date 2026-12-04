def verify_assignment(clauses, assignment, n_vars=None):
    """Check a complete Boolean assignment against a CNF formula.

    ``assignment[i]`` is the value of variable ``i + 1``. If *n_vars* is given, the
    assignment must contain exactly *n_vars* booleans and every literal must lie in
    1..n_vars; otherwise ValueError is raised (audit finding A-15). Without *n_vars*
    the legacy behaviour is kept: a literal outside the assignment counts as false,
    which can only cause a rejection, never a false acceptance.
    """
    if n_vars is not None:
        if isinstance(n_vars, bool) or not isinstance(n_vars, int) or n_vars < 0:
            raise ValueError("n_vars must be a non-negative integer")
        if len(assignment) != n_vars:
            raise ValueError(f"assignment has {len(assignment)} values, expected {n_vars}")
        if any(not isinstance(v, bool) for v in assignment):
            raise ValueError("assignment values must be booleans")
        for clause in clauses:
            for lit in clause:
                if isinstance(lit, bool) or not isinstance(lit, int) or lit == 0 or abs(lit) > n_vars:
                    raise ValueError(f"literal outside declared variable range: {lit!r}")
    for clause in clauses:
        if not any(
            1 <= abs(lit) <= len(assignment) and
            (assignment[abs(lit)-1] if lit > 0 else not assignment[abs(lit)-1])
            for lit in clause
        ):
            return False
    return True

def parse_signed_assignment(text: str, n_vars: int):
    values = [None] * n_vars
    for token in text.replace(",", " ").split():
        lit = int(token)
        if lit == 0 or abs(lit) > n_vars:
            raise ValueError(f"invalid assignment literal: {lit}")
        idx, value = abs(lit) - 1, lit > 0
        if values[idx] is not None and values[idx] != value:
            raise ValueError(f"conflicting values for variable {idx + 1}")
        values[idx] = value
    if any(v is None for v in values):
        raise ValueError("assignment must specify every variable")
    return tuple(values)
