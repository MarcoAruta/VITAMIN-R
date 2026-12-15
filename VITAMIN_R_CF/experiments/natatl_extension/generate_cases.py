#!/usr/bin/env python3
"""Generate deterministic NatATL-only scaling fixtures using VITAMIN-R's CGS generator.

Run from the VITAMIN_R_CF project root. Never runs the checker.
All models are finite, total, deterministic CGSs with {GO, IDLE} actions.
"""
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments' / 'natatl_cf'))
from models import generate  # existing VITAMIN-R generator

PRESETS = {
    'pilot': dict(n=[50,100], agents=[2,8], ap=[8,12],
                  family=['easy_positive','history_alias'], offsets=[0,4], seeds=[0]),
    'states': dict(n=[50,60,75,90,100], agents=[4], ap=[8],
                   family=['easy_positive','label_patterns','history_alias','history_sequence'], offsets=[0,2,4,8], seeds=[0,1]),
    'agents': dict(n=[50], agents=[2,3,4,5,6,7,8], ap=[10],
                   family=['easy_positive','label_patterns','history_alias','joint_coordination'], offsets=[0,2,4,8], seeds=[0,1]),
    'props': dict(n=[50], agents=[4], ap=[8,9,10,11,12],
                  family=['easy_positive','label_patterns','equivalent_props','history_sequence'], offsets=[0,2,4,8], seeds=[0,1]),
    'stress': dict(n=[50,75,100], agents=[4,8], ap=[8,12],
                   family=['label_patterns','history_alias','history_sequence'], offsets=[0,4,8,16,32,64,128], seeds=[0]),
    'atl_negative_control': dict(n=[50,100], agents=[2,4,8], ap=[8,12],
                   family=['adversarial_trap'], offsets=[0,2,8], seeds=[0]),
}


def build(preset: str, out: Path) -> dict:
    if preset not in PRESETS:
        raise ValueError(preset)
    config=PRESETS[preset]
    out.mkdir(parents=True, exist_ok=True)
    models=out/'models'
    models.mkdir(exist_ok=True)
    cases=[]
    identity={}
    for n, agents, ap, fam, seed in itertools.product(config['n'],config['agents'],config['ap'],config['family'],config['seeds']):
        # Keep a meaningful adversary when possible. Ensure 1 <= coalition <= agents.
        coalition=max(1,min(agents, agents // 2))
        name=f'n{n}-a{agents}-ap{ap}-c{coalition}-s{seed}-{fam}'
        contents, metadata = generate(fam,states=n,agents=agents,props=ap,seed=seed)
        modelpath=models/(name+'.txt')
        modelpath.write_text(contents,encoding='utf-8')
        hashvalue=hashlib.sha256(modelpath.read_bytes()).hexdigest()
        identity[name]=hashvalue
        for offset in config['offsets']:
            k=coalition+offset
            formula=f'<{{{",".join(str(x) for x in range(1,coalition+1))}}},{k}>F goal'
            cases.append(dict(id=f'{name}-k{k}',family=fam,model=f'models/{name}.txt', formula=formula,
                              semantics=['memoryless','recall'], metadata=dict(metadata,axis=preset,k=k,
                                 coalition_size=coalition,discretionary_budget=offset,
                                 model_sha256=hashvalue,source_dataset='VITAMIN_R_NatATL_synthetic_extension',
                                 reference_status='unknown_unless_independently_verified')))
    (out/'cases.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    (out/'provenance.json').write_text(json.dumps({'generator':'experiments/natatl_cf/models.py',
        'preset':preset,'count':len(cases),'unique_models':len(identity),'sha256':identity,
        'notes':['These instances are newly generated, not previously measured.',
                 'A large k is only an upper bound and does not demonstrate a high-cost witness.',
                 'Memoryless and recall use distinct conventions; compare modes within a backend.',
                 'Use --atl-prefilter in the runner. ATL-positive NatATL-negative cases are retained.',
                 'The adversarial-trap control may be ATL-negative and therefore filtered.']},indent=2)+'\n',encoding='utf-8')
    return dict(preset=preset,cases=len(cases),models=len(identity),directory=str(out))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preset',choices=[*PRESETS, 'all'],required=True)
    parser.add_argument('--root',type=Path,default=ROOT/'benchmarks'/'natatl_extension_50_100')
    args=parser.parse_args()
    presets=list(PRESETS) if args.preset=='all' else [args.preset]
    for preset in presets:
        print(json.dumps(build(preset,args.root/preset)))

if __name__=='__main__':
    main()
