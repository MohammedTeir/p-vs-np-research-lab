from pathlib import Path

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
                if len(parts) != 4 or parts[1] != "cnf" or n_vars is not None:
                    raise ValueError(f"invalid DIMACS header: {line}")
                n_vars, n_clauses = int(parts[2]), int(parts[3])
                if n_vars < 0 or n_clauses < 0:
                    raise ValueError("negative DIMACS header count")
                continue
            if n_vars is None:
                raise ValueError("header must precede clauses")
            for token in line.split():
                lit = int(token)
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
