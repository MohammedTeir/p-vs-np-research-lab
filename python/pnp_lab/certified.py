"""Proof-producing DPLL: UNSAT answers carry tree-like resolution refutations.

This module re-executes exactly the search of :func:`pnp_lab.solver.solve`
(same propagation order, same pure-literal rule, same branching heuristic,
True-branch first, same decision budget) while recording the reason for every
implied literal. When the search proves UNSAT, the search tree is converted
into a resolution refutation in the Phase 6 certificate grammar. The result
is meant to be checked by the *independent*
:func:`pnp_lab.resolution.verify_resolution_refutation`; nothing here is trusted.

Construction (proved in ``docs/experiments/phase-7-construction-proof.md``):
every closed search node yields a clause D, built only by resolution, that
is falsified by the node's *incoming* assignment. A conflict gives the
falsified input clause. Unwinding a unit-propagated literal l with reason R
resolves D with R on var(l) whenever -l is in D. A pure literal p never
occurs negatively in D (Lemma P), so it needs no step. At a decision on x,
the two child clauses are resolved on x, or the child clause that does not
mention the decision literal's complement is used unchanged. At the root
the incoming assignment is empty, so D is the empty clause.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .solver import _validate_formula

_PURE = "pure"


@dataclass(frozen=True)
class CertifiedResult:
    status: str
    assignment: Optional[tuple[bool, ...]]
    decisions: int
    propagations: int
    proof: Optional[list[dict]]
    proof_stats: Optional[dict] = None


class _Proof:
    """Append-only certificate lines plus the clause each line denotes."""

    def __init__(self, formula):
        self.formula = formula
        self.steps: list[dict] = []
        self.clauses: list[frozenset[int]] = []
        self.parents: list[tuple[int, ...]] = []
        self._input_line: dict[int, int] = {}

    def input(self, index: int) -> int:
        line = self._input_line.get(index)
        if line is None:
            line = len(self.steps)
            self._input_line[index] = line
            self.steps.append({"kind": "input", "clause": index})
            self.clauses.append(frozenset(self.formula[index]))
            self.parents.append(())
        return line

    def resolve(self, left: int, right: int, pivot: int) -> int:
        a, b = self.clauses[left], self.clauses[right]
        if pivot in a and -pivot in b:
            clause = (a - {pivot}) | (b - {-pivot})
        elif -pivot in a and pivot in b:
            clause = (a - {-pivot}) | (b - {pivot})
        else:  # pragma: no cover - would indicate a construction bug
            raise AssertionError("construction produced an illegal resolution step")
        self.steps.append({"kind": "resolve", "left": left, "right": right, "pivot": pivot})
        self.clauses.append(clause)
        self.parents.append((left, right))
        return len(self.steps) - 1

    def extract(self, final: int) -> list[dict]:
        """Keep only lines the final line depends on; renumber in order."""
        needed = {final}
        for line in range(final, -1, -1):
            if line in needed:
                needed.update(self.parents[line])
        order = sorted(needed)
        renumber = {old: new for new, old in enumerate(order)}
        out = []
        for old in order:
            step = dict(self.steps[old])
            if step["kind"] == "resolve":
                step["left"] = renumber[step["left"]]
                step["right"] = renumber[step["right"]]
            out.append(step)
        return out


def _propagate(clauses, assignment, stats):
    """Mirror of solver._propagate that also returns a reason trail.

    Returns (assignment, trail, conflict_index). The trail lists
    (literal, reason) with reason a clause index or _PURE.
    """
    assignment = dict(assignment)
    trail = []
    while True:
        changed = False
        unresolved = []
        for index, clause in enumerate(clauses):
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
                return assignment, trail, index
            unresolved.append(unassigned)
            if len(unassigned) == 1:
                lit = unassigned[0]
                assignment[abs(lit)] = lit > 0
                trail.append((lit, index))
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
                trail.append((var if sign else -var, _PURE))
                stats["propagations"] += 1
            continue
        return assignment, trail, None


@dataclass
class _Node:
    base: dict
    state: str = "new"
    assignment: dict = field(default_factory=dict)
    trail: list = field(default_factory=list)
    variable: int = 0
    true_line: Optional[int] = None


def _unwind(proof: _Proof, line: int, trail) -> int:
    for lit, reason in reversed(trail):
        if reason == _PURE:
            if -lit in proof.clauses[line]:  # pragma: no cover - Lemma P
                raise AssertionError("pure-literal lemma violated")
            continue
        if -lit in proof.clauses[line]:
            line = proof.resolve(line, proof.input(reason), abs(lit))
    return line


def solve_with_certificate(clauses, n_vars: int, max_decisions: Optional[int] = None
                           ) -> CertifiedResult:
    """Run the Phase 2 DPLL search; attach a refutation when it proves UNSAT."""
    formula = _validate_formula(clauses, n_vars)
    if max_decisions is not None:
        if isinstance(max_decisions, bool) or not isinstance(max_decisions, int) or max_decisions < 0:
            raise ValueError("max_decisions must be a non-negative integer or None")

    stats = {"decisions": 0, "propagations": 0}
    proof = _Proof(formula)
    stack = [_Node(base={})]
    delivered: Optional[int] = None  # line returned by the most recently closed child

    while stack:
        node = stack[-1]
        if node.state == "new":
            node.assignment, node.trail, conflict = _propagate(formula, node.base, stats)
            if conflict is not None:
                delivered = _unwind(proof, proof.input(conflict), node.trail)
                stack.pop()
                continue
            current = node.assignment
            unresolved = [c for c in formula
                          if not any(abs(l) in current and current[abs(l)] == (l > 0) for l in c)]
            if not unresolved:
                complete = tuple(current.get(v, False) for v in range(1, n_vars + 1))
                return CertifiedResult("SAT", complete, stats["decisions"],
                                       stats["propagations"], None)
            if max_decisions is not None and stats["decisions"] >= max_decisions:
                return CertifiedResult("UNKNOWN", None, stats["decisions"],
                                       stats["propagations"], None)
            frequencies = {}
            for c in unresolved:
                for lit in c:
                    if abs(lit) not in current:
                        frequencies[abs(lit)] = frequencies.get(abs(lit), 0) + 1
            if not frequencies:  # pragma: no cover - unreachable after propagation
                raise AssertionError("unresolved clause without unassigned variables")
            node.variable = min(frequencies, key=lambda v: (-frequencies[v], v))
            stats["decisions"] += 1
            node.state = "true"
            stack.append(_Node(base={**current, node.variable: True}))
        elif node.state == "true":
            node.true_line = delivered
            node.state = "false"
            stack.append(_Node(base={**node.assignment, node.variable: False}))
        else:  # both children closed
            x = node.variable
            d_true, d_false = node.true_line, delivered
            if -x in proof.clauses[d_true] and x in proof.clauses[d_false]:
                line = proof.resolve(d_true, d_false, x)
            elif -x not in proof.clauses[d_true]:
                line = d_true
            else:
                line = d_false
            delivered = _unwind(proof, line, node.trail)
            stack.pop()

    if proof.clauses[delivered]:  # pragma: no cover - would indicate a construction bug
        raise AssertionError("root clause is not empty")
    steps = proof.extract(delivered)
    kept = [proof.clauses[i] for i in sorted(_dependencies(proof, delivered))]
    proof_stats = {
        "lines": len(steps),
        "input_lines": sum(s["kind"] == "input" for s in steps),
        "resolution_lines": sum(s["kind"] == "resolve" for s in steps),
        "max_width": max((len(c) for c in kept), default=0),
        "generated_lines": len(proof.steps),
    }
    return CertifiedResult("UNSAT", None, stats["decisions"], stats["propagations"],
                           steps, proof_stats)


def _dependencies(proof: _Proof, final: int) -> set[int]:
    needed = {final}
    for line in range(final, -1, -1):
        if line in needed:
            needed.update(proof.parents[line])
    return needed


CERTIFICATION_FIELDS = (
    "family", "variables", "clauses", "ratio", "k", "seed", "formula_sha256",
    "recorded_status", "recorded_decisions", "recorded_propagations",
    "rerun_status", "rerun_decisions", "rerun_propagations", "search_matches",
    "certificate_verified", "certificate_lines", "resolution_lines",
    "max_width", "certificate_sha256",
)


def certify_experiment_rows(rows, max_decisions: int, certificate_dir=None):
    """Re-run every recorded UNSAT row of a Phase 4/5 raw CSV with certification.

    Each formula is rebuilt from (family, n, m, k, seed) and its SHA-256 is
    compared with the recorded hash. The certificate is checked by the
    independent Phase 6 checker. A row whose re-run disagrees with the record,
    or whose certificate is rejected, is reported, never dropped.
    """
    import hashlib
    import json
    from pathlib import Path

    from .generator import planted_k_sat, random_k_sat
    from .resolution import verify_resolution_refutation

    out = []
    for source in rows:
        if str(source.get("status", "")).upper() != "UNSAT":
            continue
        family, n_vars = str(source["family"]), int(source["variables"])
        n_clauses, k, seed = int(source["clauses"]), int(source["k"]), int(source["seed"])
        if family == "random":
            clauses = random_k_sat(n_vars, n_clauses, k, seed)
        elif family == "planted":
            clauses, _ = planted_k_sat(n_vars, n_clauses, k, seed)
        else:
            raise ValueError(f"unsupported formula family: {family}")
        canonical = (f"p cnf {n_vars} {len(clauses)}\n"
                     + "".join(" ".join(map(str, c)) + " 0\n" for c in clauses))
        digest = hashlib.sha256(canonical.encode("ascii")).hexdigest()
        if digest != str(source["formula_sha256"]):
            raise ValueError(f"formula hash mismatch for family={family}, seed={seed}")

        result = solve_with_certificate(clauses, n_vars, max_decisions=max_decisions)
        verified, cert_hash, stats = False, "", result.proof_stats or {}
        if result.status == "UNSAT":
            try:
                verified = verify_resolution_refutation(clauses, n_vars, result.proof)
            except ValueError:
                verified = False
            payload = json.dumps({"steps": result.proof}, separators=(",", ":"), sort_keys=True)
            cert_hash = hashlib.sha256(payload.encode("ascii")).hexdigest()
            if certificate_dir is not None:
                target = Path(certificate_dir)
                target.mkdir(parents=True, exist_ok=True)
                (target / f"{digest}.json").write_text(payload + "\n", encoding="ascii")
        out.append({
            "family": family, "variables": n_vars, "clauses": n_clauses,
            "ratio": source.get("ratio", ""), "k": k, "seed": seed,
            "formula_sha256": digest,
            "recorded_status": source["status"],
            "recorded_decisions": int(source["decisions"]),
            "recorded_propagations": int(source["propagations"]),
            "rerun_status": result.status,
            "rerun_decisions": result.decisions,
            "rerun_propagations": result.propagations,
            "search_matches": (result.status == "UNSAT"
                               and result.decisions == int(source["decisions"])
                               and result.propagations == int(source["propagations"])),
            "certificate_verified": verified,
            "certificate_lines": stats.get("lines", ""),
            "resolution_lines": stats.get("resolution_lines", ""),
            "max_width": stats.get("max_width", ""),
            "certificate_sha256": cert_hash,
        })
    return out
