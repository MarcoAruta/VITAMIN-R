"""Reproduce the S4H pre-cost materialization count from its original source.

Example:
  python scripts/audit_s4h_generator.py --source /path/to/S4H/MemorylessNATATL/src/strategies.py

This script uses only function definitions parsed from the supplied source;
it does not import or run the S4H application or any model checker.
The original S4H generator uses random.choice during guard synthesis, so
we fix the PRNG seed for reproducibility.
"""
from __future__ import annotations

import argparse
import ast
import itertools
import json
import random
from pathlib import Path

FUNCTIONS = {
    'generate_conditions',
    'generate_negated',
    'generate_cartesian_products',
    'generate_guarded_action_pairs',
}


def count_from_source(path: Path, seed: int = 1) -> dict:
    source = path.read_text(encoding='utf-8')
    parsed = ast.parse(source, filename=str(path))
    functions = [
        node for node in parsed.body
        if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS
    ]
    found = {node.name for node in functions}
    assert found == FUNCTIONS, f'Missing S4H functions: {FUNCTIONS - found}'
    namespace = {'itertools': itertools, 'random': random}
    code = compile(ast.Module(body=functions, type_ignores=[]), str(path), 'exec')
    exec(code, namespace)

    random.seed(seed)
    k = 4
    props = [f'p{i}' for i in range(8)]
    actions = [['A', 'I'], ['A', 'I']]
    guarded_pairs = namespace['generate_guarded_action_pairs'](
        k, {'actions_1': actions[0], 'actions_2': actions[1]}, actions, props,
    )
    result = {}
    for agent, pairs in guarded_pairs.items():
        distinct_action_rule_pairs = sum(
            1 for x, y in itertools.combinations(pairs, 2)
            if x[1] != y[1]
        )
        # In the actual S4H function this is precisely the list built in
        # filtered_combinations before total_complexity == k is checked.
        per_action = {a: sum(act == a for _, act in pairs) for a in actions[0]}
        assert distinct_action_rule_pairs == per_action['A'] * per_action['I']
        result[agent] = {
            'guarded_action_pairs': len(pairs),
            'per_action': per_action,
            'materialized_two_rule_combinations_before_cost': distinct_action_rule_pairs,
        }
    return {'fixed_random_seed': seed, 'atomic_propositions': 8,
            'coalition_agents': 2, 'actions_per_agent': 2, 'k': k,
            'S4H_intermediate_list_counts': result}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=1)
    args = parser.parse_args()
    result = count_from_source(args.source, args.seed)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
