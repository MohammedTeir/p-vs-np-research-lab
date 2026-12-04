from pnp_lab.dimacs import read_dimacs, write_dimacs

def test_round_trip(tmp_path):
    path = tmp_path / "formula.cnf"
    clauses = [(1, -2, 3), (-1,), ()]
    write_dimacs(clauses, 3, path)
    assert read_dimacs(path) == (3, clauses)


import pytest


def _write(tmp_path, text):
    path = tmp_path / "f.cnf"
    path.write_text(text, encoding="ascii")
    return path


@pytest.mark.parametrize(
    "text",
    [
        "p cnf 10 1\n1_0 0\n",      # int() accepts underscores; DIMACS does not
        "p cnf 1 1\n+1 0\n",        # explicit plus sign
        "p cnf 1_0 1\n1 0\n",       # underscore in header count
        "p cnf +1 1\n1 0\n",        # plus sign in header count
        "p cnf -1 0\n",             # negative header count
        "px cnf 1 1\n1 0\n",        # malformed header keyword
        "p cnf 1 1\n1.0 0\n",       # non-integer literal
        "p cnf 1 2\n1 0\n-1\n",     # unterminated clause
        "p cnf 1 1\n2 0\n",         # literal out of range
        "1 0\np cnf 1 1\n",         # data before header
    ],
)
def test_rejects_malformed_dimacs(tmp_path, text):
    with pytest.raises(ValueError):
        read_dimacs(_write(tmp_path, text))


def test_comment_lines_may_omit_space(tmp_path):
    path = _write(tmp_path, "comment\nc\np cnf 2 1\nc mid\n1 -2 0\n")
    assert read_dimacs(path) == (2, [(1, -2)])
