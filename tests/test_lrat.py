"""Phase 9c: LRAT parsing, reference checking and conversion to resolution certificates."""
import itertools
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from pnp_lab.certified import solve_with_certificate
from pnp_lab.dimacs import write_dimacs
from pnp_lab.generator import pigeonhole_cnf, random_k_sat
from pnp_lab.lean_bridge import steps_text
from pnp_lab.lrat import (Addition, Deletion, check_lrat, lrat_to_resolution, parse_lrat,
                          resolution_to_lrat)
from pnp_lab.resolution import verify_resolution_refutation

ROOT = Path(__file__).resolve().parents[1]
PNPCHECK = ROOT / "lean" / ".lake" / "build" / "bin" / "pnpcheck"

XOR2 = [[1, 2], [1, -2], [-1, 2], [-1, -2]]


def brute_force_sat(clauses, n):
    for bits in itertools.product((False, True), repeat=n):
        if all(any(bits[abs(l) - 1] == (l > 0) for l in c) for c in clauses):
            return True
    return False


def convert_and_verify(clauses, n, steps, **kw):
    cert, stats = lrat_to_resolution(clauses, n, steps, **kw)
    assert verify_resolution_refutation(clauses, n, cert)
    return cert, stats


# ---------------------------------------------------------------------------- parsing

def test_empty_deletion_is_a_no_op():
    assert parse_lrat("5 d 0\n") == [Deletion(5, ())]
    steps = parse_lrat("5 d 0\n5 1 0 1 2 0\n6 0 5 3 4 0\n")
    assert check_lrat(XOR2, 2, steps)
    convert_and_verify(XOR2, 2, steps)


def test_parse_additions_deletions_comments():
    steps = parse_lrat("c comment\n\n5 1 0 1 2 0\n5 d 1 2 0\n6 0 5 3 4 0\n")
    assert steps == [Addition(5, (1,), (1, 2)), Deletion(5, (1, 2)), Addition(6, (), (5, 3, 4))]


@pytest.mark.parametrize("text", [
    "5 1 0 1 2\n",          # missing final 0
    "5 1 2 3\n",            # no zeros
    "5 1 0 1 0 2 0\n",      # three zeros
    "x 1 0 1 0\n",          # non-integer identifier
    "0 1 0 1 0\n",          # identifier must be positive
    "-3 1 0 1 0\n",
    "5 d 1 2\n",            # deletion without final 0
    "5 d -1 0\n",
    "5 1 0 1 y 0\n",
])
def test_parse_rejects_malformed(text):
    with pytest.raises(ValueError):
        parse_lrat(text)


# ------------------------------------------------------------------- basic conversion

def test_hand_written_proof():
    steps = parse_lrat("5 1 0 1 2 0\n6 0 5 3 4 0\n")
    assert check_lrat(XOR2, 2, steps)
    cert, stats = convert_and_verify(XOR2, 2, steps)
    assert stats.lemmas_converted == 2 and stats.resolution_steps == 3
    assert not stats.early_empty_clause and stats.strengthened_lemmas == 0


def test_empty_input_clause():
    clauses = [[1], [], [-1, 2]]
    steps = parse_lrat("4 0 2 0\n")
    assert check_lrat(clauses, 2, steps)
    cert, _ = convert_and_verify(clauses, 2, steps)
    assert cert == [{"kind": "input", "clause": 1}]


def test_strengthened_lemma_and_early_empty_clause():
    # Lemma 4 is stated as (1 v 2) but its hints derive the unit (1); with that
    # strengthening, lemma 5 (stated as (2)) already yields the empty clause.
    clauses = [[1, 3], [1, -3], [-1]]
    steps = parse_lrat("4 1 2 0 1 2 0\n5 2 0 4 3 0\n6 0 5 0\n")
    cert, stats = convert_and_verify(clauses, 3, steps)
    assert stats.strengthened_lemmas == 2
    assert stats.early_empty_clause
    assert stats.lemmas_converted == 2


def test_extra_hints_after_conflict_are_ignored():
    steps = parse_lrat("5 1 0 1 2 3 4 0\n6 0 5 3 4 0\n")
    assert check_lrat(XOR2, 2, steps)
    convert_and_verify(XOR2, 2, steps)


def test_unused_unit_hints_do_not_enter_the_certificate():
    # Hint 5 propagates 3, which the conflict never needs.
    clauses = [[1, 2], [1, -2], [-1, 2], [-1, -2], [-1, 3]]
    steps = parse_lrat("6 -1 0 5 3 4 0\n7 0 6 1 2 0\n")
    assert check_lrat(clauses, 3, steps)
    cert, _ = convert_and_verify(clauses, 3, steps)
    assert {"kind": "input", "clause": 4} not in cert


def test_tautological_lemma_is_skipped_but_unusable():
    steps = parse_lrat("5 1 -1 0 0\n6 1 0 1 2 0\n7 0 6 3 4 0\n")
    assert check_lrat(XOR2, 2, steps)
    _, stats = convert_and_verify(XOR2, 2, steps)
    assert stats.tautologies_skipped == 1
    bad = parse_lrat("5 1 -1 0 0\n6 1 0 5 0\n7 0 6 3 4 0\n")
    for function in (check_lrat, lrat_to_resolution):
        with pytest.raises(ValueError):
            function(XOR2, 2, bad)


@pytest.mark.parametrize("text, message", [
    ("5 1 0 -1 2 0\n6 0 5 3 4 0\n", "RAT"),
    ("5 1 0 1 0\n6 0 5 3 4 0\n", "conflict"),          # chain stops before a conflict
    ("5 1 0 3 0\n", "satisfied"),                        # x1=false satisfies (-1 v 2)
    ("5 0 1 0\n", "not unit"),
    ("5 1 0 9 0\n", "not an active"),
    ("3 1 0 1 2 0\n", "collides"),
    ("6 1 0 1 2 0\n5 0 6 3 4 0\n", "increase"),
    ("5 1 0 1 2 0\n5 d 5 0\n6 0 5 3 4 0\n", "not an active"),
    ("5 d 7 0\n", "inactive"),
    ("5 1 0 1 2 0\n", "empty clause"),
])
def test_invalid_proofs_are_rejected_by_both(text, message):
    steps = parse_lrat(text)
    for function in (check_lrat, lrat_to_resolution):
        with pytest.raises(ValueError):
            function(XOR2, 2, steps)
    with pytest.raises(ValueError, match=message):
        lrat_to_resolution(XOR2, 2, steps)


def test_satisfied_hint_is_rejected():
    # Under not-(1), i.e. x1 = false, clause 1 = (1 v 2) is unit 2; clause 3 = (-1 v 2)
    # is satisfied by x1 = false.
    steps = parse_lrat("5 1 0 1 3 0\n")
    with pytest.raises(ValueError, match="satisfied"):
        lrat_to_resolution(XOR2, 2, steps)
    with pytest.raises(ValueError, match="satisfied"):
        check_lrat(XOR2, 2, steps)


def test_literal_outside_range_is_rejected():
    with pytest.raises(ValueError):
        lrat_to_resolution(XOR2, 2, parse_lrat("5 7 0 1 2 0\n"))


# ------------------------------------------------- round trips through resolution certs

def unsat_instances():
    out = [(*pigeonhole_cnf(p), f"php{p}") for p in (2, 3, 4, 5)]
    for seed in range(40):
        clauses = random_k_sat(10, 70, 3, seed=seed)
        out.append((clauses, 10, f"rand{seed}"))
    return out


def certified(clauses, n):
    result = solve_with_certificate(clauses, n)
    return result.proof if result.status == "UNSAT" else None


@pytest.mark.parametrize("with_deletions", [False, True])
def test_round_trip_from_dpll_certificates(with_deletions):
    checked = 0
    for clauses, n, _ in unsat_instances():
        proof = certified(clauses, n)
        if proof is None:
            continue
        steps = parse_lrat(resolution_to_lrat(clauses, n, proof, with_deletions=with_deletions))
        assert check_lrat(clauses, n, steps)
        cert, stats = convert_and_verify(clauses, n, steps)
        # One resolution per two-hint lemma; after pruning no larger than the input.
        assert len(cert) <= len(proof)
        assert stats.strengthened_lemmas == 0
        checked += 1
    assert checked >= 30


def rup_hints(active, lemma):
    """Naive unit propagation over all active clauses; return hints or None."""
    value = {abs(l): l < 0 for l in lemma}
    hints, used = [], set()
    while True:
        progress = False
        for ident, clause in active.items():
            if ident in used:
                continue
            unassigned, satisfied = [], False
            for lit in clause:
                v = value.get(abs(lit))
                if v is None:
                    unassigned.append(lit)
                elif v == (lit > 0):
                    satisfied = True
                    break
            if satisfied or len(unassigned) > 1:
                continue
            hints.append(ident)
            used.add(ident)
            if not unassigned:
                return hints
            value[abs(unassigned[0])] = unassigned[0] > 0
            progress = True
        if not progress:
            return None


def propagation_lrat(clauses, n, proof, rng, drop):
    """LRAT with hint chains found by unit propagation; lemmas randomly dropped."""
    from pnp_lab.resolution import _normalize_clause, _resolve

    active = {i + 1: _normalize_clause(c, n) for i, c in enumerate(clauses)}
    derived = [None] * len(proof)
    for i, s in enumerate(proof):
        derived[i] = (active[s["clause"] + 1] if s["kind"] == "input"
                      else _resolve(derived[s["left"]], derived[s["right"]], s["pivot"]))
    lemmas = [derived[i] for i, s in enumerate(proof) if s["kind"] == "resolve"]
    next_id, lines, pending = len(clauses) + 1, [], []

    def add(lemma):
        nonlocal next_id
        hints = rup_hints(active, lemma)
        if hints is None:
            return False
        lits = " ".join(map(str, sorted(lemma)))
        lines.append(f"{next_id} {lits} 0 {' '.join(map(str, hints))} 0".replace("  ", " "))
        active[next_id] = lemma
        next_id += 1
        return True

    for k, lemma in enumerate(lemmas):
        if lemma and k < len(lemmas) - 1 and rng.random() < drop:
            pending.append(lemma)
            continue
        if not add(lemma):
            for p in pending:
                assert add(p)
            pending.clear()
            assert add(lemma)
        if not lemma:
            break
    return "\n".join(lines) + "\n"


def test_long_hint_chains_with_dropped_lemmas():
    rng = random.Random(9)
    strengthened = early = 0
    for clauses, n, name in unsat_instances():
        proof = certified(clauses, n)
        if proof is None:
            continue
        for drop in (0.0, 0.5, 0.9):
            text = propagation_lrat(clauses, n, proof, rng, drop)
            steps = parse_lrat(text)
            assert check_lrat(clauses, n, steps), name
            _, stats = convert_and_verify(clauses, n, steps)
            strengthened += stats.strengthened_lemmas
            early += stats.early_empty_clause
    # The generator must actually exercise strengthening (otherwise the test is weak).
    assert strengthened > 0


# ----------------------------------------------------------------------------- fuzzing

def mutate(steps, rng, n):
    steps = list(steps)
    adds = [i for i, s in enumerate(steps) if isinstance(s, Addition)]
    i = rng.choice(adds)
    s = steps[i]
    kind = rng.randrange(7)
    hints, lits = list(s.hints), list(s.literals)
    if kind == 0 and hints:
        del hints[rng.randrange(len(hints))]
    elif kind == 1 and len(hints) >= 2:
        a, b = rng.sample(range(len(hints)), 2)
        hints[a], hints[b] = hints[b], hints[a]
    elif kind == 2 and hints:
        hints[rng.randrange(len(hints))] = rng.randint(1, s.ident - 1)
    elif kind == 3 and lits:
        j = rng.randrange(len(lits)); lits[j] = -lits[j]
    elif kind == 4 and lits:
        del lits[rng.randrange(len(lits))]
    elif kind == 5:
        lits.append(rng.choice((-1, 1)) * rng.randint(1, n))
    elif kind == 6 and i > 0:
        steps.insert(i, Deletion(s.ident, (rng.randint(1, s.ident - 1),)))
        return steps
    steps[i] = Addition(s.ident, tuple(lits), tuple(hints))
    return steps


def verdict(function, *args):
    try:
        function(*args)
        return True
    except ValueError:
        return False


def weaken(clauses, rng, n):
    """Add a literal to 1-20 random clauses. Identifiers stay valid; the result is often
    satisfiable, which is what makes the soundness assertion below non-trivial."""
    out = [list(c) for c in clauses]
    for _ in range(rng.randint(1, 20)):
        out[rng.randrange(len(out))].append(rng.choice((-1, 1)) * rng.randint(1, n))
    return out


def test_fuzz_converter_against_reference_and_brute_force():
    rng = random.Random(2026)
    counts = {"both": 0, "converter_only": 0, "neither": 0, "sat_rejected": 0}
    for clauses, n, _ in unsat_instances()[4:]:
        proof = certified(clauses, n)
        if proof is None:
            continue
        base = parse_lrat(propagation_lrat(clauses, n, proof, rng, 0.5))
        for trial in range(40):
            steps = mutate(base, rng, n) if trial % 4 else base
            formula = weaken(clauses, rng, n) if trial % 2 else clauses
            ref = verdict(check_lrat, formula, n, steps)
            try:
                cert, stats = lrat_to_resolution(formula, n, steps)
                conv = True
            except ValueError:
                conv = False
            # Completeness: whatever the reference checker accepts, the converter converts.
            assert conv or not ref
            # Without strengthening the two procedures run identically, so the only
            # admissible disagreement is acceptance after a strengthened lemma
            # (the converter reaches each conflict no later; conversion note, Lemma 2).
            if conv and not ref:
                assert stats.strengthened_lemmas > 0
            satisfiable = brute_force_sat(formula, n)
            if conv:
                # Soundness of the output (independently checked) and of the verdict.
                assert verify_resolution_refutation(formula, n, cert)
                assert not satisfiable
            elif satisfiable:
                counts["sat_rejected"] += 1
            counts["both" if ref else "converter_only" if conv else "neither"] += 1
    assert counts["neither"] > 0 and counts["both"] > 0 and counts["sat_rejected"] > 0


# ------------------------------------------------------------------- Lean re-check

@pytest.mark.skipif(not PNPCHECK.exists(), reason="Lean checker not built (cd lean && lake build)")
def test_converted_certificates_pass_the_lean_checker(tmp_path):
    rng = random.Random(1)
    for clauses, n, name in unsat_instances()[:12]:
        proof = certified(clauses, n)
        if proof is None:
            continue
        steps = parse_lrat(propagation_lrat(clauses, n, proof, rng, 0.5))
        cert, _ = convert_and_verify(clauses, n, steps)
        cnf, cert_file = tmp_path / f"{name}.cnf", tmp_path / f"{name}.steps"
        write_dimacs(clauses, n, cnf)
        cert_file.write_text(steps_text(cert))
        done = subprocess.run([str(PNPCHECK), str(cnf), str(cert_file)],
                              capture_output=True, text=True)
        assert done.returncode == 0 and "ACCEPT" in done.stdout, (name, done.stdout)


# --------------------------------------------------------------------------------- CLI

def run_cli(*args):
    import sys
    return subprocess.run([sys.executable, "-m", "pnp_lab.cli", *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


def test_cli_verify_and_convert(tmp_path):
    cnf, lrat = tmp_path / "f.cnf", tmp_path / "p.lrat"
    out, lean = tmp_path / "c.json", tmp_path / "c.steps"
    write_dimacs(XOR2, 2, cnf)
    lrat.write_text("5 1 0 1 2 0\n6 0 5 3 4 0\n")
    done = run_cli("verify-lrat", cnf, "--lrat", lrat)
    assert done.returncode == 0 and "UNSAT" in done.stdout
    done = run_cli("lrat-to-resolution", cnf, "--lrat", lrat, "--out", out, "--lean-steps", lean)
    assert done.returncode == 0, done.stderr
    assert run_cli("verify-resolution", cnf, "--proof", out).returncode == 0
    assert lean.read_text().splitlines()[-1].startswith("r ")


@pytest.mark.parametrize("command", ["verify-lrat", "lrat-to-resolution"])
@pytest.mark.parametrize("text", ["5 1 0 1 0\n", "5 1 0 -1 2 0\n", "garbage\n", "\xff"])
def test_cli_rejects_without_traceback(tmp_path, command, text):
    cnf, lrat, out = tmp_path / "f.cnf", tmp_path / "p.lrat", tmp_path / "c.json"
    write_dimacs(XOR2, 2, cnf)
    lrat.write_bytes(text.encode("latin-1"))
    done = run_cli(command, cnf, "--lrat", lrat, "--out", out) if command != "verify-lrat" \
        else run_cli(command, cnf, "--lrat", lrat)
    assert done.returncode == 2
    assert "Traceback" not in done.stderr and "invalid LRAT proof" in done.stderr
    assert not out.exists()


CPP = ROOT / "build" / "pnp_cpp"


@pytest.mark.skipif(not (CPP.exists() and PNPCHECK.exists()),
                    reason="needs build/pnp_cpp and the Lean checker")
def test_cdcl_certificate_round_trip_at_scale(tmp_path):
    """A C++ CDCL refutation (DAG-like) -> LRAT with deletions -> resolution, checked by
    the reference LRAT checker, the Python checker and the Lean checker."""
    from pnp_lab.cpp_certificates import solve_cpp

    for seed in range(20):
        clauses = random_k_sat(100, 431, 3, seed=seed)
        result = solve_cpp(CPP, clauses, 100, algorithm="cdcl")
        if result["status"] == "UNSAT":
            break
    else:
        pytest.fail("no UNSAT formula found")
    steps = parse_lrat(resolution_to_lrat(clauses, 100, result["proof"], with_deletions=True))
    assert check_lrat(clauses, 100, steps)
    cert, stats = convert_and_verify(clauses, 100, steps)
    assert stats.deletions > 0 and len(cert) == len(result["proof"])
    cnf, cert_file = tmp_path / "f.cnf", tmp_path / "c.steps"
    write_dimacs(clauses, 100, cnf)
    cert_file.write_text(steps_text(cert))
    done = subprocess.run([str(PNPCHECK), str(cnf), str(cert_file)], capture_output=True, text=True)
    assert done.returncode == 0 and "ACCEPT" in done.stdout
