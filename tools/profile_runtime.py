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
        def predict():
            from spanver.model_score import verify_model
            return verify_model(answer,document,a.weights,a.head)
    else:predict=lambda:verify(answer,document)
    profile=cProfile.Profile()
    result={'backend':a.backend,'size':a.size,'phase':a.phase,'weights':str(a.weights),'head':str(a.head)}
    if a.phase=='warm':
        t=time.perf_counter();predict();result['cold_seconds']=time.perf_counter()-t
    # Cold attribution is a DIFFERENT fresh worker; never pollute/replace the
    # unprofiled cold number or compare these instrumented numbers with gates.
    t=time.perf_counter();profile.enable();predict();profile.disable()
    result[a.phase+'_cprofile_seconds']=time.perf_counter()-t
    data=[]
    for (filename,line,name),(primitive,calls,total,cumulative,_) in pstats.Stats(profile).stats.items():
        data.append({'function':str(filename)+':'+str(line)+':'+name,'calls':calls,
                     'self_seconds':total,'cumulative_seconds':cumulative})
    result[a.phase+'_cprofile_top']=sorted(data,key=lambda x:-x['cumulative_seconds'])[:45]
    print(json.dumps(result))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--worker',action='store_true')
    p.add_argument('--backend',choices=('lexical','model'));p.add_argument('--size',type=int)
    p.add_argument('--phase',choices=('cold','warm'),default='warm')
    p.add_argument('--weights',default='models/rubert-tiny2');p.add_argument('--head',default=str(ROOT/'spanver/model_head.json'));p.add_argument('--out',default='out/decoder/runtime-profile.json');a=p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('SPANVER_ACCEPTANCE'):p.error('CI only, never held')
    if a.worker:return worker(a)
    rows=[]
    for backend in ('lexical','model'):
        for size in (1000,50000):
            row={}
            for phase in ('warm','cold'):
                result=subprocess.run([sys.executable,__file__,'--worker','--phase',phase,'--backend',backend,'--size',str(size),'--weights',a.weights,'--head',a.head],
                                      capture_output=True,text=True,check=True,timeout=120)
                row.update(json.loads(result.stdout.splitlines()[-1]))
            row.pop('phase');rows.append(row)
    write_json(a.out,{'provenance':provenance(),'scope':'CI cProfile attribution only; overhead means these are NOT frozen benchmark gates',
                     'rows':rows,'cold_profile_is_separate_worker':True,'cross_request_user_text_cache':False})
    return 0


if __name__=='__main__':raise SystemExit(main())
