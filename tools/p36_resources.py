"""Synthetic resource characterization; no corpus, VAL, held or fitting."""
import json, os, platform, resource, subprocess, sys
from pathlib import Path

def count(root):
    total=allocated=files=0; seen=set()
    for base,dirs,names in os.walk(root,followlinks=False):
        for name in names:
            p=Path(base)/name
            if p.is_symlink(): continue
            st=p.stat(); key=(st.st_dev,st.st_ino)
            if key in seen: continue
            seen.add(key); files+=1;total+=st.st_size;allocated+=st.st_blocks*512
    return {'logical_bytes':total,'allocated_bytes':allocated,'regular_files':files}

worker = '''
import json,resource,sys
from spanver.module import verify
from spanver.model_score import verify_model
text=('Лаборатория изучает свойства материалов. Исследование проводится при температуре двадцать градусов. '*12)[:1000]
x=verify(text,text) if sys.argv[1]=='lexical' else verify_model(text,text,'/tmp/p34-model')
print(json.dumps({'backend':sys.argv[1],'valid':isinstance(x['spans'],list),'answer_risk':x['answer_risk'],'peak_rss_kib_linux':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))
'''
rows=[]
for backend,limit in [('lexical',4),('model',8)]:
 def restrict():
  maximum=limit*1024**3;resource.setrlimit(resource.RLIMIT_AS,(maximum,maximum))
  allowed=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,set(allowed[:2]))
 result=subprocess.run([sys.executable,'-c',worker,backend],capture_output=True,text=True,timeout=120,preexec_fn=restrict)
 try: payload=json.loads(result.stdout.strip().splitlines()[-1])
 except (ValueError,IndexError):payload={'error_tail':result.stderr[-2000:]}
 rows.append({'backend':backend,'rlimit_as_gib':limit,'cpu_affinity_count':2,'returncode':result.returncode,'result':payload})
venv=Path(sys.prefix);site=venv/'lib'/f'python{sys.version_info.major}.{sys.version_info.minor}'/'site-packages'
report={'platform':platform.platform(),'environment':'P34/P36 pip venv includes PyPI CUDA-enabled torch and pytest; not a minimal CPU-only installation; excludes system Python and model weights', 'site_packages':count(site),'venv_total':count(venv),'model_weight_file_bytes':Path('/tmp/p34-model/pytorch_model.bin').stat().st_size,'rows':rows,'caveat':'RLIMIT_AS caps virtual address space, not physical RAM or Windows job objects. Short synthetic 1k, not a 2M workload or min-RAM certification.'}
Path('docs/reports/p36-resources-synthetic.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,indent=2))
