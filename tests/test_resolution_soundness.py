"""Adversarial soundness tests for the Phase 6 resolution checker.

The existing exhaustive test exercises the completeness direction (valid
certificates are accepted). These tests attack the soundness direction: the
checker must never accept a certificate for a satisfiable formula, and its
accept/reject decision must agree with an independently written reference
semantics on randomly generated and mutated certificates.
"""
import itertools
import random

import pytest

from pnp_lab.resolution import verify_resolution_refutation


def _satisfiable(clauses, n_vars):
    for values in itertools.product((False, True), repeat=n_vars):
        if all(any(values[abs(l) - 1] == (l > 0) for l in c) for c in clauses):
            return True
    return False


def _entailed(formula, clause, n_vars):
    """True iff every model of *formula* satisfies *clause* (brute force)."""
    for values in itertools.product((False, True), repeat=n_vars):
        if all(any(values[abs(l) - 1] == (l > 0) for l in c) for c in formula):
            if not any(values[abs(l) - 1] == (l > 0) for l in clause):
                return False
    return True


def _reference_check(clauses, n_vars, proof):
    """Independent re-statement of the certificate semantics.

    Returns (accepted, derived_clauses). Written from the protocol text,
    not from the checker source, so that the two can be compared.
    """
    derived = []
    for i, step in enumerate(proof):
        if not isinstance(step, dict):
            return False, derived
        if step.get("kind") == "input" and set(step) == {"kind", "clause"}:
            j = step["clause"]
            if type(j) is not int or not 0 <= j < len(clauses):
                return False, derived
            derived.append(frozenset(clauses[j]))
        elif step.get("kind") == "resolve" and set(step) == {"kind", "left", "right", "pivot"}:
            a, b, x = step["left"], step["right"], step["pivot"]
            if any(type(v) is not int for v in (a, b, x)):
                return False, derived
            if not (0 <= a < i and 0 <= b < i and 1 <= x <= n_vars):
                return False, derived
            A, B = derived[a], derived[b]
            if x in A and -x in B:
                derived.append((A - {x}) | (B - {-x}))
            elif -x in A and x in B:
                derived.append((A - {-x}) | (B - {x}))
            else:
                return False, derived
        else:
            return False, derived
    return bool(derived) and not derived[-1], derived


def _checker_accepts(clauses, n_vars, proof):
    try:
        return verify_resolution_refutation(clauses, n_vars, proof)
    except ValueError:
        return False


def _random_formula(rng, n_vars):
    clauses = []
    for _ in range(rng.randint(1, 9)):
        width = rng.choice((0, 1, 1, 2, 2, 2, 3)) if rng.random() < 0.97 else 0
        clauses.append(tuple(rng.choice((1, -1)) * rng.randint(1, n_vars) for _ in range(width)))
    return clauses


def _random_certificate(rng, clauses, n_vars):
    """Mostly-valid random derivation; resolution steps prefer legal pivots."""
    proof = [{"kind": "input", "clause": i} for i in range(len(clauses))]
    rng.shuffle(proof)
    derived = [frozenset(clauses[s["clause"]]) for s in proof]
    for _ in range(rng.randint(0, 12)):
        a, b = rng.randrange(len(derived)), rng.randrange(len(derived))
        legal = [x for x in range(1, n_vars + 1)
                 if (x in derived[a] and -x in derived[b]) or (-x in derived[a] and x in derived[b])]
        if not legal:
            continue
        x = rng.choice(legal)
        A, B = derived[a], derived[b]
        derived.append((A - {x}) | (B - {-x}) if x in A and -x in B else (A - {-x}) | (B - {x}))
        proof.append({"kind": "resolve", "left": a, "right": b, "pivot": x})
    # Truncate at the first empty clause, if one was derived.
    for i, clause in enumerate(derived):
        if not clause:
            return proof[: i + 1]
    return proof


_MUTATIONS = (
    lambda s, rng, n, L: {**s, "pivot": rng.randint(-1, n + 1)} if s["kind"] == "resolve" else s,
    lambda s, rng, n, L: {**s, "left": rng.randint(-1, L)} if s["kind"] == "resolve" else s,
    lambda s, rng, n, L: {**s, "right": rng.randint(-1, L)} if s["kind"] == "resolve" else s,
    lambda s, rng, n, L: {**s, "clause": rng.randint(-1, L)} if s["kind"] == "input" else s,
    lambda s, rng, n, L: {"kind": "input", "clause": rng.randint(0, L)},
    lambda s, rng, n, L: {"kind": "resolve", "left": rng.randint(0, L), "right": rng.randint(0, L),
                          "pivot": rng.randint(1, max(n, 1))},
)


def _mutate(rng, proof, n_vars):
    mutated = [dict(step) for step in proof]
    for _ in range(rng.randint(1, 3)):
        op = rng.randrange(4)
        if op == 0 and mutated:                      # perturb a field
            i = rng.randrange(len(mutated))
            mutated[i] = rng.choice(_MUTATIONS)(mutated[i], rng, n_vars, len(mutated))
        elif op == 1 and len(mutated) > 1:           # delete a line
            del mutated[rng.randrange(len(mutated))]
        elif op == 2 and len(mutated) > 1:           # swap two lines
            i, j = rng.randrange(len(mutated)), rng.randrange(len(mutated))
            mutated[i], mutated[j] = mutated[j], mutated[i]
        else:                                        # append a random line
            mutated.append(rng.choice(_MUTATIONS)({"kind": "input", "clause": 0}, rng,
                                                  n_vars, len(mutated)))
    return mutated


@pytest.mark.parametrize("seed", range(8))
def test_random_and_mutated_certificates_are_sound(seed):
    rng = random.Random(20261204 + seed)
    accepted = rejected = 0
    for _ in range(400):
        n_vars = rng.randint(1, 4)
        clauses = _random_formula(rng, n_vars)
        base = _random_certificate(rng, clauses, n_vars)
        for proof in (base, _mutate(rng, base, n_vars), _mutate(rng, base, n_vars)):
            ok = _checker_accepts(clauses, n_vars, proof)
            ref_ok, ref_derived = _reference_check(clauses, n_vars, proof)
            # Differential: checker agrees with the independent semantics.
            assert ok == ref_ok, (clauses, n_vars, proof)
            # Soundness: acceptance implies unsatisfiability.
            if ok:
                accepted += 1
                assert not _satisfiable(clauses, n_vars), (clauses, proof)
            else:
                rejected += 1
            # Lemma: every clause the semantics derives is entailed by F.
            for clause in ref_derived:
                assert _entailed(clauses, clause, n_vars)
    # Guard against a vacuous test: both outcomes must actually occur.
    assert accepted > 0 and rejected > 0


def test_resolvent_is_independent_of_pivot_orientation():
    """Exhaustive check of a lemma used in the protocol (Section 3 note).

    If both orientations apply to (A, B, x), they yield the same resolvent.
    Universe: all clauses over two variables (including tautologies).
    """
    literals = (1, -1, 2, -2)
    clauses = [frozenset(c) for r in range(5) for c in itertools.combinations(literals, r)]
    both = 0
    for A, B in itertools.product(clauses, repeat=2):
        for x in (1, 2):
            if x in A and -x in B and -x in A and x in B:
                both += 1
                assert (A - {x}) | (B - {-x}) == (A - {-x}) | (B - {x}) == A | B
    assert both > 0
