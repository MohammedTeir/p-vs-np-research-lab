from pnp_lab.dimacs import read_dimacs, write_dimacs

def test_round_trip(tmp_path):
    path = tmp_path / "formula.cnf"
    clauses = [(1, -2, 3), (-1,), ()]
    write_dimacs(clauses, 3, path)
    assert read_dimacs(path) == (3, clauses)
