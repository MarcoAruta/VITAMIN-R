"""Independent bounded structural oracle for extended Reg(B(Prop)) guards.

Run: python test_recall_full_regex_generation.py
This is an exhaustive grammar audit *up to cost 4*; it does not certify
unbounded enumeration, the complete solver, or unrestricted formula syntax.
"""
from functools import lru_cache
from itertools import product

from model_checker.algorithms.explicit.NatATL.Recall.history_automaton import HistoryRegex
from model_checker.algorithms.explicit.NatATL.Recall.recall_full_regex_generation import (
    boolean_exact_size,
    history_guards_full_exact_cost,
    regex_exact_raw_size,
)
from model_checker.algorithms.explicit.NatATL.Recall.recall_lazy_generation import regex_complexity

ATOMS = ("T", "false", "p", "q")
PROPS = ("p", "q")


@lru_cache(None)
def boolean_ast(n):
    if n == 1:
        return frozenset(("atom", t) for t in ATOMS)
    nodes = {("not", c) for c in boolean_ast(n-1)} if n > 1 else set()
    for left in range(1, n-1):
        for a, b in product(boolean_ast(left), boolean_ast(n-left-1)):
            nodes.update((("and", a, b), ("or", a, b)))
    return frozenset(nodes)


def render_bool(node):
    if node[0] == "atom":
        return node[1]
    if node[0] == "not":
        return "!(" + render_bool(node[1]) + ")"
    return "(" + render_bool(node[1]) + (" && " if node[0] == "and" else " || ") + render_bool(node[2]) + ")"


@lru_cache(None)
def regex_ast(n):
    if n == 1:
        return frozenset(("atom", t) for t in ATOMS)
    nodes = {("bool", b) for b in boolean_ast(n)}
    nodes |= {("star", r) for r in regex_ast(n-1)}
    for left in range(1, n-1):
        for a, b in product(regex_ast(left), regex_ast(n-left-1)):
            nodes.update((("concat", a, b), ("union", a, b)))
    return frozenset(nodes)


def has_initial_tstar(node):
    if node[0] != "concat":
        return False
    return node[1] == ("star", ("atom", "T")) or has_initial_tstar(node[1])


def render_regex(node):
    op = node[0]
    if op == "atom":
        return node[1]
    if op == "bool":
        return "[" + render_bool(node[1]) + "]"
    if op == "star":
        return ("T*" if node[1] == ("atom", "T") else
                "(" + render_regex(node[1]) + ")*")
    return "(" + render_regex(node[1]) + ("." if op == "concat" else "|") + render_regex(node[2]) + ")"


def eval_bool(node, labels):
    op = node[0]
    if op == "atom":
        return node[1] == "T" or (node[1] != "false" and node[1] in labels)
    if op == "not":
        return not eval_bool(node[1], labels)
    if op == "and":
        return eval_bool(node[1], labels) and eval_bool(node[2], labels)
    return eval_bool(node[1], labels) or eval_bool(node[2], labels)


def independent_match(regex, history):
    """Interval DP, independently of HistoryRegex Thompson/NFA."""
    n = len(history)

    @lru_cache(None)
    def spans(node):
        op = node[0]
        if op in ("atom", "bool"):
            if op == "atom":
                matches = lambda labels: eval_bool(node, labels)
            else:
                matches = lambda labels: eval_bool(node[1], labels)
            return frozenset((i, i+1) for i, labels in enumerate(history) if matches(labels))
        if op == "union":
            return spans(node[1]) | spans(node[2])
        if op == "concat":
            return frozenset((a, d) for a, b in spans(node[1]) for c, d in spans(node[2]) if b == c)
        if op == "star":
            closure = {(i, i) for i in range(n+1)}
            one = spans(node[1])
            while True:
                nxt = closure | {(i, k) for i, j in closure for jj, k in one if j == jj}
                if nxt == closure:
                    return frozenset(nxt)
                closure = nxt
        raise AssertionError(op)

    return (0, n) in spans(regex)


valuations = [frozenset(p for p, present in zip(PROPS, flags) if present)
              for flags in product((False, True), repeat=2)]
histories = [tuple(h) for n in range(3) for h in product(valuations, repeat=n)]
for k in range(1, 5):
    raw = {render_regex(t) for t in regex_ast(k)}
    assert raw == set(regex_exact_raw_size(k, PROPS)), k
    # Structural oracle generates raw ASTs independently of the production
    # generator.  The significant metric may reduce a raw pattern's cost,
    # especially when consecutive T* prefixes are present.
    guards_expected = {"T*"} if k == 1 else set()
    for tree in regex_ast(k):
        rendered = render_regex(tree)
        for prefix in (False, True):
            guard = ("T*." if prefix else "") + rendered
            if not prefix and has_initial_tstar(tree):
                # Associative reparenthesization has a cheaper representative.
                continue
            if regex_complexity(guard) == k:
                guards_expected.add(guard)
    guards = list(history_guards_full_exact_cost(k, PROPS))
    assert len(guards) == len(set(guards)), k
    assert set(guards) == guards_expected, (k, sorted(guards_expected-set(guards))[:4], sorted(set(guards)-guards_expected)[:4])
    for g in guards:
        assert regex_complexity(g) == k, (g, k, regex_complexity(g))
    for ast in regex_ast(k):
        r = render_regex(ast)
        for prefix in (False, True):
            monitor = HistoryRegex(("T*." if prefix else "") + r, PROPS)
            for h in histories:
                expected = (any(independent_match(ast, h[i:]) for i in range(len(h)+1))
                            if prefix else independent_match(ast, h))
                assert monitor.matches(h) == expected, (r, h, prefix)
    print(f"PASS: extended Reg(B(Prop)) raw cost={k}; {len(guards)} guards; {len(histories)} histories")

assert "false" in set(history_guards_full_exact_cost(1, PROPS))
assert "T*" in set(history_guards_full_exact_cost(1, PROPS))
assert "T*.false" in set(history_guards_full_exact_cost(1, PROPS))
assert "(false)*" in set(history_guards_full_exact_cost(2, PROPS))
# Parentheses cost zero: (T*.p) must never be priced as raw 4.
assert "(T*.p)" not in set(history_guards_full_exact_cost(4, PROPS))
assert "T*.p" in set(history_guards_full_exact_cost(1, PROPS))
assert "T*.(p.p)" in set(history_guards_full_exact_cost(3, PROPS))
assert HistoryRegex("(false)*", PROPS).matches([])
assert not HistoryRegex("(false)*", PROPS).matches([{"p"}])
assert HistoryRegex("T*.(false)*", PROPS).matches([{"p"}] * 100)
print("PASS: false*, unconditional T*, and 100-state histories")
print("NOTE: this test covers regex enumeration; solver integration is tested separately")
print("ALL EXTENDED RECALL GRAMMAR TESTS PASSED!")
