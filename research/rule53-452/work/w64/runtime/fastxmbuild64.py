"""Deterministic XM build for the one registered numerical example."""
from pathlib import Path
import sys,json,io,datetime,zipfile
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import fastxmpack64 as u
import compactexe64 as exe
from bundle64 import task_limits,write,read,shafile,receipt,sha
from budget128 import task_limits
AREA=HOME/'fastxm-artifacts'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    cap=task_limits()
    u.check_plan()
    assert not AREA.exists()
    inp,cfg=u.xm.example()
    write(AREA/'registration.json',receipt(dict(utc=now(),plan=u.fast.PLAN,xm_plan=u.xm.PLAN,logic=u.logic64.PLAN,merged=u.merged64.PLAN,link=u.xm.LINK,legacy=u.fusion.NOTE,
         programs={f:shafile(HOME/f) for f in ['fastxmpack64.py','xmadapter64.py','fastxm64.py','logic64.py','logicadapter64.py','merged64.py','fastxmbuild64.py','special64.py','compactexe64.py','budget128.py','forest64.py','auditlt64.py']},
         sources={k:sha(b) for k,b in inp.items()},model=u.xm.WEIGHTS,job=cap())))
    report={}
    source=u.initial(u.SOURCE)
    for mode in ('V1','V2','V3'):
        folder=AREA/'XM-3127'/mode
        raw,meta=u.make_zip(inp,cfg,cfg['theta'],'TECH-XM-3127',demo=True,mode=mode)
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
        if mode=='V2':
            for n,b in plain.items():
                if not n.endswith('.pyc'):write(folder/'portable/app'/n,b)
        report[mode]={n:meta[n] for n in ('zip','zip_bytes','zip_pass','model_json','model_packed','model_bytes',
            'theta','entry63','product','bytecode','identical_rebuild','manifest')}
        report[mode].update(reduction=meta['reduction'],pep=caches,source_legacy_exact=True,attempts=meta['attempts'],graph_sha=(meta['training_graph'] or {}).get('graph_sha'))
        print(mode,meta['zip_bytes'],meta['zip_pass'],meta['model_bytes'],sum(caches.values()),meta['link']['regex']['static_expressions'],flush=True)
    assert len(set(row['model_json'] for key,row in report.items()))==1
    write(AREA/'report.json',receipt(dict(utc=now(),plan=u.fast.PLAN,xm_plan=u.xm.PLAN,logic=u.logic64.PLAN,merged=u.merged64.PLAN,link=u.xm.LINK,cases=report,job=cap())))
    print('Complete',cap(),flush=True)
if __name__=='__main__':main()
