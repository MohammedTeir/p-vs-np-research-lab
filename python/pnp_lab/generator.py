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


def balanced_planted_3_sat(n_vars: int, n_clauses: int, seed: int = 0, q: float = 0.5):
    """Planted 3-CNF whose literals are unbiased with respect to the witness.

    Draw a uniform clause (3 distinct variables, uniform signs). Let j be the
    number of its literals that agree with the planted witness. Accept with
    probability p_j, where p_0 = 0, p_1 = 1, p_2 = q, p_3 = 1 - q; otherwise
    redraw.

    Proven (Phase 8 protocol, Proposition B): each literal agrees with the
    witness with probability exactly 1/2 for every q in [0, 1], and the
    accepted variable triple is uniform. The naive single-flip generator
    ``planted_k_sat`` has agreement 13/24 for k = 3 (audit A-07). The idea of
    removing the witness-polarity signal follows Barthel et al., Phys. Rev.
    Lett. 88, 188701 (2002); this exact rejection scheme is the project's own
    and makes no claim of equivalence with their generators.
    """
    if isinstance(n_vars, bool) or not isinstance(n_vars, int) or n_vars < 3:
        raise ValueError("balanced planted 3-SAT requires n_vars >= 3")
    if isinstance(n_clauses, bool) or not isinstance(n_clauses, int) or n_clauses < 0:
        raise ValueError("n_clauses must be a non-negative integer")
    if not 0.0 <= q <= 1.0:
        raise ValueError("q must lie in [0, 1]")
    rng = random.Random(seed)
    witness = tuple(bool(rng.getrandbits(1)) for _ in range(n_vars))
    accept = (0.0, 1.0, q, 1.0 - q)
    clauses = []
    while len(clauses) < n_clauses:
        variables = rng.sample(range(1, n_vars + 1), 3)
        clause = tuple(v if rng.getrandbits(1) else -v for v in variables)
        agree = sum((lit > 0) == witness[abs(lit) - 1] for lit in clause)
        if rng.random() < accept[agree]:
            clauses.append(clause)
    return clauses, witness


FAMILIES = ("random", "planted", "planted-balanced")


def generate_family(family: str, n_vars: int, n_clauses: int, k: int, seed: int):
    """Single dispatch point used by every experiment, analysis and certification path."""
    if family == "random":
        return random_k_sat(n_vars, n_clauses, k, seed)
    if family == "planted":
        return planted_k_sat(n_vars, n_clauses, k, seed)[0]
    if family == "planted-balanced":
        if k != 3:
            raise ValueError("planted-balanced is defined for k = 3 only")
        return balanced_planted_3_sat(n_vars, n_clauses, seed)[0]
    raise ValueError(f"unsupported formula family: {family}")
