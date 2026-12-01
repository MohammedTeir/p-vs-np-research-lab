import random

def random_k_sat(n_vars: int, n_clauses: int, k: int = 3, seed: int = 0):
    """Generate random k-CNF clauses with distinct variables in each clause."""
    if n_vars < 1 or n_clauses < 0 or not 1 <= k <= n_vars:
        raise ValueError("require n_vars >= 1, n_clauses >= 0, and 1 <= k <= n_vars")
    rng = random.Random(seed)
    result = []
    for _ in range(n_clauses):
        variables = rng.sample(range(1, n_vars + 1), k)
        result.append(tuple(v if rng.getrandbits(1) else -v for v in variables))
    return result

def planted_k_sat(n_vars: int, n_clauses: int, k: int = 3, seed: int = 0):
    """Generate k-CNF clauses satisfied by a known planted assignment."""
    if n_vars < 1 or n_clauses < 0 or not 1 <= k <= n_vars:
        raise ValueError("require n_vars >= 1, n_clauses >= 0, and 1 <= k <= n_vars")
    rng = random.Random(seed)
    witness = tuple(bool(rng.getrandbits(1)) for _ in range(n_vars))
    clauses = []
    for _ in range(n_clauses):
        variables = rng.sample(range(1, n_vars + 1), k)
        clause = []
        for v in variables:
            positive = bool(rng.getrandbits(1))
            clause.append(v if positive else -v)
        if not any((lit > 0) == witness[abs(lit) - 1] for lit in clause):
            j = rng.randrange(k)
            v = abs(clause[j])
            clause[j] = v if witness[v - 1] else -v
        clauses.append(tuple(clause))
    return clauses, witness
