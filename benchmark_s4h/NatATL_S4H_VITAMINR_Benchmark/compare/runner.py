"""Reproducible NatATL legacy S4H versus VITAMIN-R comparison.

Runs each tool in its own subprocess, keeps raw logs, enforces wall/RSS caps,
checkpoints after EVERY task, and does not equate S4H's legacy False to a
certified negative NatATL result. Commands: python -m compare.runner --help.
"""
from __future__ import annotations
import argparse,csv,hashlib,itertools,json,os,platform,random,re,shutil,signal,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
from .format_bridge import to_s4h,parse_model

ROOT=Path(__file__).resolve().parents[1]
VIT=ROOT/'vitamin_r'
S4H=ROOT/'s4h_legacy'
ENGINES=('s4h','vitamin_baseline','vitamin_full')
try:
 import psutil
except ImportError:
 psutil=None


def digest(obj):
 return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def sha_file(p):
 return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def code_sha():
 h=hashlib.sha256()
 for d in (ROOT/'compare',S4H/'src',S4H/'util',VIT/'model_checker'):
  for f in sorted(d.rglob('*.py')):
   if 'tests' in f.parts:continue
   h.update(str(f.relative_to(ROOT)).encode());h.update(f.read_bytes())
 h.update((VIT/'experiments/natatl_cf/models.py').read_bytes())
 h.update((VIT/'pyproject.toml').read_bytes())
 return h.hexdigest()


def make_specs(preset):
    """One factor varied at a time. k is a requested bound, NOT a known minimum."""
    items=[]
    def append(family,states,agents,props,k,seed=0,coalition=1,op='F',group='pilot'):
        if k<coalition: return
        items.append(dict(family=family,states=states,agents=agents,props=props,k=k,
                          seed=seed,coalition=coalition,operator=op,axis=group))
    if preset in ('smoke','pilot','suite'):
        for fam,n,a,ap,k,op in [('all_goal',4,2,2,2,'X'),
                                ('unavoidable_goal',4,2,2,2,'X'),
                                ('unreachable_padding',4,2,2,2,'X'),
                                ('easy_positive',4,2,2,2,'F'),
                                ('adversarial_trap',4,2,2,2,'F'),
                                ('history_alias',4,2,2,2,'F')]:
            append(fam,n,a,ap,k,op=op,group='smoke')
        if preset in ('pilot','suite'):
            for family,k,seed in itertools.product(('easy_positive','unavoidable_goal','unreachable_padding','adversarial_trap','label_patterns','all_goal'),(2,3,4),(0,1)):
                append(family,6,2,3,k,seed,op='F',group='pilot')
    if preset in ('states','suite'):
        for fam,n,seed in itertools.product(('easy_positive','adversarial_trap','label_patterns','unavoidable_goal','all_goal'),(4,6,10,20,50,100),(0,1)):
            append(fam,n,2,4,3,seed,group='states')
    if preset in ('agents','suite'):
        for fam,a,seed in itertools.product(('easy_positive','adversarial_trap','unavoidable_goal','all_goal'),(2,3,4,5,6,7,8),(0,1)):
            append(fam,6,a,3,3,seed,group='agents')
    if preset in ('props','suite'):
        for fam,ap,seed in itertools.product(('easy_positive','label_patterns','unavoidable_goal','all_goal'),(2,3,4,6,8,10,12),(0,1)):
            append(fam,6,2,ap,3,seed,group='props')
    if preset in ('k','suite'):
        for fam,k,seed in itertools.product(('easy_positive','adversarial_trap','unavoidable_goal','history_alias','all_goal'),(2,3,4,5,6,8,12,16,24,32),(0,1)):
            append(fam,6,2,3,k,seed,group='k')
    if preset=='multiagent':
        for a,c,k in ((2,2,4),(3,2,4),(4,3,5),(6,3,5)):
            for f in ('joint_coordination','adversarial_trap'):
                append(f,6,a,3,k,coalition=c,group='multiagent')
    return list({digest(x):x for x in items}.values())


def load_model_generator():
 import importlib.util
 from itertools import product
 path=VIT/'experiments/natatl_cf/models.py'
 spec=importlib.util.spec_from_file_location('natatl_benchmark_models',path)
 module=importlib.util.module_from_spec(spec)
 spec.loader.exec_module(module)
 def generate(family, **kwargs):
    if family not in ('unavoidable_goal','all_goal'):
        return module.generate(family,**kwargs)
    text,meta=module.generate('unreachable_padding',**kwargs)
    lines=text.splitlines()
    states=kwargs['states'];agents=kwargs['agents']
    assert len(lines[1].split())==states
    joints=['|'.join(x) for x in product(('IDLE','GO'),repeat=agents)]
    row=['0']*states
    row[-1]=','.join(joints)
    lines[1]=' '.join(row)
    if family=='all_goal':
        j=lines.index('Labelling')
        for t in range(j+1,j+1+states):
            columns=lines[t].split()
            columns[0]='1'
            lines[t]=' '.join(columns)
    meta.update(family=family,notes='Trivial positive agreement control; not a hard search instance.')
    return '\n'.join(lines)+'\n',meta
 return generate


def load_specs(args):
 if args.cases:
    raw=json.loads(args.cases.resolve().read_text(encoding='utf-8'))
    if not isinstance(raw,list):raise ValueError('--cases must be a JSON list')
    for item in raw:
        if 'model_file' in item:
            item['model_file']=str((args.cases.resolve().parent/Path(item['model_file'])).resolve())
    return raw
 return make_specs(args.preset)


def build_cases(specs, out, args):
 gen=load_model_generator()
 tasks=[]; case_map={}
 folder=out/'models';folder.mkdir(parents=True,exist_ok=True)
 for spec in specs:
    s=dict(spec)
    s.setdefault('axis','custom')
    s.setdefault('operator','F')
    if 'model_file' not in s:
        if not (1<=int(s['coalition'])<=int(s['agents'])<=8): raise ValueError('Invalid coalition/agents '+str(s))
        if not (2<=int(s['props'])<=12): raise ValueError('Benchmark supports 2-12 AP for the S4H adapter')
        if int(s['k'])<int(s['coalition']): raise ValueError('k lower than coalition fallback budget')
    if 'model_file' in s:
        model=Path(s['model_file']).read_text(encoding='utf-8-sig')
        original=parse_model(model)
        match=re.fullmatch(r'<\{([0-9,]+)\},\s*(\d+)>([FXG])\s*goal',s['formula'].strip())
        if not match:
            raise ValueError('Imported case needs formula <{agents},k>[FXG]goal: '+repr(s['formula']))
        coal=[int(x) for x in match.group(1).split(',')]
        s.update(states=len(original['states']),props=len(original['atoms']),agents=original['n'],
                 coalition=len(coal),k=int(match.group(2)),operator=match.group(3),
                 family=s.get('family','imported_model'),seed=s.get('seed',0))
        metadata=dict(source_file=s['model_file'],family=s['family'],states=s['states'],
                      propositions=s['props'],agents=s['agents'],source_model_sha256=sha_file(s['model_file']))
        op=s['operator'];formula=s['formula'].strip()
    else:
        model,metadata=gen(s['family'],states=int(s['states']),props=int(s['props']),
                            agents=int(s['agents']),seed=int(s['seed']))
        coal=list(range(1,int(s['coalition'])+1))
        op=s.get('operator','F')
        formula=f'<{{{",".join(map(str,coal))}}},{s["k"]}>{op}goal'
    if not (1<=int(s['coalition'])<=int(s['agents'])<=8) or int(s['k'])<int(s['coalition']):
        raise ValueError('Invalid coalition/agents/k in imported case')
    if not (1<=int(s['props'])<=12): raise ValueError('Benchmark supports up to 12 AP in this comparison')
    legacy,legacy_formula,compat=to_s4h(model,operator=op,coalition=coal,bound=int(s['k']))
    key=digest(dict(model=model,formula=formula,legacy=legacy))[:22]
    for name,content in [('vitamin',model),('s4h',legacy)]:
        dest=folder/(key+'_'+name+'.txt')
        if dest.exists() and dest.read_text(encoding='utf-8')!=content: raise RuntimeError('Case hash collision')
        dest.write_text(content,encoding='utf-8')
    case_map[key]=dict(case_id=key,spec=s,metadata=metadata,bridge=compat,
                       role=('trivial_agreement_control' if s['family'] in ('all_goal','unavoidable_goal') else 'diagnostic_stress'),
                       vitamin_formula=formula,s4h_formula=legacy_formula,
                       model_sha256=hashlib.sha256(model.encode()).hexdigest(),
                       s4h_model_sha256=hashlib.sha256(legacy.encode()).hexdigest())
    for engine,rep in itertools.product(args.engines,range(args.repeat)):
        task=dict(case_id=key,engine=engine,repetition=rep)
        task['task_id']=digest(task)[:24]
        tasks.append(task)
 (out/'cases.json').write_text(json.dumps(case_map,indent=2,sort_keys=True),encoding='utf-8')
 # The model generator may intentionally produce byte-identical CGSs for
 # different seeds; one identical formula/model must count only once per rep.
 tasks=list({t['task_id']:t for t in tasks}.values())
 return case_map,tasks


def atomic_json(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_suffix(p.suffix+'.tmp')
 tmp.write_text(json.dumps(obj,indent=2,sort_keys=True),encoding='utf-8')
 os.replace(tmp,p)


def write_csv(path,rows):
 first=['task_id','case_id','engine','repetition','family','axis','states','agents','props','coalition',
        'k','operator','status','satisfiability','wall_seconds','peak_rss_mb','censored','exit_code','error']
 names=set().union(*(r.keys() for r in rows)) if rows else set(first)
 fields=[c for c in first if c in names]+sorted(names-set(first))
 tmp=path.with_suffix('.tmp')
 with tmp.open('w',encoding='utf-8',newline='') as handle:
    w=csv.DictWriter(handle,fieldnames=fields);w.writeheader();w.writerows(rows)
 os.replace(tmp,path)


def reap(process):
    if process.poll() is not None:return
    if os.name=='posix':
        try:os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:pass
    else:
        if psutil:
            try:
                for child in psutil.Process(process.pid).children(recursive=True):child.kill()
            except psutil.Error: pass
        try:process.kill()
        except ProcessLookupError:pass
    try:process.wait(timeout=5)
    except subprocess.TimeoutExpired:pass


def spawn_one(task,case,out,args):
    d=out/'tasks'/task['task_id'];d.mkdir(parents=True,exist_ok=True)
    for f in ('vitamin_result.json','s4h_report.txt'):
        (d/f).unlink(missing_ok=True)
    engine=task['engine'];path_model=out/'models'/(task['case_id']+'_'+('s4h' if engine=='s4h' else 'vitamin')+'.txt')
    env=os.environ.copy();env['PYTHONHASHSEED']=str(args.seed+task['repetition'])
    if engine=='s4h':
        # PLY writes parser table files into its source directory during
        # import; copy the immutable S4H snapshot per run to avoid modifying
        # the packaged original and destabilizing --resume/source hashes.
        live_source=d/'s4h_source'
        if live_source.exists(): shutil.rmtree(live_source)
        shutil.copytree(S4H,live_source,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        (d/'formula.txt').write_text(case['s4h_formula'],encoding='utf-8')
        cwd=live_source
        env['PYTHONPATH']=os.pathsep.join([str(ROOT),str(live_source),env.get('PYTHONPATH','')])
        command=[sys.executable,'-m','compare.s4h_worker','--model',str(path_model.resolve()),
                 '--formula',str((d/'formula.txt').resolve()),'--out',str((d/'s4h_report.txt').resolve()),
                 '--scratch',str(d.resolve()),'--seed',str(args.seed+task['repetition'])]
    else:
        cwd=VIT
        env['PYTHONPATH']=os.pathsep.join([str(VIT),env.get('PYTHONPATH','')])
        command=[sys.executable,'-m','model_checker.natatl_cli',
                 '--model',str(path_model.resolve()),'--formula',case['vitamin_formula'],
                 '--semantics','memoryless','--mode','baseline' if engine=='vitamin_baseline' else 'full',
                 '--appropriateness','first-match','--initial-only',
                 '--json',str((d/'vitamin_result.json').resolve())]
        if args.atl_prefilter:command.append('--atl-prefilter')
        command+=['--timeout',str(args.timeout)]
    start=time.perf_counter();peak=0;status=None;rc=None
    with (d/'stdout.log').open('w',encoding='utf-8') as stdout,(d/'stderr.log').open('w',encoding='utf-8') as stderr:
        proc=subprocess.Popen(command,cwd=cwd,env=env,stdout=stdout,stderr=stderr,
                              start_new_session=(os.name=='posix'))
        while proc.poll() is None:
            elapsed=time.perf_counter()-start
            if psutil:
                try:
                    pr=psutil.Process(proc.pid)
                    rss=pr.memory_info().rss + sum(q.memory_info().rss for q in pr.children(recursive=True))
                    peak=max(peak,rss)
                    if args.memory_mb and rss>args.memory_mb*1024*1024:
                        status='UNKNOWN_MEMORY_LIMIT';reap(proc);break
                except (psutil.Error, OSError): pass
            if elapsed>=args.timeout:
                status='UNKNOWN_TIMEOUT';reap(proc);break
            time.sleep(0.025)
        try:rc=proc.wait(timeout=3)
        except subprocess.TimeoutExpired:reap(proc);rc=proc.poll()
    wall=time.perf_counter()-start
    result={'Status':status,'Satisfiability':None} if status else {}
    error=None
    if not status and engine!='s4h':
        try:result=json.loads((d/'vitamin_result.json').read_text())
        except (OSError,ValueError) as exc:
            result={'Status':'ERROR','Satisfiability':None};error='No valid JSON: '+repr(exc)
    if not status and engine=='s4h':
        try:
            lines=(d/'stdout.log').read_text(encoding='utf-8',errors='replace').splitlines()
            tags=[s.split('=',1)[1] for s in lines if s.startswith('S4H_ADAPTER_RESULT=')]
            result=json.loads(tags[-1]) if tags else {'Status':'ERROR','Satisfiability':None}
            if not tags:error='S4H worker returned no sentinel (see logs)'
        except (OSError,ValueError) as exc:
            result={'Status':'ERROR','Satisfiability':None};error=str(exc)
    if rc not in (0,None) and result.get('Status') not in ('ERROR',):
        error='Nonzero child exit code '+str(rc)
    record=dict(task=task,status=result.get('Status','ERROR'),satisfiability=result.get('Satisfiability'),
                wall_seconds=round(wall,6),peak_rss_mb=round(peak/(1024*1024),3) if peak else None,
                censored=status is not None,exit_code=rc,error=error or result.get('Error'),
                command=command,raw_result=result)
    atomic_json(d/'record.json',record)
    return record


def flatten(record,case):
    s=case['spec']
    return dict(task_id=record['task']['task_id'],case_id=case['case_id'],engine=record['task']['engine'],
                repetition=record['task']['repetition'],family=s['family'],axis=s['axis'],
                states=s['states'],agents=s['agents'],props=s['props'],coalition=s['coalition'],
                k=s['k'],operator=s.get('operator','F'),status=record['status'],
                satisfiability=record['satisfiability'],wall_seconds=record['wall_seconds'],
                peak_rss_mb=record['peak_rss_mb'],censored=record['censored'],
                exit_code=record['exit_code'],error=record['error'],
                case_semantic_bound_equivalent=False,
                role=case['role'])


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--preset',choices=('smoke','pilot','states','agents','props','k','multiagent','suite'),default='smoke')
 p.add_argument('--cases',type=Path,help='Optional JSON array of generator configurations')
 p.add_argument('--engines',default=','.join(ENGINES))
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--timeout',type=float,default=30.0)
 p.add_argument('--memory-mb',type=int,default=4096)
 p.add_argument('--repeat',type=int,default=1)
 p.add_argument('--seed',type=int,default=2027)
 p.add_argument('--atl-prefilter',action=argparse.BooleanOptionalAction,default=True)
 p.add_argument('--resume',action='store_true')
 p.add_argument('--plan-only',action='store_true')
 p.add_argument('--max-tasks',type=int,default=5000)
 args=p.parse_args()
 args.engines=list(dict.fromkeys(s.strip() for s in args.engines.split(',') if s.strip()))
 if not args.engines or any(s not in ENGINES for s in args.engines):p.error('Invalid --engines')
 if args.timeout<=0 or args.repeat<1 or args.seed<0 or args.memory_mb<=0:p.error('Invalid timeout/repeat/seed/memory')
 out=args.out.resolve()
 if out.exists() and any(out.iterdir()) and not args.resume:p.error('Output exists; use --resume or another path')
 options=dict(preset=args.preset,cases=sha_file(args.cases) if args.cases else None,
              engines=args.engines,timeout=args.timeout,memory_mb=args.memory_mb,repeat=args.repeat,
              seed=args.seed,atl_prefilter=args.atl_prefilter)
 specs=load_specs(args)
 signature=digest(dict(specs=specs,options=options,code_sha256=code_sha()))
 if args.resume:
    manifest=json.loads((out/'manifest.json').read_text())
    if manifest['signature']!=signature:p.error('Source/options changed; use a NEW output folder')
 else:out.mkdir(parents=True,exist_ok=True)
 cases,tasks=build_cases(specs,out,args)
 if len(tasks)>args.max_tasks:p.error(f'Planned {len(tasks)} > --max-tasks {args.max_tasks}')
 random.Random(args.seed).shuffle(tasks)
 if not args.resume:
    atomic_json(out/'manifest.json',dict(signature=signature,specifications=len(specs),runs=len(tasks),
          options=options,created_utc=datetime.now(timezone.utc).isoformat(),
          python=sys.version,platform=platform.platform(),code_sha256=code_sha(),
          s4h_source=sha_file(ROOT/'SOURCES.txt'),
          python_version=sys.version,
          caution='S4H and VITAMIN differ in bound and idle semantics; S4H False is not independently certified.'))
 atomic_json(out/'plan.json',tasks)
 print(f'Prepared {len(tasks)} isolated S4H/VITAMIN NatATL runs; {len(cases)} unique problems.',flush=True)
 if args.plan_only:return 0
 rows=[]
 for i,task in enumerate(tasks,1):
    path=out/'tasks'/task['task_id']/'record.json'
    record=json.loads(path.read_text()) if path.exists() else spawn_one(task,cases[task['case_id']],out,args)
    row=flatten(record,cases[task['case_id']]);rows.append(row)
    write_csv(out/'results.csv',rows)
    print(f'[{i}/{len(tasks)}] {row["engine"]:19s} {row["family"]:22s} '
          f'n={row["states"]} a={row["agents"]} k={row["k"]} '
          f'{row["status"]} t={row["wall_seconds"]:.3f}s',flush=True)
 from .report import create_report
 create_report(out)
 print(f'Complete: {out/"results.csv"} and {out/"figures"}',flush=True)
 return 0

if __name__=='__main__':
 raise SystemExit(main())
