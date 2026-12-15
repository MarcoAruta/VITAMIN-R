"""Independent semantic-cost oracle for memoryless NatATL with higher k.

Run in the VITAMIN repository root:
    python natatl_high_k_oracle_test.py

Fragment: complete deterministic CGSs; actions I/A; two Boolean atoms p/q;
modal F/G, 2 or 3 agents, 3 or 4 states, k up to |coalition|+3.
Independent of VITAMIN's strategy generator, complexity calculator and pruning.
"""

from functools import lru_cache
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from model_checker.algorithms.explicit.NatATL.Memoryless.NatATL import model_checking

ACTIONS = ("I", "A")
FULL = 0b1111  # four valuations: (p,q) = 00,01,10,11


def boolean_guard_costs(max_cost):
    """Minimum gate/token count for Boolean truth tables, via independent DP."""
    by_cost = {1: {0b1100, 0b1010}}  # p and q respectively
    minimum = {mask: 1 for mask in by_cost[1]}
    for cost in range(2, max_cost + 1):
        masks = {FULL ^ a for a in by_cost.get(cost - 1, ())}
        for left_cost in range(1, cost - 1):
            right_cost = cost - 1 - left_cost
            for a in by_cost.get(left_cost, ()):
                for b in by_cost.get(right_cost, ()):
                    masks.add(a & b)
                    masks.add(a | b)
        by_cost[cost] = masks
        for mask in masks:
            minimum[mask] = min(cost, minimum.get(mask, cost))
    return minimum


def minimum_policy_cost(policy, valuations, guard_costs, cap):
    """Find minimal first-match decision-list cost for a semantic state policy.

    No NatATL guard strings are enumerated: we use Boolean truth tables and
    recursively cover states with admissible first-match rules. The residual
    states are handled by the mandatory (T, action) default of cost 1.
    """
    n = len(policy)
    all_states = (1 << n) - 1
    matching = {
        mask: sum(1 << i for i, v in enumerate(valuations) if mask & (1 << v))
        for mask in guard_costs
    }
    best = cap + 1

    for fallback in ACTIONS:
        seen = {}

        def visit(covered, spent):
            nonlocal best
            if spent + 1 >= best or spent + 1 > cap:
                return
            if seen.get(covered, cap + 1) <= spent:
                return
            seen[covered] = spent
            if all(policy[i] == fallback for i in range(n)
                   if not (covered & (1 << i))):
                best = min(best, spent + 1)
            for mask, guard_cost in guard_costs.items():
                if spent + guard_cost + 1 >= best or spent + guard_cost + 1 > cap:
                    continue
                newly = matching[mask] & ~covered
                if not newly:
                    continue
                selected = {policy[i] for i in range(n) if newly & (1 << i)}
                if len(selected) == 1:
                    visit(covered | newly, spent + guard_cost)

        visit(0, 0)

    return best


@lru_cache(maxsize=None)
def policies_for(valuations, cap):
    guards = boolean_guard_costs(cap - 1)
    profiles = {}
    for policy in product(ACTIONS, repeat=len(valuations)):
        cost = minimum_policy_cost(policy, valuations, guards, cap)
        if cost <= cap:
            profiles[policy] = cost
    return profiles


def oracle(transitions, p_states, q_states, coalition, k, op, atom):
    """Enumerate state policies and universally quantify the opponent moves."""
    names = tuple(transitions)
    universe = set(names)
    labels = tuple((2 if name in p_states else 0) |
                   (1 if name in q_states else 0) for name in names)
    target = set(p_states if atom == "p" else q_states)
    n_agents = len(next(iter(next(iter(transitions.values())))))
    assert set(coalition) <= set(range(1, n_agents + 1))

    possible = policies_for(labels, k)
    winner_states = set()

    for selected in product(possible.items(), repeat=len(coalition)):
        if sum(cost for _, cost in selected) > k:
            continue
        policies = [policy for policy, _ in selected]
        successors = {}
        for state_i, state in enumerate(names):
            successors[state] = {
                target_state
                for joint, target_state in transitions[state].items()
                if all(joint[agent - 1] == policies[j][state_i]
                       for j, agent in enumerate(coalition))
            }
            assert successors[state], (state, coalition, policies)
        current = set() if op == "F" else universe.copy()
        while True:
            ax = {s for s in names if successors[s] <= current}
            updated = target | ax if op == "F" else target & ax
            if updated == current:
                break
            current = updated
        winner_states.update(current)
        if winner_states == universe:
            break
    return winner_states


def to_cgs(transitions, p_states, q_states):
    names = tuple(transitions)
    n_agents = len(next(iter(next(iter(transitions.values())))))
    rows = []
    for state in names:
        cells = [[] for _ in names]
        for actions, dest in transitions[state].items():
            cells[names.index(dest)].append("|".join(actions))
        rows.append(" ".join(",".join(c) if c else "0" for c in cells))
    return "\n".join([
        "Transition", *rows, "Name_State", " ".join(names),
        "Initial_State", names[0], "Atomic_propositions", "p q",
        "Labelling",
        *(f"{int(s in p_states)} {int(s in q_states)}" for s in names),
        "Number_of_agents", str(n_agents), "",
    ])


def check(path, transitions, p_states, q_states, case_label):
    path.write_text(to_cgs(transitions, p_states, q_states), encoding="utf-8")
    n_agents = len(next(iter(next(iter(transitions.values())))))
    if n_agents == 2:
        requests = [
            ((1,), 3, "F", "p"),
            ((2,), 4, "G", "q"),
            ((1, 2), 4, "F", "p"),
            ((1, 2), 5, "F", "q"),
        ]
    else:
        requests = [
            ((1, 3), 4, "F", "p"),
            ((1, 2, 3), 5, "G", "q"),
        ]

    expectations = {}
    for coalition, k, op, atom in requests:
        agents = ",".join(map(str, coalition))
        formula = f"<{{{agents}}},{k}>{op} {atom}"
        expected = oracle(transitions, p_states, q_states, coalition, k, op, atom)
        output = model_checking(formula, str(path))
        assert "error" not in output, (case_label, formula, output)
        actual = set(output["Satisfying States"])
        assert actual == expected, (case_label, formula, actual, expected)
        assert output["Satisfiability"] is ("s0" in expected), (
            case_label, formula, output
        )
        expectations[formula] = expected

    # Compositional negation over a strategic modality at a higher bound.
    formula = f"!({list(expectations)[-1]})"
    output = model_checking(formula, str(path))
    assert "error" not in output, (case_label, formula, output)
    assert set(output["Satisfying States"]) == set(transitions) - expectations[
        list(expectations)[-1]
    ], (case_label, formula, output)


def main():
    # A deterministic test checks the independent complexity metric itself.
    valuations = (0b00, 0b01, 0b10, 0b11)
    costs = policies_for(valuations, 4)
    assert costs[("I", "I", "I", "I")] == 1
    assert costs[("I", "I", "A", "A")] == 2  # p/otherwise
    assert costs[("I", "A", "I", "A")] == 2  # q/otherwise
    assert costs[("I", "I", "I", "A")] == 4  # p && q / otherwise
    print("PASS: independently computed policy costs 1, 2, and 4")

    rng = Random(20261011)
    scenarios = [(2, 3, 3), (2, 4, 2), (3, 3, 2)]
    with TemporaryDirectory() as folder:
        directory = Path(folder)
        for n_agents, n_states, total in scenarios:
            names = tuple(f"s{i}" for i in range(n_states))
            joints = tuple(product(ACTIONS, repeat=n_agents))
            for case_id in range(total):
                transitions = {
                    state: {joint: rng.choice(names) for joint in joints}
                    for state in names
                }
                labels = {state: rng.randrange(4) for state in names}
                p_states = {s for s in names if labels[s] & 2}
                q_states = {s for s in names if labels[s] & 1}
                check(
                    directory / f"high_k_{n_agents}_{n_states}_{case_id}.txt",
                    transitions, p_states, q_states,
                    f"agents={n_agents}, states={n_states}, case={case_id}",
                )
            print(f"PASS: {total} models, {n_agents} agents, {n_states} states")

    print("ALL HIGH-K INDEPENDENT ORACLE TESTS PASSED!")


if __name__ == "__main__":
    main()
