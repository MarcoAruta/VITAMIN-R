"""Independent small-CGS oracle for multiagent memoryless NatATL.

Run from the VITAMIN repository root:
    python natatl_multiagent_oracle_test.py

Fragment checked: total deterministic CGSs, actions I/A, one proposition p,
coalitions of 1-3 agents, bounds |C| and |C|+1, temporal F/G,
plus Boolean composition and one nested modality.
"""

from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from model_checker.algorithms.explicit.NatATL.Memoryless.NatATL import (
    model_checking,
)

ACTIONS = ("I", "A")


def oracle(transitions, p_states, coalition, bound, operator="F", target=None):
    """Brute-force semantic policies, without VITAMIN generation or pruning.

    For k <= |coalition|+1, any relevant policy can be represented by
    a constant action (cost 1) or a p/otherwise policy (cost 2).
    The opponent's actions are universally quantified at every state.
    """
    names = tuple(transitions)
    n_agents = len(next(iter(next(iter(transitions.values())))))
    universe = set(names)
    target = set(p_states if target is None else target)
    assert target <= universe
    assert coalition and len(set(coalition)) == len(coalition)
    assert all(1 <= a <= n_agents for a in coalition)
    assert operator in {"F", "G"}

    # Enumerate *semantic* policies as state-action tables, not guard strings.
    # A state policy is determined by its action when p holds and otherwise.
    per_agent = []
    for _agent in coalition:
        distinct = {}
        for on_p, otherwise in product(ACTIONS, repeat=2):
            choices = tuple(
                on_p if state in p_states else otherwise for state in names
            )
            cost = 1 if len(set(choices)) == 1 else 2
            distinct[choices] = min(distinct.get(choices, cost), cost)
        per_agent.append(tuple(distinct.items()))

    result = set()
    for selected in product(*per_agent):
        if sum(cost for _policy, cost in selected) > bound:
            continue

        policies = [policy for policy, _cost in selected]
        successors = {}
        for index, state in enumerate(names):
            successors[state] = {
                destination
                for joint, destination in transitions[state].items()
                if all(
                    joint[agent - 1] == policies[i][index]
                    for i, agent in enumerate(coalition)
                )
            }
            assert successors[state], (state, coalition, selected)

        # Independent universal CTL fixpoints on the pruned graph.
        current = set() if operator == "F" else universe.copy()
        while True:
            ax = {
                state for state in names
                if successors[state] <= current
            }
            updated = (target | ax) if operator == "F" else (target & ax)
            if updated == current:
                break
            current = updated
        result |= current

    return result


def to_cgs(transitions, p_states):
    names = list(transitions)
    n_agents = len(next(iter(next(iter(transitions.values())))))
    rows = []
    for state in names:
        cells = [[] for _ in names]
        for joint, destination in transitions[state].items():
            cells[names.index(destination)].append("|".join(joint))
        rows.append(" ".join(",".join(cell) if cell else "0" for cell in cells))

    return "\n".join([
        "Transition", *rows,
        "Name_State", " ".join(names),
        "Initial_State", names[0],
        "Atomic_propositions", "p",
        "Labelling", *("1" if state in p_states else "0" for state in names),
        "Number_of_agents", str(n_agents), "",
    ])


def assert_states(path, formula, expected, label):
    output = model_checking(formula, str(path))
    assert "error" not in output, (label, formula, output)
    actual = set(output["Satisfying States"])
    assert actual == expected, (label, formula, actual, expected)
    assert output["Satisfiability"] is ("s0" in expected), (
        label, formula, output
    )
    return output


def check_case(path, transitions, p_states, label):
    path.write_text(to_cgs(transitions, p_states), encoding="utf-8")
    n_agents = len(next(iter(next(iter(transitions.values())))))
    universe = set(transitions)

    if n_agents == 2:
        coalitions = [(1,), (2,), (1, 2)]
    elif n_agents == 3:
        coalitions = [(1,), (3,), (1, 3), (1, 2, 3)]
    else:
        raise AssertionError("This test is for 2 and 3 agents")

    for coalition in coalitions:
        csv = ",".join(map(str, coalition))
        for bound in (len(coalition), len(coalition) + 1):
            for operator in ("F", "G"):
                formula = f"<{{{csv}}},{bound}>{operator} p"
                expected = oracle(
                    transitions, p_states, coalition, bound, operator
                )
                assert_states(path, formula, expected, label)

    # Independent strategic quantifiers under Boolean connectives.
    c1 = oracle(transitions, p_states, (1,), 1, "F")
    c2 = oracle(transitions, p_states, (2,), 1, "G")
    assert_states(
        path, "(!(<{1},1>F p) && <{2},1>G p)",
        (universe - c1) & c2, label,
    )

    # Nested modalities: inner satisfaction is computed first.
    inner = oracle(transitions, p_states, (1,), 1, "F")
    outer = oracle(
        transitions, p_states, (1, 2), 2, "F",
        target=universe - inner,
    )
    assert_states(path, "<{1,2},2>F (!(<{1},1>F p))", outer, label)


def main():
    with TemporaryDirectory() as directory:
        directory = Path(directory)
        pairs = tuple(product(ACTIONS, repeat=2))
        targeted = {
            "s0": {
                joint: ("s1" if joint == ("A", "I") else "s0")
                for joint in pairs
            },
            "s1": {joint: "s1" for joint in pairs},
        }
        check_case(directory / "targeted.txt", targeted, {"s1"}, "targeted")
        assert oracle(targeted, {"s1"}, (1,), 1) == {"s1"}
        assert oracle(targeted, {"s1"}, (2,), 1) == {"s1"}
        assert oracle(targeted, {"s1"}, (1, 2), 2) == {"s0", "s1"}
        print("PASS: adversarial choice defeats single agents, but not coalition")

        rng = Random(20261011)
        counts = {}
        for n_agents, n_states, n_models in (
            (2, 2, 6), (2, 3, 4), (3, 2, 4),
        ):
            names = tuple(f"s{i}" for i in range(n_states))
            joints = tuple(product(ACTIONS, repeat=n_agents))
            for case_id in range(n_models):
                transitions = {
                    state: {joint: rng.choice(names) for joint in joints}
                    for state in names
                }
                p_states = {s for s in names if rng.random() < 0.5}
                if not p_states or len(p_states) == n_states:
                    p_states = {names[-1]}
                check_case(
                    directory / f"case_{n_agents}_{n_states}_{case_id}.txt",
                    transitions, p_states,
                    f"agents={n_agents}, states={n_states}, case={case_id}",
                )
            counts[(n_agents, n_states)] = n_models
            print(
                f"PASS: {n_models} random models, "
                f"{n_agents} agents, {n_states} states"
            )

    print("ALL MULTIAGENT INDEPENDENT ORACLE TESTS PASSED!")


if __name__ == "__main__":
    main()
