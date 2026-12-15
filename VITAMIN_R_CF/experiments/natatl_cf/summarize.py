#!/usr/bin/env python3
"""Summarize measured runs, not extrapolations; detect definitive disagreements."""
from __future__ import annotations
import argparse
import collections
import csv
import json
import math
import statistics
from pathlib import Path


def summarize(out: Path) -> dict:
    records=[json.loads(p.read_text(encoding="utf-8")) for p in sorted((out/"cases").glob("*/record.json"))]
    by_problem=collections.defaultdict(dict)
    groups=collections.defaultdict(list)
    for rec in records:
        t=rec["task"]
        by_problem[t["problem_id"],t["semantics"],t["repetition"]][t["mode"]]=rec
        groups[t["semantics"],t["mode"]].append(rec)
    disagreements=[]; paired=collections.defaultdict(list)
    for key,modes in by_problem.items():
        definite={m:r for m,r in modes.items() if type(r["result"].get("Satisfiability")) is bool}
        signatures={}
        for mode,rec in definite.items():
            ans=rec["result"]
            states=ans.get("Satisfying States",ans.get("Proven True States"))
            signatures[mode]=(ans["Satisfiability"],None if states is None else tuple(states))
        if len(set(signatures.values()))>1:
            disagreements.append(dict(problem=list(key),mode_verdicts=signatures))
        if "baseline" in definite:
            for mode,rec in definite.items():
                if mode!="baseline" and signatures[mode]==signatures["baseline"]:
                    paired[key[1],mode].append(definite["baseline"]["measurement"]["wall_seconds"] /
                                               max(rec["measurement"]["wall_seconds"],1e-12))
    summaries=[]
    problem_groups=collections.defaultdict(list)
    for rec in records:
        t=rec["task"]
        problem_groups[t["problem_id"],t["semantics"],t["mode"]].append(rec)
    detailed=[]
    for (pid,sem,mode),items in sorted(problem_groups.items()):
        solved=[r for r in items if type(r["result"].get("Satisfiability")) is bool]
        row={k:v for k,v in items[0]["task"]["metadata"].items() if isinstance(v,(str,int,float,bool)) or v is None}
        row.update(problem_id=pid,semantics=sem,mode=mode,repetitions=len(items),solved=len(solved),
                   unknown=sum(r["result"].get("Status", "").startswith("UNKNOWN") for r in items),
                   errors=sum(r["result"].get("Status")=="ERROR" for r in items))
        row["median_solved_wall_seconds"]=statistics.median(r["measurement"]["wall_seconds"] for r in solved) if solved else None
        rss=[r["measurement"].get("peak_rss_bytes") for r in items]
        rss=[v for v in rss if isinstance(v,(int,float))]
        row["maximum_sampled_rss_bytes"]=max(rss) if rss else None
        stat_keys=set().union(*(r["result"].get("Search Statistics",{}).keys() for r in solved))
        for key in sorted(stat_keys):
            values=[r["result"].get("Search Statistics",{}).get(key) for r in solved]
            values=[v for v in values if isinstance(v,(int,float))]
            row["median_solved_"+key.lower().replace(" ","_")]=statistics.median(values) if values else None
        detailed.append(row)
    if detailed:
        columns=sorted(set().union(*(r.keys() for r in detailed)))
        with (out/"by_configuration.csv").open("w",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=columns);writer.writeheader();writer.writerows(detailed)
    phase_keys=("Generation Seconds","Validation Seconds","Product Seconds","Temporal Seconds",
                "Cache Seconds","Replay Seconds","Certificate Seconds")
    for (sem,mode),items in sorted(groups.items()):
        solved=[r for r in items if type(r["result"].get("Satisfiability")) is bool]
        unknown=[r for r in items if r["result"].get("Status","").startswith("UNKNOWN")]
        phases={p:statistics.median([r["result"].get("Search Statistics",{}).get(p,0) for r in solved])
                for p in phase_keys} if solved else {}
        entry=dict(semantics=sem,mode=mode,total=len(items),solved=len(solved),unknown=len(unknown),
                   errors=sum(r["result"].get("Status")=="ERROR" for r in items),
                   median_solved_wall_seconds=statistics.median(r["measurement"]["wall_seconds"] for r in solved) if solved else None,
                   median_recorded_phase_seconds=phases)
        ratios=paired.get((sem,mode),[])
        entry["paired_solved_count"]=len(ratios)
        entry["paired_geomean_wall_speedup"]=math.exp(statistics.mean(map(math.log,ratios))) if ratios else None
        summaries.append(entry)
    report=dict(records=len(records),groups=summaries,configuration_groups=detailed,disagreements=disagreements,
                cautions=["Overview aggregates heterogeneous cases; use by_configuration.csv for k/state/AP/coalition bottlenecks.",
                          "Per-mode solved medians have selection bias; compare paired solved cases.",
                          "Generation Seconds includes Prefix Seconds; Regex Compilation Seconds is inclusive in other phases.",
                          "RSS is sampled, not an exact OS high-water mark. Partial timeout statistics are incomplete.",
                          "Large requested k does not imply a large minimum winning strategy cost.",
                          "No direct NatSTV or cross-semantics speedup claim follows from these ablations."])
    (out/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    text=["# Measured NatATL ablations", "",f"Records: {len(records)}. Definitive disagreements: {len(disagreements)}.","",
          "| Semantics | Mode | Solved / total | Unknown | Errors | Solved median wall (s) | Paired speedup vs baseline |",
          "|---|---|---:|---:|---:|---:|---:|"]
    for row in summaries:
        wall="--" if row["median_solved_wall_seconds"] is None else f"{row['median_solved_wall_seconds']:.4f}"
        speed="--" if row["paired_geomean_wall_speedup"] is None else f"{row['paired_geomean_wall_speedup']:.3f} ({row['paired_solved_count']} pairs)"
        text.append(f"| {row['semantics']} | {row['mode']} | {row['solved']}/{row['total']} | {row['unknown']} | {row['errors']} | {wall} | {speed} |")
    text += ["", "## Interpretation", "", *["- "+x for x in report["cautions"]]]
    if disagreements:
        text += ["", "## STOP: correctness disagreement", "", "Inspect summary.json and the per-case evidence before interpreting performance."]
    (out/"summary.md").write_text("\n".join(text)+"\n",encoding="utf-8")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    args=p.parse_args();report=summarize(args.out.resolve())
    print(json.dumps(report,indent=2))
    raise SystemExit(2 if report["disagreements"] else 0)
