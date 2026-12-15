#!/usr/bin/env python3
"""Recalculate recorded campaign aggregates; no solver execution or data writes."""
import csv
import json
import math
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTERNAL = ROOT / 'evidence/internal_natatl_360'
EXTERNAL = ROOT / 'benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark'
AXES = ('agents', 'k', 'pilot', 'props', 'smoke', 'states')
SOLVED = {'VERIFIED_TRUE', 'VERIFIED_FALSE'}


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def gmean(values):
    return math.exp(statistics.mean(math.log(v) for v in values))


def ratio(row):
    return float(row['wall_seconds_baseline']) / float(row['wall_seconds_full'])


def internal():
    raw = read_csv(INTERNAL / 'results_360_original.csv')
    pairs = read_csv(INTERNAL / 'pairs_180_original.csv')
    require(len(raw) == 360 and len(pairs) == 180, 'Unexpected internal row counts')
    lookup = {(r['problem_id'], r['semantics'], r['mode']): r for r in raw}
    require(len(lookup) == 360, 'Duplicate internal run keys')
    require(len({(r['problem_id'], r['semantics']) for r in pairs}) == 180,
            'Duplicate internal pair keys')
    for p in pairs:
        for mode in ('baseline', 'full'):
            r = lookup[p['problem_id'], p['semantics'], mode]
            require(r['status'] == p['status_' + mode], 'Internal status mismatch')
            require(math.isclose(float(r['wall_seconds']), float(p['wall_seconds_' + mode])),
                    'Internal timing mismatch')
    result = {}
    for sem in ('memoryless', 'recall'):
        group = [p for p in pairs if p['semantics'] == sem]
        both = [p for p in group if p['status_baseline'] in SOLVED and p['status_full'] in SOLVED]
        result[sem] = dict(pairs=len(group), baseline_solved=sum(p['status_baseline'] in SOLVED for p in group),
                           full_solved=sum(p['status_full'] in SOLVED for p in group), jointly_solved=len(both),
                           definitive_status_disagreements=sum(p['status_baseline'] != p['status_full'] for p in both),
                           geometric_mean_speedup=gmean([ratio(p) for p in both]))
        if sem == 'recall':
            alias = [p for p in both if p['family'] == 'alias_control']
            result['recall_alias_control'] = dict(jointly_solved=len(alias),
                geometric_mean_speedup=gmean([ratio(p) for p in alias]),
                median_products_baseline=statistics.median(int(p['products_built_baseline']) for p in alias),
                median_products_full=statistics.median(int(p['products_built_full']) for p in alias))
    return result


def external():
    original = [dict(r, campaign=axis) for axis in AXES for r in read_csv(EXTERNAL / 'runs' / axis / 'results.csv')]
    fixed = [dict(r, campaign=axis) for axis in AXES for r in read_csv(EXTERNAL / 'runs_fixed_s4h' / axis / 'results.csv')]
    key = lambda r: (r['campaign'], r['axis'], r['case_id'], r['repetition'])
    groups = {name: {key(r): r for r in original if r['engine'] == name}
              for name in ('s4h', 'vitamin_baseline', 'vitamin_full')}
    require(len(original) == 1458 and len(fixed) == 486, 'Unexpected external row counts')
    require(all(len(g) == 486 for g in groups.values()), 'Unexpected original engine key coverage')
    require(all(r['status'] == 'ERROR' for r in groups['s4h'].values()), 'Unexpected old S4H status')
    require(all(r['engine'] == 's4h' and r['status'] != 'ERROR' for r in fixed), 'Invalid corrected S4H rows')
    corrected = {key(r): r for r in fixed}
    require(len(corrected) == 486 and all(set(g) == set(corrected) for g in groups.values()), 'Unmatched or duplicate external keys')
    groups['s4h'] = corrected
    require(all(r['case_semantic_bound_equivalent'] == 'False' for g in groups.values() for r in g.values()), 'Bridge flags changed; review interpretation')
    full = groups['vitamin_full']
    baseline = groups['vitamin_baseline']
    positive = [(r, full[k]) for k, r in corrected.items() if r['satisfiability'] == 'True' and full[k]['satisfiability'] == 'True']
    speeds = [float(a['wall_seconds']) / float(b['wall_seconds']) for a, b in positive]
    timeout_keys = [k for k, r in corrected.items() if r['status'] == 'UNKNOWN_TIMEOUT']
    full_timeout = sum(r['status'] == 'UNKNOWN_TIMEOUT' for r in full.values())
    return dict(records=3 * len(corrected), original_s4h_startup_errors_excluded=486,
                status_counts={engine: dict(Counter(r['status'] for r in g.values())) for engine, g in groups.items()},
                jointly_positive_pairs=len(positive), full_faster_pairs=sum(s > 1 for s in speeds),
                geometric_mean_speedup=gmean(speeds),
                median_speedup=statistics.median(speeds),
                original_s4h_timeout_outcomes_in_full=dict(Counter(full[k]['status'] for k in timeout_keys)),
                timeout_reduction_percent=100 * (len(timeout_keys) - full_timeout) / len(timeout_keys),
                definitive_vitamin_status_disagreements=sum(baseline[k]['status'] != full[k]['status'] for k in full if baseline[k]['status'] in SOLVED and full[k]['status'] in SOLVED),
                semantic_bound_equivalent=False)


if __name__ == '__main__':
    print(json.dumps({'internal': internal(), 'external': external()}, indent=2, sort_keys=True))
