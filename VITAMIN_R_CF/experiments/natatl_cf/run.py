#!/usr/bin/env python3
"""Isolated, resumable NatATL ablations. Run from the project root.

Example: python experiments/natatl_cf/run.py --preset smoke --out runs/smoke
No timeout, crash or memory limit is interpreted as a negative formula verdict.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.metadata
import itertools
import json
import math
import os
import platform
import random
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from models import configurations, generate
from model_checker.natatl_cli import atomic_json

try:
    import psutil
except ImportError:
    psutil = None

MODES = ("baseline", "cache", "cex", "combined", "full")
SEMANTICS = ("memoryless", "recall")


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest(value) -> str:
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def code_digest() -> str:
    h = hashlib.sha256()
    for folder in (ROOT / "model_checker", Path(__file__).resolve().parent):
        for file in sorted(folder.rglob("*.py")):
            if "tests" in file.parts or "generated" in file.parts or "__pycache__" in file.parts:
                continue
            h.update(str(file.relative_to(ROOT)).encode())
            h.update(file.read_bytes())
    h.update((ROOT / "pyproject.toml").read_bytes())
    return h.hexdigest()


def environment() -> dict:
    deps = {}
    for name in ("numpy", "ply", "pydantic", "psutil"):
        try:
            deps[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            deps[name] = "not installed as distribution"
    return dict(python=sys.version, executable=sys.executable, platform=platform.platform(),
                machine=platform.machine(), processor=platform.processor(), cpu_count=os.cpu_count(),
                dependencies=deps, rss_sampling_seconds=0.02,
                ram_total_bytes=psutil.virtual_memory().total if psutil else None)


def select(text: str, allowed) -> list[str]:
    items = list(dict.fromkeys(t.strip() for t in text.split(",") if t.strip()))
    if not items or any(t not in allowed for t in items):
        raise ValueError(f"Choose a nonempty subset of {tuple(allowed)}")
    return items


def integers(text):
    out = []
    for part in text.split(","):
        if ":" in part:
            start, end = map(int, part.split(":"))
            if end < start:
                raise ValueError("Descending ranges are unsupported")
            out.extend(range(start, end + 1))
        else:
            out.append(int(part))
    return list(dict.fromkeys(out))


def make_inputs(args):
    inputs = []
    if args.cases:
        spec_path = args.cases.resolve()
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        if not isinstance(spec, list) or not spec:
            raise ValueError("--cases expects a nonempty JSON array")
        for i, item in enumerate(spec):
            path = (spec_path.parent / item["model"]).resolve()
            formula = item.get("formula")
            if formula is None:
                formula = (spec_path.parent / item["formula_file"]).read_text(encoding="utf-8-sig").strip()
            if not isinstance(formula,str) or not formula.strip():
                raise ValueError("Each custom case needs a nonempty formula or formula_file")
            raw = path.read_text(encoding="utf-8-sig")
            meta = dict(item.get("metadata", {}), source_model=str(path),
                        source_sha256=sha(path.read_bytes()), family=item.get("family",item.get("metadata",{}).get("family","custom")),
                        axis="custom", name=item.get("id", f"custom_{i}"), query_scope="all_states")
            inputs.append(dict(text=raw, formula=formula, metadata=meta,
                               semantics=item.get("semantics",args.semantics.split(","))))
    else:
        configs = configurations(args.preset)
        if args.families:
            chosen = set(args.families.split(","))
            configs = [c for c in configs if c["family"] in chosen]
        expanded = []
        for original in configs:
            for kval in (integers(args.k) if args.k else [original["k"]]):
                c = dict(original, k=kval)
                for key in ("states", "props", "agents", "coalition"):
                    if getattr(args,key) is not None:
                        c[key] = getattr(args,key)
                expanded.append(c)
        configs = list({digest(c): c for c in expanded}.values())
        for c in configs:
            if c["k"] < 0 or not 1 <= c["coalition"] <= c["agents"]:
                raise ValueError(f"Invalid k/coalition configuration: {c}")
            text, metadata = generate(c["family"],states=c["states"],props=c["props"],
                                      agents=c["agents"],seed=c["seed"])
            coalition = ",".join(str(a) for a in range(1,c["coalition"]+1))
            formula = f"<{{{coalition}}},{c['k']}>F goal"
            metadata.update(axis=c["axis"], k=c["k"],coalition_size=c["coalition"],
                            discretionary_budget=c["k"]-c["coalition"])
            inputs.append(dict(text=text,formula=formula,metadata=metadata,semantics=args.semantics.split(",")))
    if not inputs:
        raise ValueError("No cases selected")
    return inputs


def write_csv(path: Path, rows: list[dict]):
    keys = set().union(*(r.keys() for r in rows)) if rows else set()
    first = ["task_id","problem_id","semantics","mode","repetition","family","axis","k",
             "coalition_size","agents","states","propositions","status","satisfiability",
             "wall_seconds","peak_rss_bytes"]
    columns = [k for k in first if k in keys] + sorted(keys-set(first))
    tmp = path.with_suffix(".csv.tmp")
    with tmp.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=columns)
        writer.writeheader(); writer.writerows(rows)
    os.replace(tmp,path)


def flatten(record):
    task, result, measurement = record["task"],record["result"],record["measurement"]
    row = {k:v for k,v in task["metadata"].items() if isinstance(v,(str,int,float,bool)) or v is None}
    row.update({k:task[k] for k in ("task_id","problem_id","semantics","mode","repetition")})
    row.update(status=result.get("Status","ERROR"), satisfiability=result.get("Satisfiability"),
               witness_complexity=result.get("Witness Complexity"), **measurement)
    for key,value in result.get("Search Statistics",{}).items():
        if isinstance(value,(str,int,float)):
            row[key.lower().replace(" ","_")] = value
    row["formula"] = task["formula"]
    return row


def kill_process(process):
    if os.name == "posix":
        try:
            os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
    else:
        if psutil:
            try:
                for child in psutil.Process(process.pid).children(recursive=True):
                    child.kill()
            except psutil.Error:
                pass
        try:
            process.kill()
        except ProcessLookupError:
            pass
    process.wait()


def run_one(task,args,out):
    folder = out / "cases" / task["task_id"]
    folder.mkdir(parents=True,exist_ok=True)
    result_path, progress_path = folder/"checker_result.json", folder/"progress.json"
    for old in (result_path,progress_path):
        old.unlink(missing_ok=True)
    command = [sys.executable,"-m","model_checker.natatl_cli",
               "--model",str(out/task["model"]),"--formula",task["formula"],
               "--semantics",task["semantics"],"--mode",task["mode"],
               "--appropriateness",args.appropriateness,"--json",str(result_path),
               "--progress-file",str(progress_path),"--timeout",str(args.timeout),
               "--max-replay-steps",str(args.max_replay_steps),
               "--max-certificates",str(args.max_certificates),
               "--max-cache-entries",str(args.max_cache_entries)]
    if args.atl_prefilter:
        command.append("--atl-prefilter")
    if args.max_candidates is not None:
        command += ["--max-candidates",str(args.max_candidates)]
    if args.collect_evidence:
        command.append("--collect-evidence")
    env = dict(os.environ, PYTHONHASHSEED=str(args.seed))
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH","")
    start, peak, limit = time.perf_counter(), None, None
    with (folder/"stdout.log").open("w",encoding="utf-8") as stdout, (folder/"stderr.log").open("w",encoding="utf-8") as stderr:
        process = subprocess.Popen(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,
                                   start_new_session=(os.name=="posix"))
        monitor = psutil.Process(process.pid) if psutil else None
        while process.poll() is None:
            if monitor:
                try:
                    rss = monitor.memory_info().rss + sum(p.memory_info().rss for p in monitor.children(recursive=True))
                    peak = max(peak or 0, rss)
                    if args.memory_mb is not None and rss > args.memory_mb * 1024**2:
                        limit = "UNKNOWN_MEMORY_LIMIT"
                except psutil.Error:
                    pass
            if limit is None and time.perf_counter()-start >= args.timeout:
                limit = "UNKNOWN_TIMEOUT"
            if limit:
                kill_process(process)
                break
            time.sleep(0.02)
    elapsed = time.perf_counter()-start
    if limit:
        try:
            stats = json.loads(progress_path.read_text()) if progress_path.exists() else {}
        except (OSError,json.JSONDecodeError):
            stats = {}
        result = {"Satisfiability":None,"Status":limit,"Search Statistics":stats,
                  "Partial Statistics":True,"State Set Complete":False}
    elif result_path.exists():
        result = json.loads(result_path.read_text(encoding="utf-8"))
    else:
        result = {"Satisfiability":None,"Status":"ERROR", "Error":"Worker ended without a result JSON",
                  "Return Code":process.returncode}
    record = {"task":task,"result":result,
              "measurement":dict(wall_seconds=elapsed,peak_rss_bytes=peak,
                    worker_returncode=process.returncode,timeout_seconds=args.timeout,
                    checker_wall_seconds=result.get("Wall Seconds"),
                    partial_statistics=result.get("Partial Statistics",False)),
              "command":command,"completed_utc":datetime.now(timezone.utc).isoformat()}
    atomic_json(folder/"record.json",record)
    return record


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument("--preset",choices=("smoke","pilot","k","states","props","coalition","suite"),default="smoke")
    group.add_argument("--cases",type=Path,help="Custom case array; paths relative to that JSON")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--semantics",default="memoryless,recall")
    p.add_argument("--modes",default=",".join(MODES))
    p.add_argument("--families")
    p.add_argument("--k",help="Override k: comma list or inclusive 1:6")
    for key in ("states","props","agents","coalition"):
        p.add_argument("--"+key,type=int)
    p.add_argument("--repeat",type=int)
    p.add_argument("--timeout",type=float,default=60.0,help="Hard wall limit per process, including startup")
    p.add_argument("--memory-mb",type=float,help="Sampled RSS ceiling in MiB; requires psutil")
    p.add_argument("--max-candidates",type=int)
    p.add_argument("--max-replay-steps",type=int,default=100000)
    p.add_argument("--max-certificates",type=int,default=64)
    p.add_argument("--max-cache-entries",type=int,default=10000)
    p.add_argument("--appropriateness",choices=("first-match","global"),default="first-match")
    p.add_argument("--atl-prefilter",action="store_true")
    p.add_argument("--collect-evidence",action="store_true")
    p.add_argument("--seed",type=int,default=42,help="Run-order and PYTHONHASHSEED; model seeds are in metadata")
    p.add_argument("--max-cases",type=int,default=5000)
    p.add_argument("--plan-only",action="store_true")
    p.add_argument("--resume",action="store_true")
    p.add_argument("--retry-unknown",action="store_true")
    args=p.parse_args(argv)
    try:
        modes=select(args.modes,MODES); semantics=select(args.semantics,SEMANTICS)
        args.semantics=",".join(semantics)
        repeats=args.repeat if args.repeat is not None else (1 if args.preset=="smoke" else 3)
        if repeats<1 or not math.isfinite(args.timeout) or args.timeout<=0 or args.seed<0 or args.max_cases<1:
            raise ValueError("Invalid repetition, time, seed or case limit")
        if args.memory_mb is not None and (not math.isfinite(args.memory_mb) or args.memory_mb<=0 or psutil is None):
            raise ValueError("--memory-mb needs a positive limit and installed psutil")
        if args.retry_unknown and not args.resume:
            raise ValueError("--retry-unknown requires --resume")
        out=args.out.resolve()
        if out.exists() and any(out.iterdir()) and not args.resume:
            raise ValueError("Output directory already populated; use --resume or a NEW directory")
        inputs=make_inputs(args)
        plan=[]
        for item in inputs:
            item["problem_id"]=digest({"text":item["text"],"formula":item["formula"],"meta":item["metadata"]})[:20]
            for sem,mode,rep in itertools.product(item["semantics"],modes,range(repeats)):
                if sem not in SEMANTICS:
                    raise ValueError("Invalid custom-case semantics")
                task=dict(problem_id=item["problem_id"],semantics=sem,mode=mode,repetition=rep,
                          model=f"models/{item['problem_id']}.txt",formula=item["formula"],metadata=item["metadata"])
                task["task_id"]=digest(task)[:24]
                plan.append(task)
        if len(plan)>args.max_cases:
            raise ValueError(f"{len(plan)} runs exceed --max-cases {args.max_cases}")
        random.Random(args.seed).shuffle(plan)
        options={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()
                 if k not in {"out","resume","retry_unknown","plan_only"}}
        signature=dict(options=options,code_sha256=code_digest(),environment=environment(),plan_sha256=digest(plan))
        if args.resume:
            if not (out/"manifest.json").exists():
                raise ValueError("Cannot resume without manifest.json")
            old=json.loads((out/"manifest.json").read_text())
            if old["signature"]!=signature:
                raise ValueError("Code, inputs, options, plan or environment changed; choose a NEW output directory")
        else:
            out.mkdir(parents=True,exist_ok=True)
            atomic_json(out/"manifest.json",dict(signature=signature,
                created_utc=datetime.now(timezone.utc).isoformat(),run_count=len(plan),
                note="Same-backend ablations; memoryless and recall k are NOT semantically interchangeable."))
        (out/"models").mkdir(exist_ok=True)
        for item in inputs:
            (out/"models"/(item["problem_id"]+".txt")).write_text(item["text"],encoding="utf-8")
        atomic_json(out/"plan.json",plan)
        print(f"Prepared {len(plan)} isolated runs. Source SHA256: {signature['code_sha256']}",flush=True)
        if args.plan_only:
            return 0
        rows=[]; errors=0
        for i,task in enumerate(plan,1):
            saved=out/"cases"/task["task_id"]/"record.json"
            record=json.loads(saved.read_text()) if saved.exists() else None
            retry=record and args.retry_unknown and record["result"].get("Satisfiability") is None
            if record is None or retry:
                record=run_one(task,args,out)
            row=flatten(record); rows.append(row); write_csv(out/"results.csv",rows)
            errors+=int(row["status"]=="ERROR")
            print(f"[{i}/{len(plan)}] {task['semantics']} {task['mode']} {task['metadata']['family']} "
                  f"{row['status']} wall={row['wall_seconds']:.3f}s",flush=True)
        from summarize import summarize
        report=summarize(out)
        print(f"Results: {out/'results.csv'}; summary: {out/'summary.md'}",flush=True)
        return 2 if report["disagreements"] else (1 if errors else 0)
    except (OSError,ValueError,KeyError,json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
