"""Regression for the VITAMIN NatATL Recall PUBLIC entry point.

Place this file in the repository root and run:
    python test_recall_public_entrypoint.py

Requires the new Recall modules and the existing VITAMIN parser. Does not
modify the PLY parser, transition model, or Memoryless entry point.
"""
from unittest.mock import patch

from model_checker.algorithms.explicit.NatATL.Recall import natatl_recall
from model_checker.engine import execution


class ChoiceCGS:
    states = ["s0", "goal"]
    initial_state = "s0"
    atomic_propositions = ["good"]
    matrix_prop = [[0], [1]]
    graph = [
        ["IDLE|B,IDLE|C", "A|B,A|C"],
        [0, "IDLE|B,IDLE|C,A|B,A|C"],
    ]

    def get_number_of_agents(self):
        return 2


cgs = ChoiceCGS()
original_graph = [row[:] for row in cgs.graph]

# The public core uses the extended Reg(B(Prop)) generator and returns a
# strategy validated against every response of the opponent.
positive = natatl_recall._core_natatl_recall_checking(cgs, "<{1},2> F good")
assert positive["Satisfiability"] is True, positive
assert positive["Search Scope"] == "extended_recall_fragment", positive
assert positive["Winning Strategy per agent"] == [{
    "condition_action_pairs": [("T*", "A"), ("T*", "IDLE")]
}], positive
print("PASS: public Recall core finds a validated strategy via the extended backend")

# A nested modality must NOT be rewritten into a global CTL obligation.
nested = natatl_recall._core_natatl_recall_checking(
    cgs, "<{1},1> X (<{1},2> F good)"
)
assert nested["Satisfiability"] is True, nested
print("PASS: nested strategic formulas are evaluated compositionally")

# The supported extended grammar is exhaustively enumerated at k=1;
# here the sole available fallback (T*, IDLE) cannot reach the goal.
negative = natatl_recall._core_natatl_recall_checking(cgs, "<{1},1> F good")
assert negative["Satisfiability"] is False, negative
assert negative["Status"] == "VERIFIED_FALSE", negative
assert negative["Supported Grammar Complete"] is True, negative
print("PASS: public Recall gives certified False for supported grammar")

# The public VITAMIN signature remains (formula, model_path), and the normal
# execution wrapper supplies the model/formula metadata without a disk fixture.
with patch.object(execution, "load_model_parser", return_value=cgs):
    wrapped = natatl_recall.model_checking("<{1},2> F good", "dummy.txt")
assert wrapped["Satisfiability"] is True, wrapped
assert wrapped["formula"] == "<{1},2> F good", wrapped
assert wrapped["model"] == "dummy.txt", wrapped
print("PASS: standard VITAMIN (formula, model_path) entry-point contract preserved")

# Malformed models are rejected BEFORE strategic search.
bad = ChoiceCGS()
bad.graph = [["IDLE|B", "A|C"], [0, "IDLE|B,IDLE|C,A|B,A|C"]]
with patch.object(natatl_recall, "check_compositional_recall") as search:
    try:
        natatl_recall._core_natatl_recall_checking(bad, "<{1},2> F good")
    except ValueError as exc:
        assert "Incomplete joint-action table" in str(exc), exc
    else:
        raise AssertionError("The public entry point accepted an incomplete CGS")
    search.assert_not_called()
assert cgs.graph == original_graph, "The checker unexpectedly mutated the CGS"
print("PASS: invalid CGS rejected before search; input remains unchanged")
print("ALL RECALL PUBLIC ENTRYPOINT TESTS PASSED!")
