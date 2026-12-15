"""Deterministic total CGS families for ONE-FACTOR diagnostic sweeps.

All agent action alphabets are {IDLE, GO}. Values of k are upper bounds;
only explicitly derived witness upper bounds below are claimed, not minima.
"""
from __future__ import annotations
from itertools import product
from random import Random
from pathlib import Path

FAMILIES = ("easy_positive", "adversarial_trap", "joint_coordination",
            "label_patterns", "equivalent_props", "history_alias", "history_sequence",
            "unreachable_padding")


def generate(family: str, *, states: int = 4, props: int = 2,
             agents: int = 3, seed: int = 0) -> tuple[str, dict]:
    if family not in FAMILIES:
        raise ValueError(f"Unknown family: {family}")
    if states < 4 or props < 1 or not 1 <= agents <= 8:
        raise ValueError("Need states >= 4, props >= 1 and 1 <= agents <= 8")
    if states > 1000 or props > 128:
        raise ValueError("Dense fixture generation is capped at 1000 states and 128 AP; use --cases for larger custom inputs")
    rng = Random(seed)
    goal, trap = states - 1, states - 2
    phases = states - 2
    required = ["GO", "IDLE"] + [rng.choice(("GO", "IDLE")) for _ in range(max(0,phases-2))]
    if family == "history_alias":
        required = ["GO" if i % 2 == 0 else "IDLE" for i in range(phases)]
    ap = ["goal"] + [f"p{i}" for i in range(1, props)]
    labels = []
    for s in range(states):
        if family in {"history_alias", "history_sequence"}:
            bits = [0] * (props - 1)
        elif family == "equivalent_props":
            bits = [s % 2] * (props - 1)
        else:
            bits = [(s >> i) & 1 for i in range(props - 1)]
        labels.append([int(s == goal), *bits])

    def delta(s, joint):
        if s == goal or s == trap:
            return s
        first = joint[0]
        if family == "easy_positive":
            return (s + 1 if s + 1 < trap else goal) if first == "GO" else s
        if family == "adversarial_trap":
            if first == "IDLE":
                return s
            # With >=2 agents, the final agent is an adversarial veto player
            # UNLESS it is explicitly included in the formula's coalition.
            return goal if agents == 1 or joint[-1] == "GO" else trap
        if family == "joint_coordination":
            return (s + 1 if s + 1 < trap else goal) if all(
                x == "GO" for x in joint[:min(3, agents)]) else s
        if family in {"history_alias", "history_sequence"}:
            return (s + 1 if s + 1 < trap else goal) if first == required[s] else trap
        if family == "unreachable_padding":
            # Initial component consists only of s0 and goal; other states are
            # genuinely unreachable. Full-state checking still queries them.
            return goal if s == 0 and first == "GO" else s
        # Nonconstant choices on a chain, matching a labeling-based bit pattern.
        desired = "GO" if (s.bit_count() % 2 == 0) else "IDLE"
        return (s + 1 if s + 1 < trap else goal) if first == desired else trap

    matrix = [[[] for _ in range(states)] for _ in range(states)]
    for s in range(states):
        for joint in product(("IDLE", "GO"), repeat=agents):
            matrix[s][delta(s, joint)].append("|".join(joint))
    rows = [" ".join(",".join(cell) if cell else "0" for cell in row) for row in matrix]
    content = "\n".join([
        "Transition", *rows, "Name_State", " ".join(f"s{i}" for i in range(states)),
        "Initial_State", "s0", "Atomic_propositions", " ".join(ap), "Labelling",
        *(" ".join(map(str, row)) for row in labels), "Number_of_agents", str(agents), "",
    ])
    meta = dict(family=family, states=states, propositions=props, agents=agents, seed=seed,
                labeling_classes=len({tuple(row) for row in labels}),
                joint_profiles=states * 2**agents,
                action_alphabet=["IDLE", "GO"],
                query_scope="all_states", guaranteed_minimum_cost=None)
    if family in {"history_alias", "history_sequence"}:
        # Exact-length T tests select GO at the required positions; IDLE is fallback.
        # For coalition size c, total upper bound is c + this extra guard cost.
        meta["recall_witness_extra_cost_upper_bound"] = sum(2*i+1 for i,a in enumerate(required) if a=="GO")
        meta["required_action_word"] = required
        meta["memoryless_initial_impossible"] = len(set(required)) > 1
    meta["notes"] = {
        "easy_positive": "Large k can be solved by a low-cost constant witness; a control, not high-k hardness evidence.",
        "adversarial_trap": "Other coalition agents except agent 1 are redundant; the final agent can veto. Disable ATL filtering to study failed-candidate reuse.",
        "joint_coordination": "First min(3,n) agents must choose GO together; coalition sweeps intentionally change strategic ability.",
        "label_patterns": "Fixed AP count in state sweeps; labeling-class count is reported separately. No minimal-cost theorem claimed.",
        "equivalent_props": "Extra p_i exactly duplicate the same bit. At props>=2, AP growth adds syntax but no new distinguishing power or cheaper representatives.",
        "history_alias": "All non-goal observations coincide. Alternating finite action word needs recall; no minimum recall-cost claim.",
        "history_sequence": "All non-goal observations coincide. Seeded finite action word; witness bound is an upper bound only.",
        "unreachable_padding": "Added states are unreachable from s0 but not free for the full-state-set query scope.",
    }[family]
    return content, meta


def configurations(preset: str) -> list[dict]:
    base = dict(states=4, props=2, agents=3, coalition=1, k=3, seed=0)
    out = []
    def add(family, axis, **updates):
        out.append(dict(base, family=family, axis=axis, **updates))
    if preset == "smoke":
        for fam in ("easy_positive", "adversarial_trap", "history_alias"):
            add(fam, "smoke", coalition=2, k=3)
        return out
    if preset == "pilot":
        for fam in ("easy_positive", "adversarial_trap", "history_alias", "label_patterns"):
            for k in (2, 3, 4):
                add(fam, "pilot", k=k)
        return out
    if preset in {"k", "suite"}:
        for fam in ("easy_positive", "adversarial_trap", "label_patterns", "history_sequence"):
            for k in (1,2,3,4,5,6,8,10,16,32):
                add(fam, "k", k=k)
    if preset in {"states", "suite"}:
        for fam in ("easy_positive", "label_patterns", "history_sequence", "unreachable_padding"):
            for n in (4,6,10,20,40):
                add(fam, "states", states=n, props=3, k=4)
    if preset in {"props", "suite"}:
        for fam in ("equivalent_props", "label_patterns"):
            for n in (2,3,4,6,8):
                add(fam, "props", props=n, states=6, k=4)
    if preset in {"coalition", "suite"}:
        for fam in ("adversarial_trap", "joint_coordination"):
            for c in (1,2,3):
                add(fam, "coalition", agents=4, coalition=c, k=c+2)
    if not out:
        raise ValueError(f"Unknown preset {preset}")
    return out
