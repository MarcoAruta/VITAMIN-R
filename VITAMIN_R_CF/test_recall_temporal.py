"""Regression tests for temporal fixpoints over an actual recall CGS product."""

from dataclasses import dataclass

from model_checker.algorithms.explicit.NatATL.Recall.recall_product import (
    build_recall_product,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_temporal import (
    check_initial,
    states_with_atom,
    universal_temporal_states,
)


@dataclass
class TinyCGS:
    # As in test_recall_product.py, agent 2 can cause two histories
    # ending at sj, but those histories trigger different agent-1 actions.
    states: tuple[str, ...] = ("s0", "sp", "sn", "sj", "sg", "sb")
    initial_state: str = "s0"
    atomic_propositions: tuple[str, ...] = ("p", "q", "good")
    graph: tuple[tuple[object, ...], ...] = (
        ("IDLE|WAIT", "IDLE|IDLE", "IDLE|B", 0, 0, 0),
        (0, 0, 0, "IDLE|IDLE", 0, 0),
        (0, 0, 0, "IDLE|IDLE", 0, 0),
        (0, 0, 0, 0, "A|IDLE", "IDLE|IDLE"),
        (0, 0, 0, 0, "IDLE|IDLE", 0),
        (0, 0, 0, 0, 0, "IDLE|IDLE"),
    )
    matrix_prop: tuple[tuple[int, ...], ...] = (
        (0, 0, 0),
        (1, 0, 0),
        (0, 0, 0),
        (0, 1, 0),
        (0, 0, 1),
        (0, 0, 0),
    )

    def get_number_of_agents(self) -> int:
        return 2


strategy = {"condition_action_pairs": [
    ("T*.p.q", "A"),
    ("T*", "IDLE"),
]}
product = build_recall_product(TinyCGS(), [1], [strategy])
good = states_with_atom(product, "good")
nodes = set(product.successors)
not_good = nodes - good

copies = [node for node in nodes if node.state == "sj"]
assert len(copies) == 2, copies
sj_to_good = next(n for n in copies if {v.state for v in product.successors[n]} == {"sg"})
sj_to_bad = next(n for n in copies if {v.state for v in product.successors[n]} == {"sb"})

# AX p checks EVERY opponent response, not only a favourable one.
ax_good = universal_temporal_states(product, "X", good)
assert sj_to_good in ax_good
assert sj_to_bad not in ax_good
assert product.initial not in ax_good
print("PASS: AX quantifies universally over opponent choices")

# AF good detects a difference between histories with the same last CGS state.
af_good = universal_temporal_states(product, "F", good)
assert sj_to_good in af_good
assert sj_to_bad not in af_good
assert product.initial not in af_good  # adversarial loop/branch avoiding good
assert check_initial(product, "F", good) is False
assert any(n.state == "sp" for n in af_good)
print("PASS: AF distinguishes histories; initial adversary can avoid goal")

# AG and AU/ W have the standard greatest/least fixpoint semantics.
ag_notgood = universal_temporal_states(product, "G", not_good)
assert sj_to_bad in ag_notgood
assert sj_to_good not in ag_notgood
assert product.initial not in ag_notgood
print("PASS: AG detects paths reaching a bad state")

au = universal_temporal_states(product, "U", not_good, good)
aw = universal_temporal_states(product, "W", not_good, good)
assert au == af_good  # left operand is exactly the complement of good
assert aw == nodes  # at every state not_good OR good; W permits endless not_good
assert sj_to_bad not in au
assert sj_to_bad in aw
print("PASS: AU and AW are distinct (least vs greatest fixpoint)")

# Infinite loops are handled by fixpoints, not by choosing a depth bound.
assert check_initial(product, "W", nodes, set()) is True
assert check_initial(product, "U", nodes, set()) is False
assert check_initial(product, "G", nodes) is True
print("PASS: infinite runs verified without unfolding depth")

# Malformed temporal objectives must be rejected explicitly.
for op, left, right in [
    ("Z", good, None),
    ("U", good, None),
    ("X", good, good),
    ("F", good | {"foreign-state"}, None),
]:
    try:
        universal_temporal_states(product, op, left, right)
    except ValueError:
        pass
    else:
        raise AssertionError(f"Invalid temporal call accepted: {op}")
print("PASS: malformed temporal calls rejected")
print("ALL RECALL TEMPORAL TESTS PASSED!")
