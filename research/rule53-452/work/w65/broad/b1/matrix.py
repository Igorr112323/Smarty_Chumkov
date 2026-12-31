"""B65.1 sequential isolated CPython matrix, preserving both failures and full synthetic evidence."""
import os, subprocess, sys
from pathlib import Path
from admission import B, HERE, ORDERS, VERSIONS, clean, emit, engine, inventory, js, need, read, save, setup, sha, strict
from pairs65 import PAIRS

PAIR_SHA=sha(js(PAIRS))
KEYS={k for k,_,_ in PAIRS}
ERR_KEYS=("answer","document","question","nul","utf","type","backend","question-type")

def detail(exc):
    frames=[]
    t=exc.__traceback__
    while t:
        frames.append([Path(t.tb_frame.f_code.co_filename).name,t.tb_frame.f_code.co_name,t.tb_lineno])
        t=t.tb_next
    return dict(kind=type(exc).__name__,reason=str(exc)[:360],frames=frames)

def differences(a,b):
    result={"fields":0,"numeric_fields":0,"max_absolute":0,"sample":[]}
    def visit(x,y,key):
        if type(x) is type(y) is dict and set(x)==set(y):
            for k in sorted(x):
                visit(x[k],y[k],key+"."+k)
        elif type(x) is type(y) is list and len(x)==len(y):
            for i,(v,w) in enumerate(zip(x,y,strict=True)):
                visit(v,w,key+"["+str(i)+"]")
        elif js(x)!=js(y):
            result["fields"]+=1
            if type(x) in (int,float) and type(y) in (int,float):
                result["numeric_fields"]+=1
                result["max_absolute"]=max(result["max_absolute"],abs(x-y))
            if len(result["sample"])<10:
                result["sample"].append(key)
    visit(a,b,"")
    return result

def check_payload(obs,identity,v,o,runtime):
    need(obs["purpose"]==identity["purpose"] and obs["root"]==identity["root"] and obs["source"]==identity["source"]
         and obs["version"]==v and obs["order"]==o and obs["runtime"]==runtime and obs["package"]=="0.2.3"
         and obs["pairs"]==PAIR_SHA and obs["manifest"]==identity["manifest"] and obs["variant"]==identity["variant"]
         and obs["fast"]==identity["fast"],"worker identity")
    need(set(obs["results"])==set(obs["token_tapes"])==KEYS and sha(js(obs["results"]))==obs["stable_sha"] and
         sha(js(obs["token_tapes"]))==obs["token_sha"] and obs["features"]==5*sum(len(a.split()) for _,a,d in PAIRS)
         and 0<=obs["max_mean_error"]<=1e-10,"worker evidence")
    need(tuple(e[0] for e in obs["errors"])==ERR_KEYS and all(len(e)==4 and type(e[3]) is bool for e in obs["errors"]),"error ledger")
    need({"spanver.module","spanver.product","spanver.feat65","spanver.rule53","spanver.evidence34"}<=set(obs["modules"])
         and set(obs["modules"].values())|set(obs["resources"])<=set(identity["files"]),"sources")
    return obs

def spawn(dest,pins,identity,v,o):
    label="py"+v.replace(".","")+"-"+o
    runtime=pins["versions"][v]
    worker=HERE/"worker.py"
    read(worker,pins["scripts"]["worker.py"])
    argv=[engine(v,runtime),"-I","-B","-S","-X","utf8",str(worker)]
    payload=dict(version=v,runtime=runtime,worker=pins["scripts"]["worker.py"],identity=identity,order=o,pairs=PAIRS,pairs_sha=PAIR_SHA)
    p=subprocess.run(argv,cwd=identity["root"],input=js(payload),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                     env=dict(os.environ),shell=False,creationflags=subprocess.CREATE_NO_WINDOW,check=False)
    stdout=save(dest/(label+".out.json" if p.returncode==0 else label+".stdout"),p.stdout)
    stderr=save(dest/(label+".stderr"),p.stderr)
    rec=dict(version=v,order=o,label=label,exit_code=p.returncode,stdout=stdout,stderr=stderr,stderr_bytes=len(p.stderr))
    if p.returncode!=0:
        rec["failure"]="worker"
        return rec,None
    try:
        obs=check_payload(strict(p.stdout),identity,v,o,runtime)
    except Exception as e:
        rec["failure"]=detail(e)
        return rec,None
    return rec,obs

def matrix(dest,pins,identity):
    root=clean(Path(identity["root"]),True)
    need(dest.parent==B and dest.name.startswith("mock-" if identity["purpose"]=="mock" else "run-"),"output type")
    inventory(root,identity["files"])
    begin=emit(dest/"start.json",dict(schema="broad.1",purpose=identity["purpose"],inputs=identity,
             environment=pins,orders=ORDERS,versions=VERSIONS,pairs=PAIR_SHA,expected=[12,288,96]))
    rows=[]
    baseline=None
    for v in VERSIONS:
        for o in ORDERS:
            # A changed tree is fatal. An ordinary worker failure is preserved and never retried.
            inventory(root,identity["files"])
            rec,obs=spawn(dest,pins,identity,v,o)
            inventory(root,identity["files"])
            rec.update(completed=obs is not None,checked=0,exact=0,errors_ok=0,tapes_equal=0,passed=False)
            if obs is not None:
                if (v,o)==(VERSIONS[0],ORDERS[0]):
                    baseline=obs
                rec.update(checked=len(obs["results"]),errors_ok=sum(e[3] for e in obs["errors"]),
                           output_sha=obs["stable_sha"],token_sha=obs["token_sha"],features=obs["features"],
                           max_mean_error=obs["max_mean_error"],methods=obs["methods"],resources=obs["resources"])
                if baseline is not None:
                    ref=baseline["results"]
                    rec.update(exact=sum(js(obs["results"][k])==js(ref[k]) for k in KEYS),
                               tapes_equal=sum(js(obs["token_tapes"][k])==js(baseline["token_tapes"][k]) for k in KEYS),
                               public_diff=differences(ref,obs["results"]),
                               token_diff=differences(baseline["token_tapes"],obs["token_tapes"]),
                               errors_equal=obs["errors"]==baseline["errors"])
                    rec["passed"]=rec["exact"]==24 and rec["errors_ok"]==8 and rec["errors_equal"] and rec["public_diff"]["fields"]==0
            rec["evidence"]=emit(dest/(rec["label"]+".json"),rec)
            rows.append(rec)
            print(v,o,"completed",rec["completed"],"public",rec["exact"],"errors",rec["errors_ok"],"tapes",rec["tapes_equal"],flush=True)
    need(setup()==pins,"controller changed")
    counts={k:sum(row[k] for row in rows) for k in ("completed","passed","checked","exact","errors_ok","tapes_equal")}
    ok=counts["passed"]==counts["completed"]==12 and counts["checked"]==counts["exact"]==288 and counts["errors_ok"]==96
    return dict(schema="broad.1",purpose=identity["purpose"],release_checked=identity["purpose"]=="candidate",
                start=begin,comparison_to=[VERSIONS[0],ORDERS[0]],counts=counts,
                passed=ok,public_compact_pass=ok if identity["purpose"]=="candidate" else None,
                token_tapes_exact=counts["tapes_equal"]==288,rows=rows)

def finish(dest,report):
    index={p.name:sha(read(p,cap=16_000_000)) for p in dest.iterdir() if p.is_file()}
    report["inventory"]=index
    target="complete.json" if report["passed"] else "failed.json"
    result=emit(dest/target,report)
    print(report["purpose"],target,result,report["counts"],flush=True)
    return 0 if report["passed"] else 1
