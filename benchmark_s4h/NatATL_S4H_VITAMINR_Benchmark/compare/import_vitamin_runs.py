"""Import existing VITAMIN-R NatATL run/plan.json into a controlled S4H comparison.

Only the *models, formulas, and metadata* are imported. Prior timings are never
reused because the objective is to run both checkers on the same machine anew.
"""
from __future__ import annotations
import argparse,hashlib,json,re
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--run-dir',type=Path,required=True,help='Existing VITAMIN-R runs/... folder with plan.json and models/')
 p.add_argument('--out',type=Path,required=True,help='Output JSON file for --cases')
 p.add_argument('--limit',type=int,help='Optional cap for a pilot, applied before output')
 args=p.parse_args()
 root=args.run_dir.resolve()
 plan=json.loads((root/'plan.json').read_text(encoding='utf-8'))
 if not isinstance(plan,list):p.error('Plan must be a JSON array')
 cases={};skipped={}
 for task in plan:
    if task.get('semantics')!='memoryless':continue
    formula=str(task.get('formula','')).strip()
    if not re.fullmatch(r'<\{[0-9,]+\},\s*\d+>[FXG]\s*goal',formula):
        skipped[formula]=skipped.get(formula,0)+1
        continue
    path=(root/task['model']).resolve()
    if not path.is_file():p.error(f'Missing model {path}')
    content=path.read_bytes()
    key=hashlib.sha256(content+formula.encode()).hexdigest()
    meta=task.get('metadata',{})
    cases[key]=dict(model_file=str(path),formula=formula,
                    family=meta.get('family','imported'),axis='imported_vitamin',
                    seed=int(meta.get('seed',0) or 0))
 result=[cases[k] for k in sorted(cases)]
 if args.limit is not None:
    if args.limit<=0:p.error('--limit must be positive')
    result=result[:args.limit]
 args.out.parent.mkdir(parents=True,exist_ok=True)
 args.out.write_text(json.dumps(result,indent=2),encoding='utf-8')
 print(f'Imported {len(result)} distinct NatATL memoryless problems into {args.out}; '
       f'unsupported formula variants: {sum(skipped.values())}')

if __name__=='__main__':main()
