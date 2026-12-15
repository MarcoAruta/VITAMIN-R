"""RoboCup Example 11 regression for NatATL recall.

Run in VITAMIN's repository root:
    python test_recall_robocup.py

The five rules and their complexity come from Example 11 of
Jamroga, Malvone & Murano, Natural Strategic Ability.
The miniature CGS below is a purpose-built conformance fixture, NOT an
exact transcription of the paper's Figure 5.
"""

from model_checker.algorithms.explicit.NatATL.Recall.history_automaton import (
    HistoryRegex,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_lazy_generation import (
    regex_complexity,
    strategy_cost,
    history_guards_exact_cost,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_product import (
    build_recall_product,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_temporal import (
    states_with_atom,
    check_initial,
)


# 'IDLE' is VITAMIN's canonical spelling for the paper's 'idle'.
RULES = [
    ("T", "run"),
    ("T.T", "run"),
    ("T*.moved.T", "lob"),
    ("T*.stayed.T", "shoot"),
    ("T*", "IDLE"),
]
STRATEGY = {"condition_action_pairs": RULES}
PROPS = {"moved", "stayed", "goal"}

# 1. Significant-pattern complexity, not the length of the history.
costs = [regex_complexity(guard) for guard, _ in RULES]
assert costs == [1, 3, 3, 3, 1], costs
assert strategy_cost(STRATEGY) == 11
print("PASS: RoboCup Example 11 significant-pattern complexity = 11")

# 2. First-matching history regex chooses the appropriate rule.
monitors = [HistoryRegex(guard, PROPS) for guard, _ in RULES]

def select(history):
    for monitor, (_, action) in zip(monitors, RULES):
        if monitor.matches(history):
            return action
    raise AssertionError("Uncovered nonempty history")

histories = [
    ([set()], "run"),
    ([set(), {"moved"}], "run"),
    ([set(), {"stayed"}], "run"),
    ([set(), {"moved"}, set()], "lob"),
    ([set(), {"stayed"}, set()], "shoot"),
    ([set(), set(), set()], "IDLE"),
    ([set()] * 100 + [{"moved"}, set()], "lob"),
    ([set()] * 100 + [{"stayed"}, set()], "shoot"),
    ([set()] * 100, "IDLE"),
]
for history, expected in histories:
    observed = select(history)
    assert observed == expected, (len(history), observed, expected)
print("PASS: first-match selection at lengths 1, 2, 3, 100+")

# The regex language has a canonical parenthesized variant with equal cost.
canonical = set(history_guards_exact_cost(3, ["moved", "stayed"]))
assert "T*.(moved.T)" in canonical
assert "T*.(stayed.T)" in canonical
assert HistoryRegex("T*.(moved.T)", PROPS).matches([set(), {"moved"}, set()])
print("PASS: compatible canonical guards emitted by lazy generator")

# 3. A small RoboCup-inspired, TWO-AGENT game.
# The opponent chooses 'move' or 'stay' on q0; both histories later
# reach the SAME decision state q3. The agent must remember the past.
# q0 --run|move--> q1(moved) --run|stay--> q3
# q0 --run|stay--> q2(stayed) --run|stay--> q3
# q3 --lob|block or shoot|block--> qgoal --IDLE|IDLE--> qgoal
class TinyRoboCupCGS:
    states = ["q0", "q1", "q2", "q3", "qgoal"]
    initial_state = "q0"
    atomic_propositions = ["moved", "stayed", "goal"]
    matrix_prop = [
        [0, 0, 0],
        [1, 0, 0],
        [0, 1, 0],
        [0, 0, 0],
        [0, 0, 1],
    ]
    graph = [
        [0, "run|move", "run|stay", 0, 0],
        [0, 0, 0, "run|stay", 0],
        [0, 0, 0, "run|stay", 0],
        [0, 0, 0, 0, "lob|block,shoot|block"],
        [0, 0, 0, 0, "IDLE|IDLE"],
    ]

    def get_number_of_agents(self):
        return 2

product = build_recall_product(TinyRoboCupCGS(), [1], [STRATEGY])

# Both opponent choices at the start must remain available.
start_choices = {joint for _, joint in product.edges[product.initial]}
assert start_choices == {("run", "move"), ("run", "stay")}, start_choices

# Two copies of q3 have identical CGS state but different automaton memory.
decisions = [node for node in product.successors if node.state == "q3"]
assert len(decisions) == 2, decisions
assert decisions[0].memory != decisions[1].memory
selected_actions = {
    next(iter({joint[0] for _, joint in product.edges[node]}))
    for node in decisions
}
assert selected_actions == {"lob", "shoot"}, selected_actions
print("PASS: same state, distinct recall memories and actions")

# 4. Every infinite execution reaches goal, even with opponent freedom.
goal_nodes = states_with_atom(product, "goal")
assert check_initial(product, "F", goal_nodes) is True
assert check_initial(product, "G", goal_nodes) is False
print("PASS: universal AF goal on the finite product; AG goal is false")
print("ALL ROBOCUP RECALL CONFORMANCE TESTS PASSED!")
