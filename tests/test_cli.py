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


_VALID_PROOF = (
    '{"steps": [{"kind": "input", "clause": 0}, {"kind": "input", "clause": 1},'
    ' {"kind": "resolve", "left": 0, "right": 1, "pivot": 1}]}'
)


@pytest.mark.parametrize(
    "formula_bytes",
    [
        b"p cnf 1 2\n1 0\n-1\n",          # unterminated clause
        b"p cnf 1 2\n1 0\n-1 0\n\xff\n",  # non-ASCII byte
        b"no header\n",
    ],
)
def test_verify_resolution_cli_reports_malformed_dimacs(
    monkeypatch, capsys, tmp_path, formula_bytes
):
    formula = tmp_path / "bad.cnf"
    formula.write_bytes(formula_bytes)
    proof = tmp_path / "proof.json"
    proof.write_text(_VALID_PROOF, encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        run_cli(monkeypatch, capsys,
                ["verify-resolution", str(formula), "--proof", str(proof)])
    assert exc.value.code == 2
    assert "invalid DIMACS formula" in capsys.readouterr().err


def test_verify_resolution_cli_reports_missing_files(monkeypatch, capsys, tmp_path):
    proof = tmp_path / "proof.json"
    proof.write_text(_VALID_PROOF, encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        run_cli(monkeypatch, capsys,
                ["verify-resolution", str(tmp_path / "missing.cnf"), "--proof", str(proof)])
    assert exc.value.code == 2
    formula = tmp_path / "unsat.cnf"
    write_dimacs([(1,), (-1,)], 1, formula)
    with pytest.raises(SystemExit) as exc:
        run_cli(monkeypatch, capsys,
                ["verify-resolution", str(formula), "--proof", str(tmp_path / "none.json")])
    assert exc.value.code == 2


def test_verify_resolution_cli_rejects_deeply_nested_json(monkeypatch, capsys, tmp_path):
    formula = tmp_path / "unsat.cnf"
    write_dimacs([(1,), (-1,)], 1, formula)
    proof = tmp_path / "deep.json"
    depth = 200_000
    proof.write_text('{"steps": ' + "[" * depth + "]" * depth + "}", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        run_cli(monkeypatch, capsys,
                ["verify-resolution", str(formula), "--proof", str(proof)])
    assert exc.value.code == 2
    assert "invalid resolution certificate" in capsys.readouterr().err


@pytest.mark.parametrize("pivot", ["1.0", "NaN", "Infinity", "true", '"1"', "null"])
def test_verify_resolution_cli_rejects_non_integer_json_numbers(
    monkeypatch, capsys, tmp_path, pivot
):
    formula = tmp_path / "unsat.cnf"
    write_dimacs([(1,), (-1,)], 1, formula)
    proof = tmp_path / "proof.json"
    proof.write_text(_VALID_PROOF.replace('"pivot": 1', f'"pivot": {pivot}'), encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        run_cli(monkeypatch, capsys,
                ["verify-resolution", str(formula), "--proof", str(proof)])
    assert exc.value.code == 2
