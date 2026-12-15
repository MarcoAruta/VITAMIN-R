#!/usr/bin/env python3
"""One-time, guarded VITAMIN compatibility fix.

Run at the root of vitamin-model-checker:
    python fix_natatl_ltl_wildcard_compat.py

NatATL retains its strict wildcard behavior. LTL explicitly opts into the
historical behavior of preserving wildcard-containing transition cells.
Preflight checks and syntax compilation run BEFORE any file is written.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path.cwd()
MATRIX = ROOT / "model_checker/algorithms/explicit/NatATL/Memoryless/matrix_utils.py"
LTL = ROOT / "model_checker/algorithms/explicit/LTL/pruning.py"


def replace_exact(source: str, old: str, new: str, label: str) -> str:
    n = source.count(old)
    if n != 1:
        raise RuntimeError(f"Refusing to edit {label}: expected one exact match, found {n}")
    return source.replace(old, new, 1)


def patch_matrix(source: str) -> str:
    ast.parse(source)
    source = replace_exact(
        source,
        "    in_place: bool = False,\n) -> list[list]:",
        "    in_place: bool = False,\n    allow_wildcards: bool = False,\n) -> list[list]:",
        "NatATL modify_matrix signature",
    )
    source = replace_exact(
        source,
        '            if isinstance(elem, str) and "*" in elem:\n                raise ValueError(',
        '            if isinstance(elem, str) and "*" in elem:\n'
        '                if allow_wildcards:\n'
        '                    # Preserve wildcard transitions for legacy LTL callers.\n'
        '                    continue\n'
        '                raise ValueError(',
        "NatATL wildcard guard",
    )
    # A precise AST assertion: the strict behavior must remain the default.
    mod = ast.parse(source)
    func = next((n for n in mod.body if isinstance(n, ast.FunctionDef) and n.name == "modify_matrix"), None)
    if func is None or "allow_wildcards" not in [p.arg for p in func.args.kwonlyargs]:
        raise RuntimeError("Cannot validate updated modify_matrix interface")
    default = func.args.kw_defaults[func.args.kwonlyargs.index(next(p for p in func.args.kwonlyargs if p.arg == "allow_wildcards"))]
    if not isinstance(default, ast.Constant) or default.value is not False:
        raise RuntimeError("Strict NatATL default would not be preserved")
    return source


def patch_ltl(source: str) -> str:
    tree = ast.parse(source)
    calls = sorted(
        [n for n in ast.walk(tree) if isinstance(n, ast.Call)
         and isinstance(n.func, ast.Name) and n.func.id == "modify_matrix"],
        key=lambda n: (n.end_lineno, n.end_col_offset), reverse=True,
    )
    if len(calls) != 2 or any(any(k.arg == "allow_wildcards" for k in c.keywords) for c in calls):
        raise RuntimeError(
            "Refusing to edit LTL: expected exactly two original modify_matrix calls "
            "without the new keyword"
        )

    # AST locations in Python use UTF-8 byte columns; for this source all call
    # lines are expected to be ASCII; verify so offsets are unambiguous.
    lines = source.splitlines(keepends=True)
    if any(not lines[c.end_lineno - 1].isascii() for c in calls):
        raise RuntimeError("Unexpected non-ASCII LTL call line")

    for call in calls:
        # Recompute offsets after each insertion in reverse source order.
        lines = source.splitlines(keepends=True)
        close_line = lines[call.end_lineno - 1]
        close_pos = call.end_col_offset - 1
        if close_pos < 0 or close_line[close_pos] != ")":
            raise RuntimeError("Unexpected modify_matrix call ending")
        prefix = close_line[:close_pos]
        if not prefix.strip():
            # Typical multiline call with the ')' on its own line.
            lines.insert(call.end_lineno - 1, prefix + "    allow_wildcards=True,\n")
            source = "".join(lines)
        else:
            # Inline call or closing parenthesis on the final argument line.
            start = sum(len(line) for line in lines[: call.end_lineno - 1]) + close_pos
            before = source[:start].rstrip()
            separator = " " if before.endswith(",") else ", "
            source = source[:start] + separator + "allow_wildcards=True" + source[start:]

    result = ast.parse(source)
    applied = [n for n in ast.walk(result) if isinstance(n, ast.Call)
               and isinstance(n.func, ast.Name) and n.func.id == "modify_matrix"]
    if len(applied) != 2 or any(
        len([k for k in n.keywords if k.arg == "allow_wildcards" and isinstance(k.value, ast.Constant) and k.value.value is True]) != 1
        for n in applied
    ):
        raise RuntimeError("LTL explicit wildcard opt-in verification failed")
    return source


def main() -> None:
    if not MATRIX.is_file() or not LTL.is_file():
        raise RuntimeError("Run this script from the vitamin-model-checker repository root")
    old_m = MATRIX.read_bytes()
    old_l = LTL.read_bytes()
    if b"\r\n" in old_m or b"\r\n" in old_l:
        raise RuntimeError("CRLF detected in target files. Please send their current contents before editing")
    updated_m = patch_matrix(old_m.decode("utf-8"))
    updated_l = patch_ltl(old_l.decode("utf-8"))
    compile(updated_m, str(MATRIX), "exec")
    compile(updated_l, str(LTL), "exec")
    if updated_m == old_m.decode("utf-8") or updated_l == old_l.decode("utf-8"):
        raise RuntimeError("Unexpected unchanged target")
    MATRIX.write_text(updated_m, encoding="utf-8", newline="\n")
    LTL.write_text(updated_l, encoding="utf-8", newline="\n")
    print("OK: NatATL retains strict wildcard checking (default False)")
    print("OK: both LTL calls explicitly preserve wildcard cells")
    print("Changed only:")
    print("  model_checker/algorithms/explicit/NatATL/Memoryless/matrix_utils.py")
    print("  model_checker/algorithms/explicit/LTL/pruning.py")


if __name__ == "__main__":
    main()
