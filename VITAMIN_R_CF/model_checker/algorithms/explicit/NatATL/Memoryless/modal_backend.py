
"""Compositional NatATL memoryless backend with state-set semantics."""

from collections.abc import Callable

from model_checker.algorithms.explicit.NatATL.strategy_complexity import (
    individual_complexity,
)

from model_checker.algorithms.explicit.NatATL.Memoryless.lazy_generation import (
    collective_strategies,
)


def universal_temporal_states(
    successors: dict[str, set[str]],
    op: str,
    left: set[str],
    right: set[str] | None = None,
) -> set[str]:
    """Evaluate universal temporal operators over a finite total graph."""

    states = set(successors)

    if not states or any(
        not targets or not targets <= states
        for targets in successors.values()
    ):
        raise ValueError(
            "Temporal evaluation requires a total transition relation"
        )

    if not left <= states or (
        right is not None and not right <= states
    ):
        raise ValueError("Temporal operand references unknown states")

    def ax(target: set[str]) -> set[str]:
        return {
            state
            for state, targets in successors.items()
            if targets <= target
        }

    if op == "X":
        if right is not None:
            raise ValueError("X expects one operand")
        return ax(left)

    if op not in {"F", "G", "U", "W"}:
        raise ValueError(f"Unsupported temporal operator: {op}")

    if (op in {"U", "W"}) != (right is not None):
        raise ValueError(f"Incorrect operands for {op}")

    if op == "F":
        target, invariant, least = left, states, True
    elif op == "G":
        target, invariant, least = set(), left, False
    else:
        target, invariant, least = right, left, op == "U"

    # F and U use least fixpoints.
    # G and W use greatest fixpoints.
    current = set() if least else set(states)

    while True:
        updated = target | (invariant & ax(current))

        if updated == current:
            return updated

        current = updated


def make_modal_backend(cgs, model_path: str, *, appropriateness="first-match",
                       search_options=None, session=None) -> Callable:
    """Run-local exact memoryless backend. Baseline behavior is preserved.

    New reuse is scoped to each modality. Partial root decisions never stand in
    for exact truth sets of nested operands. No cache is global or model-mutable.
    """
    from time import perf_counter
    from model_checker.parsers.game_structures.cgs.semantic_snapshot import prepare_cgs
    from model_checker.algorithms.explicit.NatATL.Memoryless.pruning import compile_memoryless_profile
    from model_checker.algorithms.explicit.NatATL.strategy_errors import InadmissibleStrategy
    from model_checker.algorithms.explicit.NatATL.search_control import SearchSession, atl_winning
    from model_checker.algorithms.explicit.NatATL.counterfactual import (
        BoundedCache, FailureStore, extract_failure, replay_memoryless,
    )
    session = session or SearchSession(search_options)
    options, stats = session.options, session.stats
    snapshot = prepare_cgs(cgs)
    names, states, guard_cache = snapshot.states, set(snapshot.states), {}

    def backend(agents, k, op, left, right, *, needed=None):
        session.check()
        stats["Searches"] += 1
        if type(k) is not int or k < 0 or len(set(agents)) != len(agents):
            raise ValueError("Invalid coalition or complexity bound")
        if any(type(a) is not int or a < 1 or a > snapshot.number_of_agents for a in agents):
            raise ValueError("Invalid coalition agent")
        required_states = states if needed is None else set(needed)
        if not required_states <= states:
            raise ValueError("Unknown requested state")
        if op not in {"X", "F", "G", "U", "W"} or ((op in {"U", "W"}) != (right is not None)):
            raise ValueError("Invalid temporal objective")
        if not set(left) <= states or (right is not None and not set(right) <= states):
            raise ValueError("Unknown temporal operand")
        backend.witnesses = {}
        if options.atl_prefilter:
            begin = perf_counter()
            possible = atl_winning(snapshot, agents, op, left, right)
            stats["ATL Seconds"] += perf_counter() - begin
            stats["ATL Filtered States"] += len(required_states - possible)
            required_states = required_states & possible
        if not required_states:
            return set()
        actions_by_agent = {a: sorted(set().union(*(snapshot.enabled[s][a] for s in names)))
                            for a in agents}
        winners, seen = set(), set()
        failures, cache = FailureStore(op, left, right, session), BoundedCache(session)

        def reject_prefix(assigned, prefix):
            session.check()
            unresolved = required_states - winners
            if not unresolved or any(s not in failures.by_start for s in unresolved):
                return False
            begin = perf_counter()
            stats["Prefix Checks"] += 1
            try:
                selected = compile_memoryless_profile(
                    snapshot, assigned, prefix, appropriateness=appropriateness,
                    guard_cache=guard_cache)
            except InadmissibleStrategy:
                stats["Inadmissible Prefixes Pruned"] += 1
                stats["Prefix Seconds"] += perf_counter() - begin
                return True
            rejected = failures.covers(unresolved, lambda c: replay_memoryless(
                c, snapshot, agents, assigned, selected, session))
            stats["Prefix Seconds"] += perf_counter() - begin
            if rejected:
                stats["Prefixes Pruned"] += 1
            return rejected

        iterator = iter(collective_strategies(
            agents=agents, actions_by_agent=actions_by_agent,
            propositions=snapshot.propositions, bound=k,
            **({"reject_prefix": reject_prefix} if options.prefix_pruning else {}),
        ))
        while True:
            session.check()
            begin = perf_counter()
            try:
                candidate = next(iterator)
            except StopIteration:
                stats["Generation Seconds"] += perf_counter() - begin
                break
            stats["Generation Seconds"] += perf_counter() - begin
            session.candidate()
            begin = perf_counter()
            try:
                selected = compile_memoryless_profile(
                    snapshot, agents, candidate, appropriateness=appropriateness,
                    guard_cache=guard_cache)
            except InadmissibleStrategy:
                stats["Inadmissible Candidates"] += 1
                stats["Validation Seconds"] += perf_counter() - begin
                continue
            stats["Validation Seconds"] += perf_counter() - begin
            stats["Admissible Candidates"] += 1
            signature = tuple(selected[state] for state in names)
            if signature in seen:
                stats["Duplicate Policies Skipped"] += 1
                continue
            seen.add(signature)  # Existing snapshot optimization, in EVERY mode.
            if options.counterexamples:
                begin = perf_counter()
                rejected = failures.covers(required_states - winners, lambda c: replay_memoryless(
                    c, snapshot, agents, agents, selected, session))
                stats["Replay Seconds"] += perf_counter() - begin
                if rejected:
                    stats["Counterexample Rejections"] += 1
                    continue
            begin = perf_counter()
            successors = {s: {t for t, joint in snapshot.outgoing[s]
                              if all(joint[a-1] == action for a, action in zip(agents, selected[s]))}
                          for s in names}
            stats["Product Seconds"] += perf_counter() - begin
            stats["Products Built"] += 1
            stats["Product Nodes Total"] += len(successors)
            stats["Product Nodes Peak"] = max(stats["Product Nodes Peak"], len(successors))
            stats["Product Edges Total"] += sum(map(len, successors.values()))
            cached, key = False, None
            if options.graph_cache:
                begin = perf_counter()
                key = tuple(tuple(sorted(successors[s])) for s in names)
                cached, winning_states = cache.get(key)
                stats["Cache Seconds"] += perf_counter() - begin
            if not cached:
                begin = perf_counter()
                stats["Temporal Checks"] += 1
                winning_states = universal_temporal_states(successors, op, left, right)
                stats["Temporal Seconds"] += perf_counter() - begin
                if options.graph_cache:
                    cache.put(key, frozenset(winning_states))
            if options.counterexamples:
                begin = perf_counter()
                for state in sorted(required_states - winners - set(winning_states)):
                    failures.add(extract_failure(successors, state, op, set(left),
                                                None if right is None else set(right),
                                                set(winning_states)))
                stats["Certificate Seconds"] += perf_counter() - begin
            for state in set(winning_states) - winners:
                backend.witnesses[state] = candidate
            winners.update(winning_states)
            if required_states <= winners:
                break
        return winners
    backend.witnesses, backend.stats, backend.session = {}, stats, session
    return backend



def check_memoryless_formula(
    formula: str,
    model_path: str,
    *, appropriateness="first-match", return_all_states=True, search_options=None, session=None,
) -> dict:
    """Compositional NatATL memoryless verification."""

    from model_checker.algorithms.explicit.NatATL.compositional import (
        MODAL,
        satisfying_states,
    )
    from model_checker.algorithms.explicit.NatATL.natatl_ast import (
        parse_natatl_formula,
    )
    from model_checker.algorithms.explicit.shared.atom_utils import (
        states_where_prop_holds,
    )
    from model_checker.parsers.game_structures.cgs import CGS

    cgs = CGS()
    cgs.read_file(model_path)

    ast = parse_natatl_formula(
        formula,
        cgs.get_number_of_agents(),
    )

    universe = {str(state) for state in cgs.states}

    valuation = {
        str(prop): states_where_prop_holds(cgs, str(prop))
        for prop in cgs.atomic_propositions
    }

    def validate_atoms(node):
        if isinstance(node, str):
            if node.lower() not in ("true", "false") and node not in ("T",) and node not in valuation:
                raise ValueError(f"Unknown atomic proposition: {node}")
        elif isinstance(node, tuple):
            for child in node[1:]:
                validate_atoms(child)
    validate_atoms(ast)
    modal_backend = make_modal_backend(cgs, model_path, appropriateness=appropriateness,
                                       search_options=search_options, session=session)

    root_modal = (isinstance(ast, tuple) and isinstance(ast[0], str)
                  and MODAL.fullmatch(ast[0]))
    if not return_all_states and root_modal:
        # Decide children exactly in the ORIGINAL CGS, then stop only the root search.
        left = satisfying_states(ast[1], universe, valuation, modal_backend)
        right = (satisfying_states(ast[2], universe, valuation, modal_backend)
                 if len(ast) == 3 else None)
        aliases = {"NEXT": "X", "EVENTUALLY": "F", "GLOBALLY": "G", "ALWAYS": "G",
                   "UNTIL": "U", "WEAKUNTIL": "W"}
        op = root_modal.group("op").upper()
        result_states = modal_backend(
            tuple(int(a) for a in root_modal.group("agents").split(",") if a),
            int(root_modal.group("bound")), aliases.get(op, op), left, right,
            needed={str(cgs.initial_state)},
        ) & {str(cgs.initial_state)}
    else:
        result_states = satisfying_states(ast, universe, valuation, modal_backend)

    initial = str(cgs.initial_state)
    satisfied = initial in result_states

    result = {
        "Satisfiability": satisfied,
        "Satisfying States": sorted(result_states),
        "res": "Result: " + ("{" + ", ".join(repr(s) for s in sorted(result_states)) + "}" if result_states else "set()"),
        "Appropriateness": appropriateness,
        "State Set Complete": bool(return_all_states or not root_modal),
        "initial_state": (
            f"Initial state {initial}: {satisfied}"
        ),
    }

    # A top-level strategic modality has a witness
    # for its existential strategy quantifier.
    if (
        isinstance(ast, tuple)
        and ast
        and isinstance(ast[0], str)
        and (match := MODAL.fullmatch(ast[0]))
    ):
        bound = int(match.group("bound"))

        result["Complexity Bound"] = bound
        result["Requested Complexity Bound"] = bound

        if satisfied:
            witness = modal_backend.witnesses.get(initial)

            if witness is None:
                raise AssertionError(
                    "Missing witness for satisfied modality"
                )

            cost = sum(
                individual_complexity(
                    strategy["condition_action_pairs"]
                )
                for strategy in witness
            )

            if cost > bound:
                raise AssertionError(
                    "Witness exceeds complexity bound"
                )

            result["Winning Strategy per agent"] = witness
            result["Witness Complexity"] = cost


    if not result["State Set Complete"]:
        result["Queried States"] = [initial]
        result["Satisfying Queried States"] = result.pop("Satisfying States")
    result["Search Statistics"] = modal_backend.session.finish()
    if modal_backend.session.options.collect_evidence:
        result["Failure Evidence"] = list(modal_backend.session.evidence)
    return result
