"""Opt-in, instrumented NatATL API; existing VITAMIN entry points stay compatible."""
from time import perf_counter
from model_checker.algorithms.explicit.NatATL.search_control import SearchOptions, SearchSession, SearchLimit


def model_checking(formula: str, model_path: str, *, semantics: str = "recall",
                   mode: str = "full", options: SearchOptions | None = None,
                   appropriateness: str = "first-match", return_all_states: bool = True, progress=None) -> dict:
    """Check the supplied TXT model. Incompatible inputs raise explicit errors.

    The memoryless and recall modes retain the input snapshot's DIFFERENT
    fallback and appropriateness conventions; equal numerical k is not a
    controlled cross-semantics comparison. Limits return UNKNOWN, not False.
    """
    if semantics not in {"memoryless", "recall"}:
        raise ValueError("semantics must be memoryless or recall")
    if not return_all_states and semantics == "recall":
        raise ValueError("Recall currently computes exact full state sets")
    opts = options or SearchOptions.mode(mode)
    session = SearchSession(opts)
    session.progress = progress
    begin = perf_counter()
    try:
        if semantics == "memoryless":
            from model_checker.algorithms.explicit.NatATL.Memoryless.modal_backend import check_memoryless_formula
            result = check_memoryless_formula(formula, model_path, appropriateness=appropriateness,
                        return_all_states=return_all_states, session=session)
        else:
            from model_checker.parsers.game_structures.cgs import CGS
            from model_checker.algorithms.explicit.NatATL.Recall.recall_compositional import check_compositional_recall
            cgs = CGS()
            cgs.read_file(model_path)
            result = check_compositional_recall(cgs, formula, generator="extended",
                                                complete_supported_grammar=True, session=session)
    except SearchLimit as exc:
        result = {"Satisfiability": None, "Status": "UNKNOWN_LIMIT", "Limit": str(exc),
                  "State Set Complete": False, "Partial Statistics": True, "Search Statistics": session.finish()}
    result["Semantics"] = semantics
    result["Optimization Options"] = opts.as_dict()
    result["Wall Seconds"] = perf_counter() - begin
    result.setdefault("Status", "VERIFIED_TRUE" if result["Satisfiability"] else "VERIFIED_FALSE")
    return result
