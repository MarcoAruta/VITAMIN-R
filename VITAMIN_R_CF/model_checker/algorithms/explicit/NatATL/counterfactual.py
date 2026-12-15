"""Sound failure reuse on finite strategy graphs and regular-history monitors.

Certificates are finite ORIGINAL-STATE words or ultimately periodic words.
Recall replay checks (word position, ALL monitor states), not just the CGS
cycle. Partial-profile pruning universally quantifies over every enabled
choice of unassigned coalition agents, existentially over the opponents.
Caches/certificates are owned by ONE fixed modality and model snapshot.
"""
from __future__ import annotations

from collections import OrderedDict, deque
from dataclasses import asdict, dataclass
from math import prod
from time import perf_counter
from typing import Callable, Hashable, Mapping


@dataclass(frozen=True)
class FailureCertificate:
    states: tuple[str, ...]
    loop_start: int | None = None

    def __post_init__(self):
        if not self.states:
            raise ValueError("Empty counterexample")
        if self.loop_start is not None and not 0 <= self.loop_start < len(self.states):
            raise ValueError("Invalid loop entry")

    @property
    def initial(self):
        return self.states[0]

    def as_dict(self):
        return asdict(self)

    def refutes(self, op, left, right=None) -> bool:
        """Check the temporal word, independently of how it was extracted."""
        word = self.states
        if op == "X":
            return self.loop_start is None and len(word) == 2 and word[1] not in left
        if op == "G":
            return self.loop_start is None and word[-1] not in left
        if op == "F":
            return self.loop_start is not None and all(s not in left for s in word)
        if op in {"U", "W"} and right is not None:
            if self.loop_start is not None:
                return op == "U" and all(s not in right for s in word)
            return (word[-1] not in left and word[-1] not in right
                    and all(s not in right for s in word[:-1]))
        return False


def extract_failure(successors: Mapping, start: Hashable, op: str, left: set,
                    right: set | None, winning: set,
                    state_of: Callable = str) -> FailureCertificate:
    """Extract a finite bad prefix or a lasso from a *losing* total graph.

    Graph nodes may include automaton memory. Only after the full graph witness
    has been extracted are nodes projected to original CGS state names.
    """
    if start in winning:
        raise ValueError("Cannot extract a failure from a winning state")
    if start not in successors or any(not ds for ds in successors.values()):
        raise ValueError("Counterexample extraction needs a total graph")
    order = lambda ds: sorted(ds, key=repr)
    if op == "X":
        bad = next(t for t in order(successors[start]) if t not in left)
        certificate = FailureCertificate((state_of(start), state_of(bad)))
    elif op in {"G", "W"}:
        allowed = set(successors) if op == "G" else set(successors) - set(right)
        bad = (set(successors) - left if op == "G"
               else set(successors) - left - set(right))
        parent = {start: None}
        queue = deque([start])
        target = None
        while queue:
            node = queue.popleft()
            if node in bad:
                target = node
                break
            for child in order(successors[node]):
                if child in allowed and child not in parent:
                    parent[child] = node
                    queue.append(child)
        if target is None:
            raise AssertionError("Losing safety/weak-until state has no finite counterexample")
        path = []
        while target is not None:
            path.append(state_of(target))
            target = parent[target]
        certificate = FailureCertificate(tuple(reversed(path)))
    elif op in {"F", "U"}:
        path, positions = [], {}
        node = start
        while node not in positions:
            positions[node] = len(path)
            path.append(node)
            if op == "U" and node not in left and node not in right:
                return FailureCertificate(tuple(state_of(q) for q in path))
            candidates = set(successors[node]) - winning
            if not candidates:
                raise AssertionError("Losing liveness state lacks a losing successor")
            node = order(candidates)[0]
        certificate = FailureCertificate(tuple(state_of(q) for q in path), positions[node])
    else:
        raise ValueError("Unsupported counterexample operator")
    return certificate


def edge_for_all_completions(snapshot, coalition, assigned_agents, actions,
                             source: str, target: str) -> bool:
    """forall unassigned coalition moves, exists opponent move yielding target.

    Rectangular total action tables are validated before this function. Counting
    distinct projections avoids materializing a Cartesian product of opponents.
    """
    remaining = tuple(a for a in coalition if a not in assigned_agents)
    covered = set()
    for dest, joint in snapshot.outgoing[source]:
        if dest == target and all(joint[a - 1] == act for a, act in zip(assigned_agents, actions)):
            covered.add(tuple(joint[a - 1] for a in remaining))
    expected = prod(len(snapshot.enabled[source][a]) for a in remaining)
    return len(covered) == expected


def replay_memoryless(certificate, snapshot, coalition, assigned_agents, selected, session) -> bool:
    session.stats["Replay Calls"] += 1
    word = certificate.states
    for i, source in enumerate(word):
        if i == len(word) - 1 and certificate.loop_start is None:
            return True
        session.check()
        target = word[i + 1] if i + 1 < len(word) else word[certificate.loop_start]
        session.stats["Replay Steps"] += 1
        if not edge_for_all_completions(snapshot, coalition, assigned_agents,
                                        selected[source], source, target):
            return False
    return True


class RecallController:
    """Monitor vector for a validated complete or partial coalition profile."""
    def __init__(self, context, agents, profile):
        from model_checker.parsers.game_structures.cgs.cgs_actions import normalize_action_token
        self.context, self.agents = context, tuple(agents)
        self.monitors, self.spans = [], []
        for strategy in profile:
            begin = len(self.monitors)
            actions = []
            for pattern, action in strategy["condition_action_pairs"]:
                self.monitors.append(context.monitor(pattern))
                actions.append(normalize_action_token(action))
            self.spans.append((begin, len(self.monitors), tuple(actions)))

    def initial(self, state):
        labels = self.context.snapshot.labels[state]
        return tuple(m.step(m.initial, labels) for m in self.monitors)

    def step(self, memory, state):
        labels = self.context.snapshot.labels[state]
        return tuple(m.step(q, labels) for m, q in zip(self.monitors, memory))

    def select(self, memory):
        result = []
        for begin, end, actions in self.spans:
            chosen = next((i for i in range(begin, end)
                           if self.monitors[i].is_accepting(memory[i])), None)
            if chosen is None:
                raise AssertionError("Validated recall profile lacks a matching fallback")
            result.append(actions[chosen - begin])
        return tuple(result)


def replay_recall(certificate, snapshot, coalition, controller, session) -> bool | None:
    """None means a conservative replay cap, NOT a preserved counterexample."""
    session.stats["Replay Calls"] += 1
    word = certificate.states
    memory, index, seen = controller.initial(word[0]), 0, set()
    steps = 0
    while True:
        if index == len(word) - 1 and certificate.loop_start is None:
            return True
        marker = (index, memory)
        if marker in seen:
            return True  # All monitor states and the word phase repeat.
        if steps >= session.options.max_replay_steps:
            session.stats["Replay Inconclusive"] += 1
            return None
        session.check()
        seen.add(marker)
        next_index = index + 1 if index + 1 < len(word) else certificate.loop_start
        source, target = word[index], word[next_index]
        steps += 1
        session.stats["Replay Steps"] += 1
        if not edge_for_all_completions(snapshot, coalition, controller.agents,
                                        controller.select(memory), source, target):
            return False
        memory = controller.step(memory, target)
        index = next_index


def bisimulation_key(successors: Mapping, state_of: Callable, initial: Hashable):
    """Canonical exact strong-bisimulation quotient, preserving original states.

    Only reachable nodes are included. Same keys imply isomorphic labeled
    quotients and equal CTL truth for fixed original-state operands. Action
    names are intentionally omitted AFTER strategies have fixed coalition moves.
    No truncated digest, guessed hash, finite-depth equivalence or CGS-only
    projection is used.
    """
    found, todo = {initial}, [initial]
    while todo:
        for child in successors[todo.pop()]:
            if child not in found:
                found.add(child)
                todo.append(child)
    labels = {node: state_of(node) for node in found}
    ids = {value: i for i, value in enumerate(sorted(set(labels.values())))}
    blocks = {node: ids[labels[node]] for node in found}
    while True:
        signatures = {node: (labels[node], tuple(sorted({blocks[t] for t in successors[node]})))
                      for node in found}
        ordered = sorted(set(signatures.values()))
        numbers = {sig: i for i, sig in enumerate(ordered)}
        refined = {node: numbers[signatures[node]] for node in found}
        stable = len(set(refined.values())) == len(set(blocks.values()))
        blocks = refined
        if stable:
            quotient = [None] * len(ordered)
            for node in found:
                quotient[blocks[node]] = (labels[node], tuple(sorted({blocks[t] for t in successors[node]})))
            return blocks[initial], tuple(quotient)


class FailureStore:
    """Bounded run-local certificates; eviction sacrifices speed, never soundness."""
    def __init__(self, op, left, right, session):
        self.op, self.left, self.right = op, set(left), None if right is None else set(right)
        self.session = session
        self.by_start: dict[str, OrderedDict] = {}

    def add(self, certificate):
        if not certificate.refutes(self.op, self.left, self.right):
            raise AssertionError("Extracted word does not refute the scoped temporal objective")
        bucket = self.by_start.setdefault(certificate.initial, OrderedDict())
        if certificate in bucket:
            return
        bucket[certificate] = None
        self.session.stats["Counterexamples Learned"] += 1
        if len(bucket) > self.session.options.max_certificates:
            bucket.popitem(last=False)
        count = sum(len(b) for b in self.by_start.values())
        self.session.stats["Certificates Retained Peak"] = max(
            self.session.stats["Certificates Retained Peak"], count)
        if self.session.options.collect_evidence and len(self.session.evidence) < 100:
            self.session.evidence.append({"operator": self.op, **certificate.as_dict()})

    def covers(self, starts, replay) -> bool:
        """Every unresolved queried state has at least one preserved bad word."""
        for state in sorted(starts):
            if not any(replay(c) is True for c in self.by_start.get(state, ())):
                return False
        return True


class BoundedCache:
    def __init__(self, session):
        self.session = session
        self.data = OrderedDict()

    def get(self, key):
        if key in self.data:
            self.session.stats["Graph Cache Hits"] += 1
            return True, self.data[key]
        return False, None

    def put(self, key, value):
        self.data[key] = value
        if len(self.data) > self.session.options.max_cache_entries:
            self.data.popitem(last=False)
            self.session.stats["Graph Cache Evictions"] += 1
        self.session.stats["Graph Cache Entries Peak"] = max(
            self.session.stats["Graph Cache Entries Peak"], len(self.data))
