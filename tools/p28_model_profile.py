"""One warmed model-profile observation on synthetic text only."""
import cProfile,json,os,pstats,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT))
from tools.benchmark_protocol import fixture
from spanver.model_score import verify_model
answer=fixture(1000);doc=fixture(1000);weights='models/rubert-tiny2';head='spanver/model_head.json'
t=time.perf_counter();first=verify_model(answer,doc,weights,head);cold=time.perf_counter()-t
p=cProfile.Profile();t=time.perf_counter();p.enable();second=verify_model(answer,doc,weights,head);p.disable();elapsed=time.perf_counter()-t;assert first['spans']==second['spans']
stats=pstats.Stats(p);items=sorted(stats.stats.items(),key=lambda x:x[1][3],reverse=True)[:20]
rows=[{'function':f'{Path(k[0]).name}:{k[1]}:{k[2]}','calls':v[1],'self_seconds':v[2],'cumulative_seconds':v[3]} for k,v in items]
r={'workload':'1000 answer/1000 document synthetic; one warm call profiled, cProfile adds overhead','backend':'model (not frozen TV0/e6)','cold_seconds':cold,'profiled_warm_seconds':elapsed,'top':rows,'run_id':os.getenv('GITHUB_RUN_ID')};text=json.dumps(r,separators=(',',':'));Path('out').mkdir(exist_ok=True);Path('out/p28-profile.json').write_text(json.dumps(r,indent=2)+'\n');print('::notice title=P28-MODEL-PROFILE::'+text,flush=True)
