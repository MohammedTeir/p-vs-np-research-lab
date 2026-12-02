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

def pigeonhole_cnf(pigeons: int, holes: int | None = None):
    """Encode pigeonhole assignment as CNF; variables x[p,h] mean pigeon p uses hole h.

    The formula is satisfiable exactly when pigeons <= holes. Variable IDs are
    deterministic and one-based. This structured family is separate from
    random/planted k-SAT and is not parameterized by a clause/variable ratio.
    """
    if isinstance(pigeons, bool) or not isinstance(pigeons, int) or pigeons < 1:
        raise ValueError("pigeons must be a positive integer")
    if holes is None:
        holes = pigeons - 1
    if isinstance(holes, bool) or not isinstance(holes, int) or holes < 1:
        raise ValueError("holes must be a positive integer")
    def var(pigeon, hole):
        return pigeon * holes + hole + 1

    clauses = []
    # Every pigeon occupies at least one hole.
    for p in range(pigeons):
        clauses.append(tuple(var(p, h) for h in range(holes)))
    # A pigeon cannot occupy two different holes.
    for p in range(pigeons):
        for h1 in range(holes):
            for h2 in range(h1 + 1, holes):
                clauses.append((-var(p, h1), -var(p, h2)))
    # A hole cannot contain two different pigeons.
    for h in range(holes):
        for p1 in range(pigeons):
            for p2 in range(p1 + 1, pigeons):
                clauses.append((-var(p1, h), -var(p2, h)))
    return clauses, pigeons * holes
