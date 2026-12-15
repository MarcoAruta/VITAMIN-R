"""Run from VITAMIN root: python test_recall_compositional.py."""
from model_checker.algorithms.explicit.NatATL.Recall.recall_compositional import (
    check_compositional_recall_ast,
    check_compositional_recall,
)

class CGS:
    states = ["s0", "sp", "goal"]
    initial_state = "s0"
    atomic_propositions = ["p", "good"]
    matrix_prop = [[0, 0], [1, 0], [0, 1]]
    graph = [
        [0, "IDLE|B,IDLE|C", 0],
        [0, "IDLE|B,IDLE|C", "A|B,A|C"],
        [0, 0, "IDLE|B,IDLE|C"],
    ]
    def get_number_of_agents(self):
        return 2

cgs = CGS()
def verdict(ast, state="s0"):
    return check_compositional_recall_ast(cgs, ast, initial_state=state)

win = ("<{1},2>F", "good")
unknown = ("<{1},1>F", "good")
assert verdict(win)["Satisfiability"] is True
assert verdict(win)["Complexity Bound"] == 2
assert verdict(unknown)["Satisfiability"] is None
print("PASS: winning strategy and incomplete-fragment exhaustion")

assert verdict(("!", win))["Satisfiability"] is False
assert verdict(("!", unknown))["Satisfiability"] is None
assert verdict(("!", ("!", unknown)))["Satisfiability"] is None
print("PASS: negation never turns unknown into true")

assert verdict(("&&", unknown, "p"))["Satisfiability"] is False
assert verdict(("||", unknown, ("!", "p")))["Satisfiability"] is True
assert verdict(("->", unknown, ("!", "p")))["Satisfiability"] is True
assert verdict(("&&", win, "p"), "sp")["Satisfiability"] is True
print("PASS: strong Kleene Boolean connectives preserve certificates")

nested = ("<{1},1>X", ("<{1},2>F", "good"))
assert verdict(nested)["Satisfiability"] is True
nested_unknown = ("<{1},1>X", ("<{1},1>F", "good"))
assert verdict(nested_unknown)["Satisfiability"] is None
assert verdict(("!", nested_unknown))["Satisfiability"] is None
print("PASS: nested modalities have independent strategic witnesses")

assert verdict(("<{1},2>U", "true", "good"))["Satisfiability"] is True
assert verdict(("<{1},1>W", "true", "false"))["Satisfiability"] is True
print("PASS: binary U/W modalities supported at AST level")

v = verdict(("!", "p"))
assert v["State Verdicts"] == {"s0":"TRUE", "sp":"FALSE", "goal":"TRUE"}
for malformed in ["not_a_prop", ("<{3},2>F", "good"), ("<{1},2>U", "good")]:
    try:
        verdict(malformed)
    except ValueError:
        pass
    else:
        raise AssertionError(f"Malformed AST accepted: {malformed!r}")
print("PASS: per-state certificates and strict malformed-input handling")

# This exercises the actual VITAMIN native parser in the user's Codespace.
parsed = check_compositional_recall(cgs, "<{1},2> F good")
assert parsed["Satisfiability"] is True, parsed
parsed_nested = check_compositional_recall(cgs, "<{1},1> X (<{1},2> F good)")
assert parsed_nested["Satisfiability"] is True, parsed_nested
print("PASS: native NatATL parser connected to recall semantics")
print("ALL RECALL COMPOSITIONAL TESTS PASSED!")
