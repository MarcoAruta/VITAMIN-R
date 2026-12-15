"""Independent finite graph oracles, semantic regression, and mode equivalence.

Agreement with baseline alone is NOT the correctness oracle: dedicated tests
pin late-memory exits, quantifier order, graph labels, and analytical verdicts.
"""
from itertools import product
from random import Random
from types import SimpleNamespace

import pytest

from model_checker.algorithms.explicit.NatATL.counterfactual import (
    FailureCertificate, FailureStore, RecallController, bisimulation_key,
    extract_failure, replay_recall, replay_memoryless, edge_for_all_completions,
)
from model_checker.algorithms.explicit.NatATL.search_control import (
    SearchOptions, SearchSession, atl_winning,
)
from model_checker.algorithms.explicit.NatATL.optimized import model_checking
from model_checker.algorithms.explicit.NatATL.Memoryless.modal_backend import universal_temporal_states
from model_checker.algorithms.explicit.NatATL.Recall.recall_context import RecallContext
from model_checker.algorithms.explicit.NatATL.Recall.recall_product import build_validated_recall_product
from model_checker.algorithms.explicit.NatATL.Recall.recall_temporal import check_initial
from model_checker.parsers.game_structures.cgs import CGS
from model_checker.tests.helpers.synthetic_models import build_cgs_model_content

MODES = ("baseline", "cache", "cex", "combined", "full")


def make_game(tmp_path, nstates, nagents, delta, labels=None, name="case"):
    rows = [[[] for _ in range(nstates)] for _ in range(nstates)]
    for state in range(nstates):
        for joint in product(("IDLE", "GO"), repeat=nagents):
            rows[state][delta(state, joint)].append("|".join(joint))
    rows = [[",".join(cell) if cell else "0" for cell in row] for row in rows]
    props = ["goal", "p"]
    labels = labels or [[int(i == nstates-1), i % 2] for i in range(nstates)]
    path = tmp_path / (name + ".txt")
    path.write_text(build_cgs_model_content(rows, [f"s{i}" for i in range(nstates)],
                   "s0", [[str(v) for v in row] for row in labels], nagents, props))
    cgs = CGS(); cgs.read_file(str(path))
    return cgs, str(path)


def rules(*pairs):
    return {"condition_action_pairs": list(pairs)}


def negative_game(tmp_path):
    # Agent 3 can veto GO; agent 2 is behaviorally irrelevant. Goal is reachable
    # in the original graph, hence the existing reachability shortcut cannot help.
    def delta(s, a):
        if s:
            return s
        if a[0] == "IDLE":
            return 0
        return 2 if a[2] == "GO" else 1
    return make_game(tmp_path, 3, 3, delta, [[0,0],[0,0],[1,1]])


def test_failure_extraction_exhaustive_two_state_graphs():
    states = {"a", "b"}
    subsets = [set(), {"a"}, {"b"}, states]
    for ra, rb in product(subsets[1:], repeat=2):
        graph = {"a": ra, "b": rb}
        for op in ("X", "F", "G", "U", "W"):
            for left in subsets:
                for right in (subsets if op in {"U", "W"} else [None]):
                    winners = universal_temporal_states(graph, op, left, right)
                    for start in states - winners:
                        c = extract_failure(graph, start, op, left, right, winners)
                        assert c.refutes(op, left, right)
                        for a, b in zip(c.states, c.states[1:]):
                            assert b in graph[a]
                        if c.loop_start is not None:
                            assert c.states[c.loop_start] in graph[c.states[-1]]


def test_bisimulation_key_preserves_labels_and_ignores_redundant_memory():
    plain = {0: {0, 1}, 1: {1}}
    # Two reachable copies of original-state a are strongly bisimilar.
    split = {"x": {"y", "z"}, "y": {"x", "z"}, "z": {"z"}}
    assert bisimulation_key(plain, lambda n: ("a", "b")[n], 0) == bisimulation_key(
        split, lambda n: "b" if n == "z" else "a", "x")
    assert bisimulation_key(plain, lambda n: ("a", "b")[n], 0) != bisimulation_key(
        plain, lambda n: ("a", "wrong")[n], 0)


def test_bisimulation_key_is_not_cgs_projection():
    # Same projected edges a->a, a->b but only the second product can stay at a.
    exit_graph = {0: {1}, 1: {2}, 2: {2}}
    loop_graph = {0: {0, 1}, 1: {1}}
    key1 = bisimulation_key(exit_graph, lambda n: "b" if n == 2 else "a", 0)
    key2 = bisimulation_key(loop_graph, lambda n: "b" if n == 1 else "a", 0)
    assert key1 != key2


def test_recall_lasso_replay_detects_late_memory_exit(tmp_path):
    cgs, _ = make_game(tmp_path, 2, 1,
        lambda s, a: 1 if s == 1 or a[0] == "GO" else 0, [[0,0],[1,0]])
    context = RecallContext(cgs)
    profile = [rules(("(T.T.T.T)", "GO"), ("T*", "IDLE"))]
    controller = RecallController(context, [1], profile)
    session = SearchSession(SearchOptions.mode("cex"))
    c = FailureCertificate(("s0",), 0)
    assert replay_recall(c, context.snapshot, [1], controller, session) is False
    assert session.stats["Replay Steps"] == 4
    model = build_validated_recall_product(cgs, [1], profile, context=context)
    assert check_initial(model, "F", {q for q in model.successors if q.state == "s1"})


def test_replay_cap_is_unknown_not_rejection(tmp_path):
    cgs, _ = make_game(tmp_path, 2, 1,
        lambda s, a: 1 if s == 1 or a[0] == "GO" else 0, [[0,0],[1,0]])
    context = RecallContext(cgs)
    controller = RecallController(context, [1], [rules(("(T.T.T.T)","GO"),("T*","IDLE"))])
    session = SearchSession(SearchOptions.mode("cex", max_replay_steps=2))
    assert replay_recall(FailureCertificate(("s0",),0), context.snapshot, [1], controller, session) is None
    assert session.stats["Replay Inconclusive"] == 1


def test_partial_profile_quantifies_unassigned_agents_universally(tmp_path):
    cgs, _ = make_game(tmp_path, 2, 2,
        lambda s,a: 1 if s == 1 or a[1] == "GO" else 0, [[0,0],[1,0]])
    context = RecallContext(cgs)
    assert not edge_for_all_completions(context.snapshot, [1,2], [1], ["IDLE"], "s0","s0")
    controller = RecallController(context, [1], [rules(("T*","IDLE"))])
    assert replay_recall(FailureCertificate(("s0",),0), context.snapshot, [1,2],
                         controller, SearchSession()) is False
    # When agent 2 is an opponent, an IDLE response really does preserve the loop.
    assert replay_recall(FailureCertificate(("s0",),0), context.snapshot, [1],
                         controller, SearchSession()) is True


@pytest.mark.parametrize("semantics", ["memoryless", "recall"])
@pytest.mark.parametrize("mode", MODES)
def test_a_losing_candidate_never_means_formula_false(tmp_path, semantics, mode):
    _, path = make_game(tmp_path, 2, 1, lambda s,a: int(s == 1 or a[0] == "GO"), [[0,0],[1,0]])
    answer = model_checking("<{1},2>F goal", path, semantics=semantics, mode=mode)
    assert answer["Satisfiability"] is True
    assert answer["Witness Complexity"] <= 2


@pytest.mark.parametrize("semantics", ["memoryless", "recall"])
def test_prefix_pruning_really_avoids_profile_generation(tmp_path, semantics):
    _, path = negative_game(tmp_path)
    baseline = model_checking("<{1,2},4>F goal", path, semantics=semantics, mode="baseline")
    optimized = model_checking("<{1,2},4>F goal", path, semantics=semantics, mode="full")
    assert baseline["Satisfiability"] is optimized["Satisfiability"] is False
    assert optimized["Search Statistics"]["Prefixes Pruned"] > 0
    assert optimized["Search Statistics"]["Candidates Examined"] < baseline["Search Statistics"]["Candidates Examined"]
    assert optimized["Search Statistics"]["Temporal Checks"] < baseline["Search Statistics"]["Temporal Checks"]


@pytest.mark.parametrize("semantics", ["memoryless", "recall"])
def test_graph_cache_really_reuses_temporal_results(tmp_path, semantics):
    # Every action is legal and has the same destination, but some states lose.
    _, path = make_game(tmp_path, 2, 1, lambda s,a: s, [[0,0],[1,1]])
    if semantics == "recall":
        # F would be eliminated by the inherited unreachable-goal shortcut.
        formula = "<{1},3>X goal"
    else:
        formula = "<{1},2>F goal"
    answer = model_checking(formula, path, semantics=semantics, mode="cache")
    assert answer["Satisfiability"] is False
    assert answer["Search Statistics"]["Graph Cache Hits"] > 0


@pytest.mark.parametrize("semantics", ["memoryless", "recall"])
@pytest.mark.parametrize("seed", range(6))
def test_modes_agree_on_seeded_total_games(tmp_path, semantics, seed):
    rng = Random(seed)
    table = {(s,a): rng.randrange(3) for s in range(3)
             for a in product(("IDLE","GO"), repeat=2)}
    _, path = make_game(tmp_path,3,2,lambda s,a: table[s,a], name=str(seed))
    for op in ("X", "F", "G"):
        formula = f"<{{1}},3>{op} goal"
        answers = [model_checking(formula,path,semantics=semantics,mode=m) for m in MODES]
        assert len({a["Satisfiability"] for a in answers}) == 1
        key = "Satisfying States" if semantics == "memoryless" else "Proven True States"
        assert all(a[key] == answers[0][key] for a in answers)


@pytest.mark.parametrize("semantics", ["memoryless", "recall"])
@pytest.mark.parametrize("formula", ["!<{1},2>F goal", "<{1},2>G (<{2},2>F goal)",
                                     "<{1},2>(p U goal)"])
def test_nested_negation_until_stay_scoped(tmp_path, semantics, formula):
    _, path = make_game(tmp_path, 3, 2,
        lambda s,a: min(2,s+1) if a[0]=="GO" else s)
    answers = [model_checking(formula,path,semantics=semantics,mode=m) for m in MODES]
    assert len({a["Satisfiability"] for a in answers}) == 1
    key = "Satisfying States" if semantics == "memoryless" else "Proven True States"
    assert all(a[key] == answers[0][key] for a in answers)


@pytest.mark.parametrize("semantics", ["memoryless", "recall"])
def test_candidate_limit_does_not_become_false(tmp_path, semantics):
    _, path = negative_game(tmp_path)
    result = model_checking("<{1,2},5>F goal",path,semantics=semantics,
                           options=SearchOptions.mode("baseline", max_candidates=1))
    assert result["Satisfiability"] is None
    assert result["Status"] == "UNKNOWN_LIMIT"


@pytest.mark.parametrize("semantics", ["memoryless", "recall"])
def test_atl_filter_is_only_a_negative_certificate(tmp_path, semantics):
    _, path = negative_game(tmp_path)
    answer = model_checking("<{1,2},4>F goal",path,semantics=semantics,
                           options=SearchOptions.mode("full",atl_prefilter=True))
    assert answer["Satisfiability"] is False
    assert answer["Search Statistics"]["ATL Filtered States"] > 0


def test_bad_certificate_is_not_learned():
    failures = FailureStore("F", {"goal"}, None, SearchSession())
    with pytest.raises(AssertionError):
        failures.add(FailureCertificate(("goal",),0))


def test_incompatible_model_is_not_a_false_answer(tmp_path):
    path = tmp_path / "wrong.txt"
    path.write_text(build_cgs_model_content([["I","I"],["0","I"]], ["s0","s1"],
        "s0", [["0"],["1"]],1,["goal"]))
    with pytest.raises(ValueError, match="Nondeterministic"):
        model_checking("<{1},2>F goal",str(path))


@pytest.mark.parametrize("semantics", ["memoryless", "recall"])
@pytest.mark.parametrize("seed", range(4))
def test_multiactor_prefix_differential_random_games(tmp_path, semantics, seed):
    rng=Random(100+seed)
    table={(s,a):rng.randrange(3) for s in range(3)
           for a in product(("IDLE","GO"),repeat=3)}
    _,path=make_game(tmp_path,3,3,lambda s,a:table[s,a],name=f"multi{seed}")
    for op in ("X","F","G"):
        formula=f"<{{1,2}},4>{op} goal"
        a=model_checking(formula,path,semantics=semantics,mode="baseline")
        b=model_checking(formula,path,semantics=semantics,mode="full")
        assert a["Satisfiability"] is b["Satisfiability"]
        key="Satisfying States" if semantics=="memoryless" else "Proven True States"
        assert a[key]==b[key]


@pytest.mark.parametrize("value", [float("nan"),float("inf"),-1,0,True])
def test_invalid_time_limits_rejected(value):
    with pytest.raises(ValueError):
        SearchOptions(timeout=value)
