"""A small, deterministic DPLL SAT solver for DIMACS-style CNF formulas."""
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class SolveResult:
    status: str
    assignment: Optional[tuple[bool, ...]]
    decisions: int
    propagations: int


def _validate_formula(clauses, n_vars: int):
    if isinstance(n_vars, bool) or not isinstance(n_vars, int) or n_vars < 0:
        raise ValueError("n_vars must be a non-negative integer")
    normalized = []
    for clause in clauses:
        row_values = tuple(clause)
        if any(isinstance(lit, bool) or not isinstance(lit, int) for lit in row_values):
            raise ValueError("literals must be integers")
        row = row_values
        if any(lit == 0 or abs(lit) > n_vars for lit in row):
            raise ValueError("literal outside declared variable range")
        normalized.append(row)
    return tuple(normalized)


def _propagate(clauses, assignment, stats):
    assignment = dict(assignment)
    while True:
        changed = False
        unresolved = []
        for clause in clauses:
            satisfied = False
            unassigned = []
            for lit in clause:
                value = assignment.get(abs(lit))
                if value is None:
                    unassigned.append(lit)
                elif value == (lit > 0):
                    satisfied = True
                    break
            if satisfied:
                continue
            if not unassigned:
                return None
            unresolved.append(unassigned)
            if len(unassigned) == 1:
                lit = unassigned[0]
                var, value = abs(lit), lit > 0
                previous = assignment.get(var)
                if previous is not None and previous != value:
                    return None
                if previous is None:
                    assignment[var] = value
                    stats["propagations"] += 1
                    changed = True
                    break
        if changed:
            continue

        polarities = {}
        for clause in unresolved:
            for lit in clause:
                var, sign = abs(lit), lit > 0
                if var not in polarities:
                    polarities[var] = sign
                elif polarities[var] != sign:
                    polarities[var] = None
        pure = [(var, sign) for var, sign in polarities.items()
                if sign is not None and var not in assignment]
        if pure:
            for var, sign in pure:
                assignment[var] = sign
                stats["propagations"] += 1
            continue
        return assignment


def solve(clauses, n_vars: int, max_decisions: Optional[int] = None) -> SolveResult:
    """Return SAT, UNSAT, or UNKNOWN. The budget counts decision nodes.

    Search uses an explicit DFS stack rather than Python recursion, so search
    depth is not constrained by the interpreter's recursion limit.
    """
    formula = _validate_formula(clauses, n_vars)
    if max_decisions is not None:
        if isinstance(max_decisions, bool) or not isinstance(max_decisions, int) or max_decisions < 0:
            raise ValueError("max_decisions must be a non-negative integer or None")

    stats = {"decisions": 0, "propagations": 0}
    # Push False first so the LIFO stack preserves the historical True-first
    # deterministic branch order.
    pending = [{}]

    while pending:
        current = _propagate(formula, pending.pop(), stats)
        if current is None:
            continue

        unresolved = [
            clause for clause in formula
            if not any(abs(lit) in current and current[abs(lit)] == (lit > 0)
                       for lit in clause)
        ]
        if not unresolved:
            complete = tuple(current.get(var, False) for var in range(1, n_vars + 1))
            return SolveResult("SAT", complete, stats["decisions"], stats["propagations"])

        if max_decisions is not None and stats["decisions"] >= max_decisions:
            return SolveResult("UNKNOWN", None, stats["decisions"], stats["propagations"])

        frequencies = {}
        for clause in unresolved:
            for lit in clause:
                var = abs(lit)
                if var not in current:
                    frequencies[var] = frequencies.get(var, 0) + 1
        if not frequencies:
            continue

        variable = min(frequencies, key=lambda var: (-frequencies[var], var))
        stats["decisions"] += 1
        false_branch = dict(current)
        false_branch[variable] = False
        true_branch = dict(current)
        true_branch[variable] = True
        pending.append(false_branch)
        pending.append(true_branch)

    return SolveResult("UNSAT", None, stats["decisions"], stats["propagations"])
