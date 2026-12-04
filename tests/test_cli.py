import sys

import pytest

from pnp_lab.cli import main
from pnp_lab.dimacs import write_dimacs


def run_cli(monkeypatch, capsys, args):
    monkeypatch.setattr(sys, "argv", ["pnp-lab", *args])
    main()
    return capsys.readouterr().out


def test_solve_cli_prints_sat_model(monkeypatch, capsys, tmp_path):
    formula = tmp_path / "sat.cnf"
    write_dimacs([(1, -2)], 2, formula)

    output = run_cli(monkeypatch, capsys, ["solve", str(formula)])

    assert "Status: SAT" in output
    assert "Assignment:" in output
    assert "Decisions:" in output
    assert "Propagations:" in output


def test_solve_cli_prints_unsat(monkeypatch, capsys, tmp_path):
    formula = tmp_path / "unsat.cnf"
    write_dimacs([(1,), (-1,)], 1, formula)

    output = run_cli(monkeypatch, capsys, ["solve", str(formula)])

    assert "Status: UNSAT" in output
    assert "Assignment:" not in output


def test_solve_cli_reports_unknown_when_budget_is_exhausted(
    monkeypatch, capsys, tmp_path
):
    formula = tmp_path / "unknown.cnf"
    write_dimacs(
        [(1, 2), (-1, 2), (1, -2), (-1, -2)],
        2,
        formula,
    )

    output = run_cli(
        monkeypatch, capsys,
        ["solve", str(formula), "--max-decisions", "0"],
    )

    assert "Status: UNKNOWN" in output
    assert "Assignment:" not in output

def test_benchmark_cli_writes_csv(monkeypatch, capsys, tmp_path):
    output = tmp_path / "benchmark.csv"
    run_cli(
        monkeypatch, capsys,
        ["benchmark", "--vars", "5,6", "--ratio", "2", "--k", "3",
         "--seed", "11", "--family", "planted", "--repeats", "1",
         "--out", str(output)],
    )
    assert output.exists()
    content = output.read_text(encoding="utf-8")
    assert "model_verified" in content
    assert "SAT" in content


def test_verify_resolution_cli_accepts_certificate(monkeypatch, capsys, tmp_path):
    import json

    formula = tmp_path / "unsat.cnf"
    proof = tmp_path / "proof.json"
    write_dimacs([(1,), (-1,)], 1, formula)
    proof.write_text(
        json.dumps({
            "steps": [
                {"kind": "input", "clause": 0},
                {"kind": "input", "clause": 1},
                {"kind": "resolve", "left": 0, "right": 1, "pivot": 1},
            ]
        }),
        encoding="utf-8",
    )

    output = run_cli(
        monkeypatch, capsys,
        ["verify-resolution", str(formula), "--proof", str(proof)],
    )

    assert "UNSAT: valid resolution refutation certificate" in output


@pytest.mark.parametrize(
    "payload",
    [
        "{ invalid json",
        "[]",
        '{"steps": {}}',
        '{"steps": [], "unexpected": true}',
        '{"steps": [], "steps": []}',
        '{"steps": [{"kind": "input", "kind": "resolve", "clause": 0}]}',
    ],
)
def test_verify_resolution_cli_rejects_malformed_json(
    monkeypatch, capsys, tmp_path, payload
):
    formula = tmp_path / "unsat.cnf"
    proof = tmp_path / "proof.json"
    write_dimacs([(1,), (-1,)], 1, formula)
    proof.write_text(payload, encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        run_cli(
            monkeypatch, capsys,
            ["verify-resolution", str(formula), "--proof", str(proof)],
        )

    assert exc.value.code == 2
    assert "invalid resolution certificate" in capsys.readouterr().err
