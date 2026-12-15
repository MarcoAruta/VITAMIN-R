#!/usr/bin/env python3
"""Make a real S4H-vs-VITAMIN-R plot ONLY from an existing benchmark results.csv.

Accepts the CSV produced by NatATL_S4H_VITAMINR_Benchmark/compare/runner.py.
No timeouts, uncertified S4H negatives or unmatched instances are converted
into winning performances. All S4H-vs-VITAMIN policy-semantic differences
remain a confounder and must be discussed alongside results.
"""
import argparse
import csv
import json
import math
import statistics
from collections import Counter,defaultdict
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--results',required=True,type=Path,help='merged S4H benchmark results.csv')
    ap.add_argument('--out',required=True,type=Path,help='destination figure PDF')
    args=ap.parse_args()
    with args.results.open(encoding='utf-8-sig',newline='') as fd:
        rows=list(csv.DictReader(fd))
    mandatory={'case_id','repetition','engine','status','wall_seconds'}
    if not rows or not mandatory.issubset(rows[0]):
        raise SystemExit('Not a valid head-to-head comparison CSV with fields: '+', '.join(sorted(mandatory)))
    by=defaultdict(dict)
    for row in rows:
        key=(row['case_id'],row['repetition'])
        if row['engine'] in by[key]:
            raise SystemExit('Duplicated task: '+str((key,row['engine'])))
        by[key][row['engine']]=row
    good=[]
    counter=Counter(x['status'] for x in rows)
    for key,group in by.items():
        s=group.get('s4h');v=group.get('vitamin_full')
        if s is None or v is None: continue
        if s['status']=='LEGACY_REPORTED_TRUE' and v['status']=='VERIFIED_TRUE':
            try:
                a=float(s['wall_seconds']); b=float(v['wall_seconds'])
            except (TypeError,ValueError): continue
            if a>0 and b>0:
                good.append((key,a,b,s.get('family',''),s.get('role','')))
    if not good:
        raise SystemExit('No paired positive S4H/VITAMIN-Full outcomes. Nothing to plot.')
    # Exclude trivial all-goal controls from the headline, keep in raw CSV.
    meaningful=[x for x in good if x[4] != 'trivial_agreement_control']
    subset=meaningful if meaningful else good
    a=[x[1] for x in subset]; b=[x[2] for x in subset]
    ratios=[x/y for x,y in zip(a,b)]
    geomean=math.exp(statistics.mean(math.log(z) for z in ratios))
    args.out.parent.mkdir(parents=True,exist_ok=True)
    fig,ax=plt.subplots(figsize=(5.2,4.5))
    ax.scatter(a,b,s=19,alpha=.68,color='#197e71')
    lo=max(1e-4,min(a+b)*.7);hi=max(a+b)*1.35
    ax.plot([lo,hi],[lo,hi],ls='--',lw=1.2,color='#475569')
    ax.set(xscale='log',yscale='log',xlim=(lo,hi),ylim=(lo,hi),xlabel='S4H legacy wall time (s)',ylabel='VITAMIN-R full wall time (s)',title=f'Common positive witnesses (n={len(subset)})')
    ax.grid(alpha=.22)
    fig.tight_layout()
    fig.savefig(args.out,bbox_inches='tight')
    plt.close(fig)
    report={'results_csv':str(args.results),'total_records':len(rows),
            'paired_positive':len(good),'paired_positive_nontrivial':len(meaningful),
            'plotted_pairs':len(subset),'geometric_s4h_over_vitamin_speedup':geomean,
            's4h_positive':counter.get('LEGACY_REPORTED_TRUE',0),
            'vitamin_positive':counter.get('VERIFIED_TRUE',0),
            'unknown_timeouts':counter.get('UNKNOWN_TIMEOUT',0),
            'warning':'Original S4H uses exact per-agent k and different I semantics; identical formula/k may not give matching policy search space. Only matched positive rows plotted. This cannot alone prove semantic equivalence or full benchmark dominance.'}
    args.out.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
