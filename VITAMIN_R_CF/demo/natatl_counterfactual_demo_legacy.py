#!/usr/bin/env python3
"""Offline localhost demonstration. Each verification runs in an isolated process."""
from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
EXAMPLES=ROOT/"examples/natatl_cf"
PAGE=Path(__file__).with_name("natatl_counterfactual_demo.html")


def execute(payload):
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    model=payload.get("model","")
    formula=payload.get("formula","")
    semantics=payload.get("semantics","recall")
    mode=payload.get("mode","full")
    timeout=float(payload.get("timeout",15))
    if not isinstance(model,str) or len(model.encode())>1_000_000 or not model.strip():
        raise ValueError("Supply a nonempty TXT model of at most 1 MB")
    if not isinstance(formula,str) or not formula.strip() or len(formula)>10000:
        raise ValueError("Supply a valid-size formula")
    if semantics not in {"memoryless","recall"} or mode not in {"baseline","cache","cex","combined","full"}:
        raise ValueError("Unsupported semantics or optimization mode")
    if not 0.1<=timeout<=300:
        raise ValueError("Use a per-run timeout between 0.1 and 300 seconds")
    modes=["baseline",mode] if payload.get("compare") and mode!="baseline" else [mode]
    output=[]
    env=dict(os.environ)
    env["PYTHONPATH"]=str(ROOT)+os.pathsep+env.get("PYTHONPATH","")
    with tempfile.TemporaryDirectory(prefix="vitamin_cf_") as folder:
        folder=Path(folder);path=folder/"model.txt";path.write_text(model,encoding="utf-8")
        for selected in modes:
            result=folder/(selected+".json")
            cmd=[sys.executable,"-m","model_checker.natatl_cli","--model",str(path),
                 "--formula",formula,"--semantics",semantics,"--mode",selected,
                 "--json",str(result),"--collect-evidence","--timeout",str(timeout)]
            if payload.get("atl"):
                cmd.append("--atl-prefilter")
            if semantics=="memoryless":
                cmd += ["--appropriateness",payload.get("appropriateness","first-match")]
            begin=perf_counter()
            with (folder/(selected+".stdout")).open("w") as out, (folder/(selected+".stderr")).open("w") as err:
                try:
                    subprocess.run(cmd,cwd=ROOT,env=env,stdout=out,stderr=err,timeout=timeout,check=False)
                    answer=json.loads(result.read_text()) if result.exists() else {
                        "Status":"ERROR","Satisfiability":None,"Error":"No result from worker"}
                except subprocess.TimeoutExpired:
                    answer={"Status":"UNKNOWN_TIMEOUT","Satisfiability":None,"State Set Complete":False}
            output.append(dict(mode=selected,elapsed=perf_counter()-begin,result=answer))
    return {"runs":output}


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind="application/json; charset=utf-8"):
        raw=body if isinstance(body,bytes) else json.dumps(body).encode()
        self.send_response(status);self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers();self.wfile.write(raw)

    def do_GET(self):
        if self.path=="/":
            self.send(200,PAGE.read_bytes(),"text/html; charset=utf-8")
        elif self.path=="/api/examples":
            cases=json.loads((EXAMPLES/"cases.json").read_text())
            self.send(200,[dict(name=c["id"],formula=c["formula"],
                text=(EXAMPLES/c["model"]).read_text()) for c in cases])
        else:
            self.send(404,{"error":"Not found"})

    def do_POST(self):
        if self.path!="/api/check":
            return self.send(404,{"error":"Not found"})
        try:
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                raise ValueError("Content-Type must be application/json")
            origin = self.headers.get("Origin")
            if origin and urlsplit(origin).netloc != self.headers.get("Host"):
                raise ValueError("Cross-origin requests are not accepted")
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=1_100_000:
                raise ValueError("Request body too large or empty")
            answer=execute(json.loads(self.rfile.read(size)))
            self.send(200,answer)
        except (ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
            self.send(400,{"error":str(exc)})
        except Exception as exc:
            self.send(500,{"error":f"{type(exc).__name__}: {exc}"})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--port",type=int,default=8765)
    args=p.parse_args()
    if not 1024<=args.port<=65535:
        p.error("Use a port in 1024..65535")
    server=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    print(f"VITAMIN-R local demo: http://127.0.0.1:{args.port}  (Ctrl+C to stop)",flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__=="__main__":
    main()
