"""NatATL Recall formal-CGS preflight test.

Run in VITAMIN repository root: python test_recall_cgs_semantics.py
"""
from copy import deepcopy

from model_checker.algorithms.explicit.NatATL.Recall.recall_cgs_semantics import (
    validate_recall_cgs_semantics,
)


class CGS:
    states = ["s0", "s1"]
    initial_state = "s0"
    atomic_propositions = ["goal"]
    matrix_prop = [[0], [1]]
    graph = [
        ["IDLE|B,IDLE|C", "A|B,A|C"],
        [0, "IDLE|B,IDLE|C,A|B,A|C"],
    ]

    def get_number_of_agents(self):
        return 2


def modified(row0):
    cgs = CGS()
    cgs.graph = [list(row) for row in CGS.graph]
    cgs.graph[0] = row0
    return cgs


model = CGS()
before = deepcopy(model.graph)
transitions = validate_recall_cgs_semantics(model)
assert len(transitions["s0"]) == 4
assert len(transitions["s1"]) == 4
assert transitions["s0"][("A", "B")] == "s1"
assert transitions["s0"][("IDLE", "C")] == "s0"
assert model.graph == before
print("PASS: deterministic and total two-agent CGS accepted; input unchanged")

# Individual actions A/IDLE and B/C exist, but missing combinations
# cannot be interpreted as a standard total CGS transition function.
try:
    validate_recall_cgs_semantics(modified(["IDLE|B", "A|C"]))
except ValueError as exc:
    assert "Incomplete joint-action table" in str(exc), exc
else:
    raise AssertionError("Accepted missing joint-action combinations")
print("PASS: missing combinations rejected instead of removing opponents")

# The same joint action cannot yield two successors in a deterministic CGS.
try:
    validate_recall_cgs_semantics(modified(["A|B,IDLE|B", "A|B"]))
except ValueError as exc:
    assert "Nondeterministic CGS" in str(exc), exc
else:
    raise AssertionError("Accepted nondeterministic joint-action outcomes")
print("PASS: a joint action with two successors rejected")

for cells, fragment in [
    (["*", "A|B"], "Wildcard"),
    ([0, 0], "Non-total"),
    (["A||C", 0], "Invalid joint-action arity"),
    (["A|B|C", 0], "Invalid joint-action arity"),
    (["ABC", 0], "Invalid compact joint-action arity"),
]:
    try:
        validate_recall_cgs_semantics(modified(cells))
    except ValueError as exc:
        assert fragment in str(exc), (cells, exc)
    else:
        raise AssertionError(f"Accepted malformed CGS row {cells!r}")
print("PASS: wildcard, deadlock and empty action tokens rejected")

print("ALL RECALL CGS SEMANTICS TESTS PASSED!")
