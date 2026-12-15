from pathlib import Path
from tempfile import TemporaryDirectory

from model_checker.algorithms.explicit.NatATL.Recall.recall_product import (
    build_recall_product,
)
from model_checker.parsers.game_structures.cgs import CGS

MODEL = """Transition
IDLE|WAIT IDLE|IDLE IDLE|B 0 0 0
0 0 0 IDLE|IDLE 0 0
0 0 0 IDLE|IDLE 0 0
0 0 0 0 A|IDLE IDLE|IDLE
0 0 0 0 IDLE|IDLE 0
0 0 0 0 0 IDLE|IDLE
Name_State
s0 sp sn sj sg sb
Initial_State
s0
Atomic_propositions
p q good
Labelling
0 0 0
1 0 0
0 0 0
0 1 0
0 0 1
0 0 0
Number_of_agents
2
"""

with TemporaryDirectory() as temp:
    path = Path(temp) / "cgstwo.txt"
    path.write_text(MODEL, encoding="utf-8")
    cgs = CGS()
    cgs.read_file(str(path))

    recall = {"condition_action_pairs": [
        ("T*.p.q", "A"),
        ("T*", "IDLE"),
    ]}
    product = build_recall_product(cgs, [1], [recall])
    assert product.initial.state == "s0"
    assert product.initial in product.successors[product.initial]  # arbitrary loops
    assert len(product.successors) < 20  # finite-state, despite loop

    copies = [node for node in product.successors if node.state == "sj"]
    assert len(copies) == 2, copies
    choices = {
        next(iter({joint[0] for _, joint in product.edges[node]}))
        for node in copies
    }
    assert choices == {"A", "IDLE"}, choices
    targets = [{n.state for n in product.successors[node]} for node in copies]
    assert {frozenset(t) for t in targets} == {frozenset({"sg"}), frozenset({"sb"})}
    assert any(joint[1] == "B" for _, joint in product.edges[product.initial])
    print("PASS: two histories at same state, distinct actions; opponent freedom")

    # Both agents constrained: no opponent B branch remains.
    same = build_recall_product(cgs, [1, 2], [
        {"condition_action_pairs": [("T*", "IDLE")]},
        {"condition_action_pairs": [("T*", "IDLE")]},
    ])
    assert all(joint[1] == "IDLE" for edges in same.edges.values() for _, joint in edges)
    assert all(node.state != "sn" for node in same.successors)
    print("PASS: coalition action filtering, two agents")

    try:
        build_recall_product(cgs, [1], [
            {"condition_action_pairs": [("T*", "FLY")]}
        ])
    except ValueError as exc:
        assert "not enabled" in str(exc), str(exc)
    else:
        raise AssertionError("Unavailable action accepted")
    print("PASS: unavailable action rejected")

print("ALL RECALL PRODUCT TESTS PASSED!")
