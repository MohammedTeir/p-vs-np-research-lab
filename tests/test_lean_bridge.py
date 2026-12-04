from pnp_lab.certified import solve_with_certificate
from pnp_lab.generator import pigeonhole_cnf
from pnp_lab.lean_bridge import mutations, python_verdict, steps_text


def test_steps_text_format():
    proof = [{"kind": "input", "clause": 0}, {"kind": "input", "clause": 1},
             {"kind": "resolve", "left": 0, "right": 1, "pivot": 1}]
    assert steps_text(proof) == "i 0\ni 1\nr 0 1 1\n"


def test_mutations_are_deterministic_and_mostly_rejected():
    clauses, n = pigeonhole_cnf(4)
    proof = solve_with_certificate(clauses, n).proof
    assert python_verdict(clauses, n, proof)
    first = list(mutations(proof, n, len(clauses), seed=3))
    second = list(mutations(proof, n, len(clauses), seed=3))
    assert first == second
    names = {name for name, _ in first}
    assert {"drop_last", "empty", "negate_pivot", "pivot_out_of_range",
            "input_out_of_range", "append_input", "self_reference"} <= names
    always_invalid = {"empty", "negate_pivot", "pivot_out_of_range", "input_out_of_range",
                      "append_input", "self_reference"}
    for name, candidate in first:
        if name in always_invalid:
            assert not python_verdict(clauses, n, candidate), name
    # The original certificate is not modified by the mutations.
    assert python_verdict(clauses, n, proof)
