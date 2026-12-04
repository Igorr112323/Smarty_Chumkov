"""CI-only attribution, NOT gate timings (cProfile overhead explicitly retained)."""
import argparse
import cProfile
import json
import os
from pathlib import Path
import pstats
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools.benchmark_protocol import fixture
from tools.protocol_common import provenance, write_json


def worker(a):
    from spanver.module import verify
    answer,document=fixture(a.size),fixture(min(a.size,5000))
    if a.backend=='model':
        from spanver.model_score import verify_model
        predict=lambda:verify_model(answer,document,a.weights)
    else:predict=lambda:verify(answer,document)
    t=time.perf_counter();predict();cold=time.perf_counter()-t
    profile=cProfile.Profile();profile.enable();predict();profile.disable()
    data=[]
    for (filename,line,name),(primitive,calls,total,cumulative,_) in pstats.Stats(profile).stats.items():
        data.append({'function':str(filename)+':'+str(line)+':'+name,'calls':calls,
                     'self_seconds':total,'cumulative_seconds':cumulative})
    print(json.dumps({'backend':a.backend,'size':a.size,'cold_seconds':cold,
                     'warm_cprofile_top':sorted(data,key=lambda x:-x['cumulative_seconds'])[:35]}))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--worker',action='store_true')
    p.add_argument('--backend',choices=('lexical','model'));p.add_argument('--size',type=int)
    p.add_argument('--weights',default='models/rubert-tiny2');p.add_argument('--out',default='out/decoder/runtime-profile.json');a=p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('SPANVER_ACCEPTANCE'):p.error('CI only, never held')
    if a.worker:return worker(a)
    rows=[]
    for backend in ('lexical','model'):
        for size in (1000,50000):
            result=subprocess.run([sys.executable,__file__,'--worker','--backend',backend,'--size',str(size),'--weights',a.weights],
                                  capture_output=True,text=True,check=True,timeout=120)
            rows.append(json.loads(result.stdout.splitlines()[-1]))
    write_json(a.out,{'provenance':provenance(),'scope':'CI cProfile attribution only; overhead means these are NOT frozen benchmark gates',
                     'rows':rows,'cross_request_user_text_cache':False})
    return 0


if __name__=='__main__':raise SystemExit(main())
