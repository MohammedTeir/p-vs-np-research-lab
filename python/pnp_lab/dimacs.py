import re
from pathlib import Path

# DIMACS integers are plain ASCII decimal tokens. Python's int() additionally
# accepts forms such as "1_0" and "+1", which the C++ reader rejects; using an
# explicit grammar keeps both readers in agreement (audit finding A-03).
_LITERAL = re.compile(r"-?[0-9]+")
_COUNT = re.compile(r"[0-9]+")


def _parse_int(token: str, pattern, what: str) -> int:
    if not pattern.fullmatch(token):
        raise ValueError(f"invalid DIMACS {what}: {token!r}")
    return int(token)

def write_dimacs(clauses, n_vars: int, path):
    clauses = [tuple(int(x) for x in c) for c in clauses]
    if n_vars < 0:
        raise ValueError("n_vars must be non-negative")
    if any(x == 0 or abs(x) > n_vars for c in clauses for x in c):
        raise ValueError("literal outside declared variable range")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="ascii", newline="\n") as f:
        f.write(f"p cnf {n_vars} {len(clauses)}\n")
        for clause in clauses:
            f.write((" ".join(map(str, clause)) + " " if clause else "") + "0\n")

def read_dimacs(path):
    n_vars = n_clauses = None
    clauses, pending = [], []
    with Path(path).open("r", encoding="ascii") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("c"):
                continue
            if line.startswith("p"):
                parts = line.split()
                if len(parts) != 4 or parts[0] != "p" or parts[1] != "cnf" or n_vars is not None:
                    raise ValueError(f"invalid DIMACS header: {line}")
                if not (_COUNT.fullmatch(parts[2]) and _COUNT.fullmatch(parts[3])):
                    raise ValueError(f"invalid DIMACS header: {line}")
                n_vars, n_clauses = int(parts[2]), int(parts[3])
                continue
            if n_vars is None:
                raise ValueError("header must precede clauses")
            for token in line.split():
                lit = _parse_int(token, _LITERAL, "literal")
                if lit == 0:
                    if any(abs(x) > n_vars for x in pending):
                        raise ValueError("literal exceeds declared variable count")
                    clauses.append(tuple(pending))
                    pending.clear()
                else:
                    pending.append(lit)
    if n_vars is None:
        raise ValueError("missing DIMACS header")
    if pending:
        raise ValueError("unterminated clause: missing 0")
    if len(clauses) != n_clauses:
        raise ValueError(f"header declares {n_clauses} clauses, found {len(clauses)}")
    return n_vars, clauses
