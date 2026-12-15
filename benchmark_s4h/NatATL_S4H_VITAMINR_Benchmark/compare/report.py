"""Observed results only; never substitute timeout cap for actual completion time."""
from __future__ import annotations
import argparse,csv,json,math,statistics
from collections import Counter,defaultdict
from pathlib import Path

ENGINES=('s4h','vitamin_baseline','vitamin_full')


def yes(v):return str(v).strip().lower()=='true'

def positive(row):
    if row['engine']=='s4h':return row['status']=='LEGACY_REPORTED_TRUE'
    return row['status']=='VERIFIED_TRUE' and yes(row['satisfiability'])

def reported(row):
    if row['engine']=='s4h':return row['status'] in ('LEGACY_REPORTED_TRUE','LEGACY_REPORTED_FALSE_UNCERTIFIED','LEGACY_EXHAUSTED_NO_WITNESS_UNCERTIFIED','LEGACY_PREFILTER_REJECTED')
    return row['status'] in ('VERIFIED_TRUE','VERIFIED_FALSE')


def create_report(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out=Path(out)
    rows=list(csv.DictReader((out/'results.csv').open(encoding='utf-8',newline='')))
    by=defaultdict(dict)
    for row in rows:
        key=(row['case_id'],row['repetition'])
        if row['engine'] in by[key]:raise ValueError('Duplicate case/engine/repetition: '+str(key))
        by[key][row['engine']]=row
    pairs=[]
    for (case_id,rep),d in sorted(by.items()):
        entry=dict(case_id=case_id,repetition=rep,
                   family=next(iter(d.values()))['family'],
                   role=next(iter(d.values())).get('role','diagnostic_stress'))
        for engine in ENGINES:
            r=d.get(engine)
            for field in ('status','wall_seconds','satisfiability'):
                entry[f'{engine}_{field}']=r.get(field,'') if r else ''
        s=d.get('s4h');f=d.get('vitamin_full');b=d.get('vitamin_baseline')
        entry['s4h_and_full_positive']=bool(s and f and positive(s) and positive(f))
        entry['legacy_disagrees_with_vitamin']=bool(s and f and reported(s) and reported(f) and
              s['satisfiability'] in ('True','False') and
              (yes(s['satisfiability']) != yes(f['satisfiability'])))
        entry['vitamin_definitive_disagreement']=bool(b and f and reported(b) and reported(f) and
              yes(b['satisfiability']) != yes(f['satisfiability']))
        if entry['s4h_and_full_positive']:
            entry['s4h_over_full_speedup']=round(float(s['wall_seconds'])/float(f['wall_seconds']),5)
        else:entry['s4h_over_full_speedup']=''
        pairs.append(entry)
    with (out/'pairs.csv').open('w',encoding='utf-8',newline='') as f:
        keys=list(pairs[0]) if pairs else ['case_id']
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(pairs)
    stats={}
    for engine in ENGINES:
        r=[x for x in rows if x['engine']==engine]
        stats[engine]=dict(total=len(r),positive=sum(positive(x) for x in r),
                           process_finished=sum(reported(x) for x in r),
                           timeout=sum(x['status']=='UNKNOWN_TIMEOUT' for x in r),
                           memory_limit=sum(x['status']=='UNKNOWN_MEMORY_LIMIT' for x in r),
                           error=sum(x['status']=='ERROR' for x in r),
                           status_counts=dict(Counter(x['status'] for x in r)))
    matched=[p for p in pairs if p['s4h_and_full_positive']]
    nontrivial=[p for p in matched if p['role']!='trivial_agreement_control']
    speedups=[float(p['s4h_over_full_speedup']) for p in matched]
    nontrivial_speedups=[float(p['s4h_over_full_speedup']) for p in nontrivial]
    report=dict(record_count=len(rows),paired_problems=len(by),
                s4h_legacy_bound_semantically_equivalent_to_vitamin=False,
                s4h_vs_full_matched_positive_pairs=len(matched),
                s4h_vs_full_nontrivial_positive_pairs=len(nontrivial),
                s4h_vs_full_nontrivial_geometric_speedup=(math.exp(statistics.mean(math.log(x) for x in nontrivial_speedups)) if nontrivial_speedups else None),
                legacy_no_witness_vs_vitamin_positive=sum(1 for d in by.values() if d.get('s4h',{}).get('status') in ('LEGACY_EXHAUSTED_NO_WITNESS_UNCERTIFIED','LEGACY_REPORTED_FALSE_UNCERTIFIED') and d.get('vitamin_full') and positive(d['vitamin_full'])),
                s4h_vs_full_geometric_speedup=(math.exp(statistics.mean(math.log(x) for x in speedups)) if speedups else None),
                vitamin_definitive_disagreements=sum(p['vitamin_definitive_disagreement'] for p in pairs),
                s4h_vs_full_reported_disagreements=sum(p['legacy_disagrees_with_vitamin'] for p in pairs),
                engines=stats,
                caveat='Original S4H per-agent guard-cost and unconditional I differ from VITAMIN collective cost and fallback; comparison is diagnostic, not a certified same-formula complexity speedup.',
                timeout_censoring='UNKNOWN_TIMEOUT means no verdict within the limit; NEVER plot as completed at timeout.',
                note='The published plots do not compare recall versus memoryless as speedup; both sides of comparison are memoryless.')
    (out/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True),encoding='utf-8')
    figdir=out/'figures';figdir.mkdir(exist_ok=True)
    max_t=max((float(x['wall_seconds']) for x in rows),default=1.0)
    fig,axs=plt.subplots(1,2,figsize=(11.5,4.5),sharex=True)
    for engine in ENGINES:
        r=[x for x in rows if x['engine']==engine]
        for ax,predicate in zip(axs,(reported,positive)):
            times=sorted(float(x['wall_seconds']) for x in r if predicate(x))
            # Post-step cumulative count; no artificial completion at timeout.
            x=[max(1e-3,min(times[0]/2,0.05))] if times else [0.001]
            y=[0]
            for t in times:x.append(t);y.append(y[-1]+1)
            x.append(max(max_t,1));y.append(y[-1])
            ax.step(x,y,where='post',label=engine.replace('_',' '),linewidth=1.9)
    for ax,title in zip(axs,('Process finished (S4H status may be uncertified)','Positive verdicts only')):
        ax.set_xscale('log');ax.set_xlim(0.001,max(max_t,1)*1.1)
        ax.set_ylim(0,max(len(rows)//max(len(ENGINES),1),1)*1.08)
        ax.grid(alpha=.25)
        ax.set_title(title,fontsize=10)
        ax.set_xlabel('Wall time (seconds, logarithmic)')
        ax.set_ylabel('Completed cases (count)')
    axs[0].legend(loc='lower right',fontsize=8)
    fig.suptitle('NatATL memoryless: S4H legacy vs VITAMIN-R',fontsize=13)
    fig.tight_layout()
    fig.savefig(figdir/'completion.png',dpi=220,bbox_inches='tight')
    fig.savefig(figdir/'completion.pdf',bbox_inches='tight')
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(6.3,5.1))
    if matched:
        times1=[float(p['s4h_wall_seconds']) for p in matched]
        times2=[float(p['vitamin_full_wall_seconds']) for p in matched]
        ax.scatter(times1,times2,s=45,alpha=.7)
        lo=max(0.001,min(times1+times2)*.7)
        hi=max(times1+times2)*1.35
        ax.plot([lo,hi],[lo,hi],linestyle='--',linewidth=1,label='Equal runtime')
        ax.set_xscale('log');ax.set_yscale('log');ax.set_xlim(lo,hi);ax.set_ylim(lo,hi)
        ax.legend(fontsize=9)
    else:
        ax.text(.5,.5,'No common positive verdicts\nfor a paired timing comparison',
                transform=ax.transAxes,ha='center',va='center')
    ax.set_xlabel('S4H wall time (seconds)')
    ax.set_ylabel('VITAMIN-R full wall time (seconds)')
    ax.set_title('Paired positive cases only (memoryless)')
    ax.grid(alpha=.25)
    fig.tight_layout();fig.savefig(figdir/'paired_positive.png',dpi=220,bbox_inches='tight')
    fig.savefig(figdir/'paired_positive.pdf',bbox_inches='tight');plt.close(fig)
    lines=['# NatATL S4H vs VITAMIN-R results','',f'Records: {len(rows)}; paired instances: {len(by)}','',
        '| Engine | Runs | Finished processes | Positive | Timeout | Errors |',
        '|---|---:|---:|---:|---:|---:|']
    for e,st in stats.items():
        lines.append(f"| {e} | {st['total']} | {st['process_finished']} | {st['positive']} | {st['timeout']} | {st['error']} |")
    lines+=['',f"S4H/Full paired positive matches: **{len(matched)}**.",
            f"Geometric S4H/Full runtime ratio on those matches: **{report['s4h_vs_full_geometric_speedup']}**.",
            f"Nontrivial matching positives: **{len(nontrivial)}**; nontrivial ratio: **{report['s4h_vs_full_nontrivial_geometric_speedup']}**.",
            f"Legacy exhausted without witness vs VITAMIN positive: **{report['legacy_no_witness_vs_vitamin_positive']}** (a reported discrepancy, not a speedup).",
            f"S4H-vs-full reported disagreements: **{report['s4h_vs_full_reported_disagreements']}**.",
            f"VITAMIN baseline-vs-full definitive disagreements: **{report['vitamin_definitive_disagreements']}**.",
            '', '**Interpretation:** A finished S4H process is not necessarily a correct NatATL decision. S4H is a legacy snapshot with different strategy cost and idle semantics; '
            'S4H-negative reports are not treated as certified NatATL counterexamples. '
            'No speedup may be claimed on false-positive/negative discordant rows. '
            'All subprocess initialization costs are included and all limits are censored.',
            '', 'Figures: `figures/completion.pdf` and `figures/paired_positive.pdf`.']
    (out/'summary.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return report


def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
 args=p.parse_args()
 print(json.dumps(create_report(args.out),indent=2))

if __name__=='__main__':main()
