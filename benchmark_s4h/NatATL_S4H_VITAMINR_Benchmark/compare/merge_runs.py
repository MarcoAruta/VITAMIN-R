"""Combine same-timeout campaigns without counting the same (case, engine, repetition) twice."""
from __future__ import annotations
import argparse,csv,json
from pathlib import Path
from .runner import write_csv
from .report import create_report


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--inputs',nargs='+',type=Path,required=True)
 p.add_argument('--out',type=Path,required=True)
 args=p.parse_args()
 if args.out.exists() and any(args.out.iterdir()):p.error('Choose a new, empty --out directory')
 configs=[];rows={};duplicates=[]
 for src in args.inputs:
    manifest=json.loads((src/'manifest.json').read_text(encoding='utf-8'))
    opts=manifest['options']
    config=(opts['timeout'],opts['memory_mb'],opts['atl_prefilter'])
    configs.append(config)
    with (src/'results.csv').open(encoding='utf-8',newline='') as f:
        for row in csv.DictReader(f):
            key=(row['case_id'],row['engine'],row['repetition'])
            if key in rows:
                duplicates.append(dict(key=key,first=rows[key]['_merge_source'],duplicate=str(src)))
                continue
            row['_merge_source']=str(src)
            rows[key]=row
 if len(set(configs))!=1:p.error('Campaigns have different timeout/RSS/prefilter settings: cannot merge into one completion profile')
 args.out.mkdir(parents=True,exist_ok=True)
 write_csv(args.out/'results.csv',list(rows.values()))
 (args.out/'merge_manifest.json').write_text(json.dumps(dict(inputs=[str(x) for x in args.inputs],
      config=configs[0],duplicates_skipped=duplicates,records=len(rows)),indent=2),encoding='utf-8')
 create_report(args.out)
 print(f'Merged {len(rows)} records; {len(duplicates)} repeated case/engine/repetition rows skipped.')

if __name__=='__main__':main()
