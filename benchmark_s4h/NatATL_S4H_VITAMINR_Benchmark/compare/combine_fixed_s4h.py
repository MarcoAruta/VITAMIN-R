"""Merge historical VITAMIN runs with fresh S4H-only reruns.
Does not mutate the originals; checks matching case_id and repetition.
Usage: python -m compare.combine_fixed_s4h --old runs/pilot --s4h runs_fixed_s4h/pilot --out runs_repaired/pilot
"""
import argparse,csv,json
from pathlib import Path
from .runner import write_csv
from .report import create_report
def load(path):
 with (path/'results.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--old',required=True,type=Path);p.add_argument('--s4h',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
 a=p.parse_args()
 if a.out.exists() and any(a.out.iterdir()):p.error('Output must be empty')
 old,latest=load(a.old),load(a.s4h)
 orig={(r['case_id'],r['repetition']) for r in old if r['engine']=='s4h'}
 fresh={(r['case_id'],r['repetition']) for r in latest if r['engine']=='s4h'}
 if not fresh or fresh!=orig:
  p.error(f'Case/repetition sets mismatch: old={len(orig)}, fresh={len(fresh)}, only_old={len(orig-fresh)}, only_new={len(fresh-orig)}')
 if any(r['engine']!='s4h' for r in latest):p.error('Fresh campaign must contain only s4h')
 # verify essential spec fields match per case
 oldby={(r['case_id'],r['repetition']):r for r in old if r['engine']=='s4h'}
 for r in latest:
  o=oldby[(r['case_id'],r['repetition'])]
  for k in ('states','agents','props','coalition','k','operator','family'):
   if r[k]!=o[k]:p.error('Metadata mismatch on '+k+' case '+r['case_id'])
 merged=[r for r in old if r['engine']!='s4h']+latest
 a.out.mkdir(parents=True,exist_ok=True)
 write_csv(a.out/'results.csv',merged)
 (a.out/'merge_manifest.json').write_text(json.dumps({'original':str(a.old),'replacement_s4h':str(a.s4h),'records':len(merged),'status':'historical VITAMIN plus new S4H; wall time includes process launch'},indent=2),encoding='utf-8')
 create_report(a.out)
 print('Merged',len(merged),'records. Original archives unchanged.')
if __name__=='__main__':main()
