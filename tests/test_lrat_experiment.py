"""Phase 9c matrix runner, exercised with a stand-in solver (no CaDiCaL needed)."""
import csv
import os
import stat
import sys
from pathlib import Path

import pytest

from pnp_lab.cpp_certificates import canonical_sha256
from pnp_lab.generator import generate_family
from pnp_lab.lrat_experiment import FIELDS, main, run_matrix, summarize

ROOT = Path(__file__).resolve().parents[1]
FAKE = ROOT / "tests" / "fixtures" / "fake_lrat_solver.py"
PNPCHECK = ROOT / "lean" / ".lake" / "build" / "bin" / "pnpcheck"
CADICAL = os.environ.get("CADICAL")


@pytest.fixture
def fake_solver(tmp_path):
    wrapper = tmp_path / "fake-solver"
    wrapper.write_text(f"#!/bin/sh\nexec {sys.executable} {FAKE} \"$@\"\n")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IEXEC)
    return str(wrapper)


def rows(n=12, count=6, base_seed=4242):
    out = []
    for i in range(count):
        seed = base_seed + i
        m = round(4.26 * n) + 8
        clauses = generate_family("random", n, m, 3, seed)
        out.append({"family": "random", "variables": str(n), "clauses": str(m),
                    "ratio": "4.2600", "k": "3", "instance_index": str(i), "seed": str(seed),
                    "formula_sha256": canonical_sha256(clauses, n), "status": "?"})
    return out


def test_runner_records_every_outcome(fake_solver):
    results = run_matrix(rows(), fake_solver,
                         str(PNPCHECK) if PNPCHECK.exists() else None, jobs=2)
    assert [set(r) for r in results] == [set(FIELDS)] * len(results)
    summary = summarize(results)
    assert summary["rows"] == 6 and summary["unsat"] + summary["sat"] == 6
    assert summary["unsat"] > 0
    assert summary["sat_models_verified"] == summary["sat"]
    assert summary["converted"] == summary["python_accepted"] == summary["unsat"]
    if PNPCHECK.exists():
        assert summary["lean_accepted"] == summary["unsat"]
    # Statuses were unknown ("?"), so every row is a recorded disagreement, never dropped.
    assert summary["status_disagreements"] == 6
    assert all(r["error"] == "" for r in results)


def test_sha_mismatch_is_recorded_not_dropped(fake_solver):
    bad = rows(count=1)
    bad[0]["formula_sha256"] = "0" * 64
    (result,) = run_matrix(bad, fake_solver)
    assert "SHA-256" in result["error"] and result["status"] == ""


def test_cli_writes_csv_and_signals_errors(fake_solver, tmp_path):
    good = rows(count=3)
    for r in good:
        r["status"] = "UNSAT"  # wrong for some rows: disagreement is data, not an error
    src, out = tmp_path / "rows.csv", tmp_path / "out.csv"
    with open(src, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(good[0]))
        writer.writeheader()
        writer.writerows(good)
    assert main(["--solver", fake_solver, "--rows", str(src), "--out", str(out)]) == 0
    with open(out, newline="") as handle:
        written = list(csv.DictReader(handle))
    assert len(written) == 3 and list(written[0]) == list(FIELDS)


@pytest.mark.skipif(not CADICAL, reason="set CADICAL=/path/to/cadical to run")
def test_real_cadical_smoke():
    results = run_matrix(rows(n=60, count=8, base_seed=99), CADICAL,
                         str(PNPCHECK) if PNPCHECK.exists() else None)
    summary = summarize(results)
    assert summary["errors"] == 0 and summary["unsat"] > 0
    assert summary["converted"] == summary["python_accepted"] == summary["unsat"]


def test_compare_detects_verdict_changes(fake_solver, tmp_path):
    from pnp_lab.lrat_experiment import compare
    results = run_matrix(rows(count=4), fake_solver)
    recorded = [{k: str(v) for k, v in r.items()} for r in results]
    same = compare(results, recorded)
    assert same["verdict_mismatches"] == [] and same["different_certificates"] == 0
    recorded[0]["conversion"] = "False"
    recorded[1]["certificate_sha256"] = "x"
    changed = compare(results, recorded)
    assert changed["verdict_mismatches"] == [results[0]["seed"]]
