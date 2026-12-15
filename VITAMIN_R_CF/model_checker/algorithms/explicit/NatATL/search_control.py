"""Run-local search controls. Resource exhaustion is UNKNOWN, never False."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from time import perf_counter


@dataclass(frozen=True)
class SearchOptions:
    graph_cache: bool = False
    counterexamples: bool = False
    prefix_pruning: bool = False
    atl_prefilter: bool = False
    max_certificates: int = 64
    max_cache_entries: int = 10000
    max_replay_steps: int = 100000
    max_candidates: int | None = None
    timeout: float | None = None
    collect_evidence: bool = False

    def __post_init__(self):
        for key in ("graph_cache", "counterexamples", "prefix_pruning", "atl_prefilter", "collect_evidence"):
            if type(getattr(self, key)) is not bool:
                raise ValueError(f"{key} must be Boolean")
        for key in ("max_certificates", "max_cache_entries", "max_replay_steps"):
            if type(getattr(self, key)) is not int or getattr(self, key) < 1:
                raise ValueError(f"{key} must be a positive integer")
        if self.prefix_pruning and not self.counterexamples:
            raise ValueError("prefix_pruning requires counterexamples")
        if self.max_candidates is not None and (
            type(self.max_candidates) is not int or self.max_candidates < 1
        ):
            raise ValueError("max_candidates must be a positive integer")
        if self.timeout is not None and (type(self.timeout) not in (int, float)
                                         or not isfinite(self.timeout) or self.timeout <= 0):
            raise ValueError("timeout must be positive")

    @classmethod
    def mode(cls, name: str, **overrides) -> "SearchOptions":
        flags = {
            "baseline": {},
            "cache": {"graph_cache": True},
            "cex": {"counterexamples": True},
            "combined": {"graph_cache": True, "counterexamples": True},
            "full": {"graph_cache": True, "counterexamples": True, "prefix_pruning": True},
        }
        if name not in flags:
            raise ValueError(f"Unknown optimization mode: {name}")
        return cls(**(flags[name] | overrides))

    def as_dict(self):
        return asdict(self)


class SearchLimit(RuntimeError):
    def __init__(self, reason: str, statistics: dict):
        super().__init__(reason)
        self.statistics = dict(statistics)


COUNT_KEYS = (
    "Candidates Examined", "Admissible Candidates", "Inadmissible Candidates",
    "Duplicate Policies Skipped", "Temporal Checks", "Products Built",
    "Product Nodes Total", "Product Nodes Peak", "Product Edges Total",
    "Graph Cache Hits", "Graph Cache Entries Peak", "Graph Cache Evictions",
    "Counterexample Rejections", "Counterexamples Learned",
    "Replay Calls", "Replay Steps", "Replay Inconclusive",
    "Prefix Checks", "Prefixes Pruned", "Inadmissible Prefixes Pruned",
    "ATL Filtered States", "Searches", "Certificates Retained Peak",
)
TIME_KEYS = (
    "Generation Seconds", "Validation Seconds", "Product Seconds",
    "Temporal Seconds", "Cache Seconds", "Replay Seconds", "Prefix Seconds",
    "ATL Seconds", "Certificate Seconds", "Search Wall Seconds",
)


def new_statistics() -> dict:
    return {**{k: 0 for k in COUNT_KEYS}, **{k: 0.0 for k in TIME_KEYS}}


def merge_statistics(target: dict, source: dict) -> None:
    for key, value in source.items():
        if not isinstance(value, (int, float)):
            continue
        if key.endswith(" Peak"):
            target[key] = max(target.get(key, 0), value)
        else:
            target[key] = target.get(key, 0) + value


class SearchSession:
    def __init__(self, options: SearchOptions | None = None):
        self.options = options or SearchOptions()
        self.stats = new_statistics()
        self.started = perf_counter()
        self.deadline = None if self.options.timeout is None else self.started + self.options.timeout
        self.evidence: list[dict] = []
        self.progress = None
        self.last_progress = self.started

    def report(self, force=False):
        now = perf_counter()
        if self.progress is not None and (force or now - self.last_progress >= 1.0):
            self.last_progress = now
            self.progress({**self.stats, "Search Wall Seconds": now - self.started})

    def check(self):
        self.report()
        if self.deadline is not None and perf_counter() >= self.deadline:
            raise SearchLimit("TIME_LIMIT", self.stats)

    def candidate(self):
        self.check()
        if (self.options.max_candidates is not None
                and self.stats["Candidates Examined"] >= self.options.max_candidates):
            raise SearchLimit("CANDIDATE_LIMIT", self.stats)
        self.stats["Candidates Examined"] += 1

    def finish(self):
        self.stats["Search Wall Seconds"] = perf_counter() - self.started
        self.report(force=True)
        return dict(self.stats)


def atl_winning(snapshot, agents, op, left, right=None):
    """Unrestricted perfect-information ATL upper bound for a single modality.

    This is NOT used to declare NatATL true. Operands must already be exact
    original-state truth sets (nested modalities are evaluated first).
    """
    universe = set(snapshot.states)
    if op not in {"X", "F", "G", "U", "W"} or ((op in {"U", "W"}) != (right is not None)):
        raise ValueError("Invalid ATL objective")
    if not set(left) <= universe or (right is not None and not set(right) <= universe):
        raise ValueError("Unknown ATL operand state")
    actions = {}
    for state in snapshot.states:
        groups = {}
        for dest, joint in snapshot.outgoing[state]:
            groups.setdefault(tuple(joint[a - 1] for a in agents), set()).add(dest)
        actions[state] = tuple(groups.values())

    def pre(target):
        return {s for s, groups in actions.items() if any(g <= target for g in groups)}

    if op == "X":
        return pre(set(left))
    if op == "F":
        target, invariant, least = set(left), universe, True
    elif op == "G":
        target, invariant, least = set(), set(left), False
    else:
        target, invariant, least = set(right), set(left), op == "U"
    current = set() if least else universe
    while True:
        updated = target | (invariant & pre(current))
        if updated == current:
            return current
        current = updated
