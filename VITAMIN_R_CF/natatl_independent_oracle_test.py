"""Independent deterministic-CGS oracle for NatATL memoryless F p at k=1,2."""
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from model_checker.algorithms.explicit.NatATL.Memoryless.NatATL import model_checking


def independent_oracle(transitions, p_states, bound):
    """Enumerate total deterministic state policies, not NatATL guard strings."""
    names = list(transitions)
    universe = set(names)
    winners = set()

    for selected in product(*(sorted(transitions[s]) for s in names)):
        policy = dict(zip(names, selected))

        # For the one-proposition fragment with k <= 2:
        # cost 1 = constant action; cost 2 = p/otherwise policy.
        if len(set(selected)) == 1:
            minimum_cost = 1
        elif (
            len({policy[s] for s in p_states}) == 1
            and len({policy[s] for s in universe - p_states}) == 1
        ):
            minimum_cost = 2
        else:
            continue

        if minimum_cost > bound:
            continue

        target = set(p_states)
        while True:
            reached = target | {
                state for state in names
                if transitions[state][policy[state]] in target
            }
            if reached == target:
                break
            target = reached
        winners |= target

    return winners


def to_cgs(transitions, p_states):
    names = list(transitions)
    rows = []
    for state in names:
        cells = [[] for _ in names]
        for action, destination in transitions[state].items():
            cells[names.index(destination)].append(action)
        rows.append(' '.join(','.join(cell) if cell else '0' for cell in cells))

    return '\n'.join([
        'Transition', *rows,
        'Name_State', ' '.join(names),
        'Initial_State', 's0',
        'Atomic_propositions', 'p',
        'Labelling', *('1' if state in p_states else '0' for state in names),
        'Number_of_agents', '1', ''
    ])


def check_case(path, label, transitions, p_states):
    path.write_text(to_cgs(transitions, p_states), encoding='utf-8')
    all_states = set(transitions)
    expected = {}

    for bound in (1, 2):
        formula = f'<{{1}},{bound}>F p'
        output = model_checking(formula, str(path))
        assert 'error' not in output, (label, formula, output)
        expected_states = independent_oracle(transitions, p_states, bound)
        expected[bound] = expected_states
        assert set(output['Satisfying States']) == expected_states, (
            label, formula, output, expected_states, transitions, p_states
        )
        assert output['Satisfiability'] is ('s0' in expected_states)
        if output['Satisfiability']:
            assert output['Witness Complexity'] <= bound
        # Negation must complement the complete state set.
        negated = model_checking(f'!({formula})', str(path))
        assert 'error' not in negated, (label, negated)
        assert set(negated['Satisfying States']) == all_states - expected_states, (
            label, formula, negated
        )

    compound = model_checking('(<{1},1>F p && <{1},2>F p)', str(path))
    assert 'error' not in compound, (label, compound)
    assert set(compound['Satisfying States']) == expected[1] & expected[2], (
        label, compound, expected
    )


with TemporaryDirectory() as temp:
    temp = Path(temp)
    explicit = {
        's0': {'I': 's0', 'a': 's1'},
        's1': {'I': 's1'},
    }
    check_case(temp / 'conditional.txt', 'conditional', explicit, {'s1'})
    assert independent_oracle(explicit, {'s1'}, 1) == {'s1'}
    assert independent_oracle(explicit, {'s1'}, 2) == {'s0', 's1'}
    print('PASS: conditional strategy requires k=2')

    rng = Random(20261009)
    for n in (2, 3):
        names = [f's{i}' for i in range(n)]
        for case_no in range(12):
            transitions = {}
            for state in names:
                transitions[state] = {'I': rng.choice(names)}
                if rng.random() < 0.65:
                    transitions[state]['a'] = rng.choice(names)
            p_states = {s for s in names if rng.random() < 0.5}
            if not p_states or len(p_states) == n:
                p_states = {names[-1]}
            check_case(
                temp / f'random_{n}_{case_no}.txt',
                f'n={n}, case={case_no}',
                transitions,
                p_states,
            )
        print(f'PASS: 12 generated {n}-state models, k=1 and k=2')

print('ALL INDEPENDENT ORACLE REGRESSION TESTS PASSED!')
