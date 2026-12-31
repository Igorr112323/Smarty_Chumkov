"""Deterministic XD build for the one registered numerical example."""
from pathlib import Path
import sys,json,io,datetime,zipfile
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import specialized64 as u
import compactexe64 as exe
from bundle64 import task_limits,write,read,shafile,receipt,sha
from budget128 import task_limits
AREA=HOME/'specialized-artifacts'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    cap=task_limits()
    u.check_plan()
    assert not AREA.exists()
    inp,cfg=u.fusion.example()
    write(AREA/'registration.json',receipt(dict(utc=now(),plan=u.special64.PLAN,compute=u.compute64.PLAN,compact=u.forest64.PLAN,xd=u.fusion.PLAN,legacy=u.fusion.NOTE,
         programs={f:shafile(HOME/f) for f in ['specialized64.py','special64.py','compute64.py','fusion64.py','specialbuild64.py','compactexe64.py','budget128.py','forest64.py','auditlt64.py']},
         sources=u.fusion.SOURCES,model=u.fusion.WEIGHTS,job=cap())))
    report={}
    source=u.initial(u.SOURCE)
    for mode in ('M1','M2','M3'):
        folder=AREA/'XD-251'/mode
        raw,meta=u.make_zip(inp,cfg,cfg['theta'],'TECH-XD-251',demo=True,mode=mode)
        assert meta['bytecode']==['3.10.11'] and meta['identical_rebuild']
        assert meta['attempts'][0]['omitted']==['splits.json'] and meta['link']['short_entry63_import']
        app=u.emit(folder/'standard',raw,meta)
        exe.validate(folder/'standard',meta['zip'])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            plain={k:z.read(k) for k in z.namelist() if k!='SHA256SUMS.txt'}
            caches={i.filename:i.compress_size for i in z.infolist() if i.filename.endswith('.pyc')}
        for k in u.RESOURCES:
            n='spanver/'+k
            assert source[n]==plain[n]
        if mode=='M3':
            for n,b in plain.items():
                if not n.endswith('.pyc'):write(folder/'portable/app'/n,b)
        report[mode]={n:meta[n] for n in ('zip','zip_bytes','zip_pass','model_json','model_packed','model_bytes',
            'theta','entry63','product','bytecode','identical_rebuild','manifest')}
        report[mode].update(pep=caches,source_legacy_exact=True,attempts=meta['attempts'],graph_sha=(meta['training_graph'] or {}).get('graph_sha'))
        print(mode,meta['zip_bytes'],meta['zip_pass'],meta['model_bytes'],sum(caches.values()),meta['link']['regex']['static_expressions'],flush=True)
    assert len(set(row['model_json'] for row in report.values()))==1
    write(AREA/'report.json',receipt(dict(utc=now(),plan=u.special64.PLAN,compute=u.compute64.PLAN,compact=u.forest64.PLAN,xd=u.fusion.PLAN,cases=report,job=cap())))
    print('Complete',cap(),flush=True)
if __name__=='__main__':main()
