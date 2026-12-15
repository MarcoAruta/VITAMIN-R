#!/usr/bin/env python3
"""Select existing NatATL UNKNOWN_TIMEOUTs for an independent longer-deadline rerun.

Input: results.csv from experiments/natatl_cf/run.py, or a whole run directory.
Unlike --resume, this creates a NEW set of cases for a NEW 1000-s experiment.
It never treats a timeout as a negative truth value and NEVER retries VERIFIED_FALSE.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path, PureWindowsPath

ROOT=Path(__file__).resolve().parents[2]
VALID={(sem,mode) for sem in ('memoryless','recall')
       for mode in ('baseline','cache','cex','combined','full')}


def find_model(row: dict, run_dir:Path|None, project:Path) -> Path:
    candidates=[]
    raw=row.get('source_model','')
    if raw:
        p=Path(raw)
        candidates.append(p)
        parts=PureWindowsPath(raw.replace('/','\\')).parts
        if 'benchmarks' in parts:
            pos=parts.index('benchmarks')
            candidates.append(project.joinpath(*parts[pos:]))
        if 'examples' in parts:
            pos=parts.index('examples')
            candidates.append(project.joinpath(*parts[pos:]))
    if run_dir:
        candidates.append(run_dir/'models'/(row['problem_id']+'.txt'))
    for path in candidates:
        if path.is_file():
            b=path.read_bytes()
            expected=row.get('source_sha256','').strip()
            if expected and hashlib.sha256(b).hexdigest()!=expected:
                continue
            return path
    raise FileNotFoundError(f"Cannot locate/check model for problem_id={row.get('problem_id')} (source={raw})")


def select(rows,run_dir:Path|None,project:Path,out:Path, statuses:set[str]):
    groups=defaultdict(list)
    dedup=set()
    for row in rows:
        if row['status'] not in statuses:
            continue
        key=(row['semantics'],row['mode'])
        if key not in VALID:
            continue
        unique=(row['problem_id'],row['formula'],*key)
        if unique in dedup:
            continue
        dedup.add(unique)
        model=find_model(row,run_dir,project)
        group=out/f'{key[0]}_{key[1]}'
        model_dir=group/'models'
        model_dir.mkdir(parents=True,exist_ok=True)
        target=model_dir/(row['problem_id']+'.txt')
        if not target.exists():
            shutil.copyfile(model,target)
        elif target.read_bytes()!=model.read_bytes():
            raise ValueError(f'Collision at {target}')
        metadata={f'original_{name}':row.get(name,'') for name in ('task_id','problem_id','status','timeout_seconds','wall_seconds','family','states','agents','propositions','k')}
        metadata.update(axis='timeout_recheck',source_dataset='VITAMIN_R_NatATL_retry_from_unknown',
                        source_sha256=hashlib.sha256(model.read_bytes()).hexdigest())
        groups[key].append(dict(id=f"timeout-{row['problem_id']}-{key[0]}-{key[1]}",family=row.get('family','custom'),
                           model='models/'+target.name, formula=row['formula'],semantics=[key[0]],metadata=metadata))
    out.mkdir(parents=True,exist_ok=True)
    guide=['# NatATL UNKNOWN_TIMEOUT rerun (separate NEW campaign)',
           'Only timed-out runs are selected. VERIFIED_FALSE and VERIFIED_TRUE are excluded.',
           'Always use a NEW output directory; code version and input hashes must match the original evaluation.',
           '', 'Example PowerShell commands (project root):','']
    for key, cases in sorted(groups.items()):
        sem,mode=key
        path=out/f'{sem}_{mode}'/'cases.json'
        path.write_text(json.dumps(cases,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        guide+=['```powershell',f'python experiments/natatl_cf/run.py --cases {path.as_posix()} --semantics {sem} --modes {mode} --repeat 1 --atl-prefilter --timeout 1000 --memory-mb 4096 --out runs/long_{sem}_{mode}', '```','']
    if not groups:
        guide.append('No matching timeout rows found.')
    (out/'RUN_THIS.md').write_text('\n'.join(guide)+'\n',encoding='utf-8')
    return {f'{sem}/{mode}':len(cases) for (sem,mode),cases in groups.items()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--results',type=Path,required=True,help='Original results.csv or run directory')
    p.add_argument('--project',type=Path,default=ROOT)
    p.add_argument('--out',type=Path,default=ROOT/'benchmarks'/'natatl_timeout_1000')
    p.add_argument('--include-memory-limit',action='store_true',help='Only useful with a raised memory limit; not the default')
    args=p.parse_args()
    source=args.results.resolve()
    original_run=source if source.is_dir() else (source.parent if (source.parent/'models').is_dir() else None)
    csvpath=source/'results.csv' if source.is_dir() else source
    with csvpath.open(encoding='utf-8-sig',newline='') as file:
        rows=list(csv.DictReader(file))
    statuses={'UNKNOWN_TIMEOUT'}
    if args.include_memory_limit:
        statuses.add('UNKNOWN_MEMORY_LIMIT')
    print(json.dumps(select(rows,original_run,args.project.resolve(),args.out,statuses),indent=2))

if __name__=='__main__':
    main()
