"""Deterministic XP build for the one registered numerical example."""
from pathlib import Path
import sys,json,io,datetime,zipfile
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import p3pack64 as u
import compactexe64 as exe
from bundle64 import task_limits,write,read,shafile,receipt,sha
from budget128 import task_limits
AREA=HOME/'p3-artifacts'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    cap=task_limits()
    u.check_plan()
    assert not AREA.exists()
    inp,cfg=u.xm.example()
    write(AREA/'registration.json',receipt(dict(utc=now(),plan=u.xm.PLAN,logic=u.logic64.PLAN,merged=u.merged64.PLAN,link=u.xm.LINK,legacy=u.fusion.NOTE,
         programs={f:shafile(HOME/f) for f in ['p3pack64.py','p3adapter64.py','cut64.py','xnpack64.py','xnadapter64.py','fastxm64.py','xmadapter64.py','logic64.py','logicadapter64.py','merged64.py','p3build64.py','special64.py','compactexe64.py','budget128.py','forest64.py','auditlt64.py']},
         sources={k:sha(b) for k,b in inp.items()},model=u.xm.WEIGHTS,job=cap())))
    report={}
    source=u.initial(u.SOURCE)
    for mode in ('P3',):
        folder=AREA/'XP-2982'/mode
        raw,meta=u.make_zip(inp,cfg,cfg['theta'],'TECH-XP-2982',demo=True,mode=mode)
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
        if mode=='P3':
            for n,b in plain.items():
                if not n.endswith('.pyc'):write(folder/'portable/app'/n,b)
        report[mode]={n:meta[n] for n in ('zip','zip_bytes','zip_pass','model_json','model_packed','model_bytes',
            'theta','entry63','product','bytecode','identical_rebuild','manifest')}
        report[mode].update(reduction=meta['reduction'],pep=caches,source_legacy_exact=True,attempts=meta['attempts'],graph_sha=(meta['training_graph'] or {}).get('graph_sha'))
        print(mode,meta['zip_bytes'],meta['zip_pass'],meta['model_bytes'],sum(caches.values()),meta['link']['regex']['static_expressions'],flush=True)
    assert len(set(row['model_json'] for key,row in report.items() if key!='P0'))==1
    assert all(row['reduction']['full']==u.xm.WEIGHTS for row in report.values())
    assert all(set(row['reduction']['omitted'])==({'forest.E','forest.T'} if key!='P0' else set()) for key,row in report.items())
    previous=json.loads(read(HOME/'xp-artifacts/report.json'))['cases']['P2']
    assert all(json.loads(receipt(report['P3'][k]))==previous[k] for k in ('theta','model_packed','model_json','model_bytes','entry63','reduction'))
    bad=dict(cfg,forest=dict(cfg['forest']))
    bias,trees=cfg['forest']['W']
    rejected=0
    for size,leaves in ((1,4),(0,2),(2,3),(3,8)):
        altered=[[[[0,0]]*size,[0.]*leaves],*trees[1:]]
        bad['forest']['W']=[bias,altered]
        try:u.xm.check(bad,mode)
        except ValueError:rejected+=1
        else:raise AssertionError(('Invalid format accepted',size,leaves))
    assert rejected==4 and sha(u.xm.exact_json(cfg))==u.xm.WEIGHTS
    write(AREA/'report.json',receipt(dict(utc=now(),plan=u.xm.PLAN,logic=u.logic64.PLAN,merged=u.merged64.PLAN,link=u.xm.LINK,invalid_models_rejected=rejected,cases=report,job=cap())))
    print('Complete',cap(),flush=True)
if __name__=='__main__':main()
