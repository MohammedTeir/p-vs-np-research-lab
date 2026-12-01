import sys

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
