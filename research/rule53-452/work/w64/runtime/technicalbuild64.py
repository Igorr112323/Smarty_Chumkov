"""Build the four frozen profiling-only packages with no input pairs."""
from pathlib import Path
import sys,json
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from pack64 import *
import dispatch64 as advanced
import exe64
ROOT=HOME/'technical-plugin'
RESULT=HOME/'technical-artifacts'
PINS_X={
    'xa64.py':'587c444c81d2c16ce9b42fcc4c3cdae8a50199339625909cf7a644fe2e5c0381',
    'sem64.py':'561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b',
    'XA-1554.json':'e83c7fba4e8a9a9f9e1732cf8752330128b875f0545e5505f3dd32642535c0a8'
}
MARK='TECH-XA-1554'
def main():
    cap=task_limits()
    check_plan()
    assert not RESULT.exists()
    for n,d in PINS_X.items():assert shafile(ROOT/n)==d
    assert advanced.PLAN==shafile(HOME/'plan-technical.md')
    files=plugin_files(ROOT,['plugin64.py','sem64.py','xa64.py'])
    model=json.loads(read(ROOT/'XA-1554.json'))
    manifest={n:shafile(HOME/n) for n in ('technicalbuild64.py','dispatch64.py','sre64.py','pack64.py','link64.py','budget64.py')}
    write(RESULT/'registration.json',receipt(dict(plan=advanced.PLAN,programs=manifest,sources=PINS_X,
          plugin_sha=sha(files['plugin64.py']),memory=cap())))
    cases={}
    for key in advanced.MODES:
        packet,meta=advanced.make_zip(files,model,model['theta'],MARK,demo=True,mode=key)
        area=RESULT/key/'standard'
        app=emit(area,packet,meta)
        assert exe64.validate(area,meta['zip'])['demo']
        portable=RESULT/key/'portable/app'
        with zipfile.ZipFile(io.BytesIO(packet)) as z:
            for n in z.namelist():
                if not n.endswith('.pyc') and n!='SHA256SUMS.txt':
                    write(portable/n,z.read(n))
        overview={n:meta[n] for n in ('zip','zip_bytes','zip_pass','attempts','model_json','theta','product','link')}
        cases[key]=overview
        print(key,meta['zip'],meta['zip_bytes'],'expressions',meta['link'].get('regex',{}).get('static_expressions'),'modes',meta['bytecode'],'old omissions',meta['attempts'][-1]['omitted'],flush=True)
    assert len({r['model_json'] for r in cases.values()})==1 and len({r['theta'] for r in cases.values()})==1
    write(RESULT/'report.json',receipt(dict(plan=advanced.PLAN,technical_only=True,executed=False,
        source_bytes=sum(map(len,files.values())),model_packed_bytes=meta['model_bytes'],cases=cases,memory=cap())))
    print('Complete',cap(),flush=True)
if __name__=='__main__':main()
