"""Phase 9c: import LRAT proofs and convert them into Phase 6 resolution certificates.

LRAT (Cruz-Filipe, Heule, Hunt, Kaufmann, Schneider-Kamp, CADE 2017) is the clausal
proof format with hints emitted by CaDiCaL (``--lrat``) and by ``drat-trim`` (``-L``).
In the textual format each line is either

* an addition ``ID L1 ... Lk 0 H1 ... Hm 0``: lemma clause {L1..Lk} with the
  identifiers of the clauses that unit-propagate to a conflict under the negation of
  the lemma, in propagation order (a *RUP step with hints*); or
* a deletion ``ID d C1 ... Cn 0``: the clauses C1..Cn are no longer available.

Input clauses have identifiers 1..m in DIMACS order. A negative hint marks a RAT step.
RAT steps are rejected with a clear message: they are not resolution inferences
(``docs/experiments/phase-9c-lrat-conversion.md``, section 5).

Trust model. ``lrat_to_resolution`` is *not* trusted. Its output is an ordinary Phase 6
certificate. ``verify_resolution_refutation`` checks it, and so can the Lean checker,
whose soundness is machine-checked (``lean/PnP/Fast.lean``). A converter bug can make a
valid LRAT proof fail to convert. It cannot make a satisfiable formula look UNSAT.

``check_lrat`` is a small independent reference checker for RUP-only LRAT with the
stated (not strengthened) lemma clauses. It is used only for differential testing.
"""
from __future__ import annotations

from dataclasses import dataclass

from .resolution import _normalize_clause


@dataclass(frozen=True)
class Addition:
    ident: int
    literals: tuple[int, ...]
    hints: tuple[int, ...]


@dataclass(frozen=True)
class Deletion:
    ident: int
    targets: tuple[int, ...]


def _parse_int(token: str, line_number: int) -> int:
    try:
        return int(token)
    except ValueError:
        raise ValueError(f"LRAT line {line_number}: not an integer: {token!r}") from None


def parse_lrat(text: str) -> list[Addition | Deletion]:
    """Parse textual LRAT. Blank lines and lines starting with ``c`` are skipped."""
    steps: list[Addition | Deletion] = []
    for line_number, raw in enumerate(text.splitlines(), start=1):
        words = raw.split()
        if not words or words[0].startswith("c"):
            continue
        ident = _parse_int(words[0], line_number)
        if ident <= 0:
            raise ValueError(f"LRAT line {line_number}: identifier must be positive")
        if len(words) >= 2 and words[1] == "d":
            values = [_parse_int(w, line_number) for w in words[2:]]
            if not values or values[-1] != 0 or 0 in values[:-1]:  # "ID d 0" is a no-op
                raise ValueError(f"LRAT line {line_number}: deletion must end with a single 0")
            if any(v < 0 for v in values):
                raise ValueError(f"LRAT line {line_number}: deleted identifiers must be positive")
            steps.append(Deletion(ident, tuple(values[:-1])))
            continue
        values = [_parse_int(w, line_number) for w in words[1:]]
        zeros = [i for i, v in enumerate(values) if v == 0]
        if len(zeros) != 2 or zeros[1] != len(values) - 1:
            raise ValueError(
                f"LRAT line {line_number}: addition must be 'ID lits 0 hints 0'")
        steps.append(Addition(ident, tuple(values[:zeros[0]]),
                              tuple(values[zeros[0] + 1:-1])))
    return steps


def _addition_ids_ok(step: Addition, last_id: int, n_input: int) -> None:
    if step.ident <= n_input:
        raise ValueError(f"lemma {step.ident}: identifier collides with an input clause")
    if step.ident <= last_id:
        raise ValueError(f"lemma {step.ident}: identifiers must strictly increase")


# ----------------------------------------------------------------------------------------
# Reference checker (stated clauses, no strengthening). Used for differential tests only.
# ----------------------------------------------------------------------------------------

def check_lrat(clauses, n_vars: int, steps) -> bool:
    """Return True iff *steps* is a valid RUP-only LRAT refutation of *clauses*.

    Raises ValueError otherwise. Checking stops at the first addition of the empty
    clause; anything after it is ignored, as in standard LRAT checkers.
    """
    formula = [_normalize_clause(c, n_vars) for c in clauses]
    active: dict[int, frozenset[int]] = {i + 1: c for i, c in enumerate(formula)}
    last_id = len(formula)
    for step in steps:
        if isinstance(step, Deletion):
            for target in step.targets:
                if active.pop(target, None) is None:
                    raise ValueError(f"deletion of inactive clause {target}")
            continue
        _addition_ids_ok(step, last_id, len(formula))
        last_id = step.ident
        lemma = _normalize_clause(step.literals, n_vars)
        if not any(-l in lemma for l in lemma):  # a tautology is RUP trivially
            value = {abs(l): l < 0 for l in lemma}  # variable -> truth value under not-C
            conflict = False
            for hint in step.hints:
                if hint < 0:
                    raise ValueError(f"lemma {step.ident}: RAT hints are not supported")
                clause = active.get(hint)
                if clause is None:
                    raise ValueError(f"lemma {step.ident}: hint {hint} is not an active clause")
                unassigned = []
                for lit in clause:
                    v = value.get(abs(lit))
                    if v is None:
                        unassigned.append(lit)
                    elif v == (lit > 0):
                        raise ValueError(f"lemma {step.ident}: hint {hint} is satisfied")
                if not unassigned:
                    conflict = True
                    break
                if len(unassigned) > 1:
                    raise ValueError(f"lemma {step.ident}: hint {hint} is not unit")
                value[abs(unassigned[0])] = unassigned[0] > 0
            if not conflict:
                raise ValueError(f"lemma {step.ident}: hints do not reach a conflict")
        active[step.ident] = lemma
        if not lemma:
            return True
    raise ValueError("LRAT proof does not derive the empty clause")


# ----------------------------------------------------------------------------------------
# Converter: LRAT -> Phase 6 resolution certificate.
# ----------------------------------------------------------------------------------------

@dataclass
class ConversionStats:
    lemmas_read: int = 0
    lemmas_converted: int = 0
    tautologies_skipped: int = 0
    deletions: int = 0
    resolution_steps: int = 0
    strengthened_lemmas: int = 0
    early_empty_clause: bool = False
    lines_before_pruning: int = 0
    lines: int = 0
    max_width: int = 0


class _Builder:
    def __init__(self, formula):
        self.formula = formula
        self.steps: list[dict] = []
        self.clause_of_line: list[frozenset[int]] = []
        self.input_line: dict[int, int] = {}

    def input(self, index: int) -> int:
        line = self.input_line.get(index)
        if line is None:
            line = len(self.steps)
            self.steps.append({"kind": "input", "clause": index})
            self.clause_of_line.append(self.formula[index])
            self.input_line[index] = line
        return line

    def resolve(self, left: int, right: int, pivot: int, clause: frozenset[int]) -> int:
        self.steps.append({"kind": "resolve", "left": left, "right": right, "pivot": pivot})
        self.clause_of_line.append(clause)
        return len(self.steps) - 1


def _prune(steps: list[dict], final: int) -> list[dict]:
    """Keep the lines `final` depends on, in their original order; renumber references."""
    needed = [False] * (final + 1)
    needed[final] = True
    for i in range(final, -1, -1):
        if needed[i] and steps[i]["kind"] == "resolve":
            needed[steps[i]["left"]] = True
            needed[steps[i]["right"]] = True
    renumber, out = {}, []
    for i in range(final + 1):
        if needed[i]:
            step = dict(steps[i])
            if step["kind"] == "resolve":
                step["left"] = renumber[step["left"]]
                step["right"] = renumber[step["right"]]
            renumber[i] = len(out)
            out.append(step)
    return out


def lrat_to_resolution(clauses, n_vars: int, steps, *, prune: bool = True):
    """Convert a RUP-only LRAT refutation into a Phase 6 resolution certificate.

    Returns ``(certificate_steps, ConversionStats)``. Raises ValueError if some
    lemma's hints do not unit-propagate to a conflict, a RAT hint occurs, an
    identifier is misused, or no empty clause is derived.

    Each lemma ``C`` is replaced by the clause ``W ⊆ C`` obtained by trivial resolution
    along its hint chain (Lemma 1 of the conversion note). Later lemmas use ``W``.
    """
    formula = [_normalize_clause(c, n_vars) for c in clauses]
    builder = _Builder(formula)
    # identifier -> (derived clause W, certificate line or None for an input not yet
    # materialised / -1 for a skipped tautology)
    active: dict[int, tuple[frozenset[int], int | None]] = {
        i + 1: (c, None) for i, c in enumerate(formula)}
    stats = ConversionStats()
    last_id = len(formula)

    def line_of(ident: int) -> int:
        clause, line = active[ident]
        if line is None:
            line = builder.input(ident - 1)
            active[ident] = (clause, line)
        return line

    for step in steps:
        if isinstance(step, Deletion):
            for target in step.targets:
                if active.pop(target, None) is None:
                    raise ValueError(f"deletion of inactive clause {target}")
            stats.deletions += 1
            continue
        stats.lemmas_read += 1
        _addition_ids_ok(step, last_id, len(formula))
        last_id = step.ident
        lemma = _normalize_clause(step.literals, n_vars)
        if any(-l in lemma for l in lemma):
            # A tautology can never be unit or conflicting under a consistent partial
            # assignment, so it can never serve as a hint. It needs no derivation.
            active[step.ident] = (lemma, -1)
            stats.tautologies_skipped += 1
            continue

        value = {abs(l): l < 0 for l in lemma}
        trail: list[tuple[int, int]] = []  # (implied literal, reason identifier)
        conflict_id = None
        for hint in step.hints:
            if hint < 0:
                raise ValueError(f"lemma {step.ident}: RAT hints are not supported")
            entry = active.get(hint)
            if entry is None:
                raise ValueError(f"lemma {step.ident}: hint {hint} is not an active clause")
            unassigned = []
            for lit in entry[0]:
                v = value.get(abs(lit))
                if v is None:
                    unassigned.append(lit)
                elif v == (lit > 0):
                    raise ValueError(f"lemma {step.ident}: hint {hint} is satisfied")
            if not unassigned:
                conflict_id = hint
                break
            if len(unassigned) > 1:
                raise ValueError(f"lemma {step.ident}: hint {hint} is not unit")
            value[abs(unassigned[0])] = unassigned[0] > 0
            trail.append((unassigned[0], hint))
        if conflict_id is None:
            raise ValueError(f"lemma {step.ident}: hints do not reach a conflict")

        # Trivial resolution, newest implication first (Lemma 1).
        work = active[conflict_id][0]
        line = line_of(conflict_id)
        for unit, reason_id in reversed(trail):
            if -unit in work:
                reason = active[reason_id][0]
                work = (work - {-unit}) | (reason - {unit})
                line = builder.resolve(line, line_of(reason_id), abs(unit), work)
                stats.resolution_steps += 1
        if not work <= lemma:  # Lemma 1 guarantees this; fail loudly if violated
            raise AssertionError(f"lemma {step.ident}: derived clause is not a subset")
        if work != lemma:
            stats.strengthened_lemmas += 1
        stats.lemmas_converted += 1
        active[step.ident] = (work, line)
        if not work:
            stats.early_empty_clause = bool(lemma)
            stats.lines_before_pruning = len(builder.steps)
            # `line` is always the newest line: an empty conflict clause is used at most
            # once, because using it ends the conversion.
            assert line == len(builder.steps) - 1
            certificate = _prune(builder.steps, line) if prune else builder.steps
            stats.lines = len(certificate)
            stats.max_width = max((len(builder.clause_of_line[i])
                                   for i in range(len(builder.steps))), default=0)
            return certificate, stats
    raise ValueError("LRAT proof does not derive the empty clause")


# ----------------------------------------------------------------------------------------
# Test-data producer: Phase 6 resolution certificate -> LRAT.
# ----------------------------------------------------------------------------------------

def resolution_to_lrat(clauses, n_vars: int, proof, *, with_deletions: bool = False) -> str:
    """Write a resolution refutation as LRAT: one RUP lemma per resolution line, with
    its two parents as hints. Raises ValueError if a resolvent is tautological (such a
    line cannot be a RUP hint, so it has no LRAT counterpart)."""
    from .resolution import _resolve, verify_resolution_refutation

    verify_resolution_refutation(clauses, n_vars, proof)
    formula = [_normalize_clause(c, n_vars) for c in clauses]
    ident_of_line: list[int] = []
    clause_of_line: list[frozenset[int]] = []
    last_use = {}
    for i, s in enumerate(proof):
        if s["kind"] == "resolve":
            last_use[s["left"]] = i
            last_use[s["right"]] = i
    next_id = len(formula) + 1
    out = []
    for i, s in enumerate(proof):
        if s["kind"] == "input":
            ident_of_line.append(s["clause"] + 1)
            clause_of_line.append(formula[s["clause"]])
            continue
        left, right = clause_of_line[s["left"]], clause_of_line[s["right"]]
        resolvent = _resolve(left, right, s["pivot"])
        if any(-l in resolvent for l in resolvent):
            raise ValueError(f"line {i}: tautological resolvent has no LRAT counterpart")
        lits = " ".join(map(str, sorted(resolvent, key=lambda l: (abs(l), l))))
        hints = f"{ident_of_line[s['left']]} {ident_of_line[s['right']]}"
        out.append(f"{next_id} {lits} 0 {hints} 0" if lits else f"{next_id} 0 {hints} 0")
        ident_of_line.append(next_id)
        clause_of_line.append(resolvent)
        if with_deletions:
            dead = sorted({ident_of_line[p] for p in (s["left"], s["right"])
                           if last_use.get(p) == i and ident_of_line[p] > len(formula)})
            if dead:
                out.append(f"{next_id} d {' '.join(map(str, dead))} 0")
        next_id += 1
    if proof[-1]["kind"] == "input":  # the formula contains the empty clause itself
        out.append(f"{next_id} 0 {proof[-1]['clause'] + 1} 0")
    return "\n".join(out) + "\n"
