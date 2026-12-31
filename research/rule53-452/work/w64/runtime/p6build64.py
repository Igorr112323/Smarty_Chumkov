"""Deterministic XP build for the one registered numerical example."""
from pathlib import Path
import sys,json,io,datetime,zipfile
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import p6pack64 as u
import ctypes as ct,shell64 as win
from bundle64 import PACKED
import compactexe64 as exe
from bundle64 import task_limits,write,read,shafile,receipt,sha
from budget128 import task_limits
AREA=HOME/'p6-artifacts'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def native(folder,expected):
    assert shafile(HOME/'shell64.py')=='59fdad96dc81ee08508e0db60a70cce5c61e7a2238569d3f3769b627e6e53088'
    win.ROOT=AREA
    incoming=folder/PACKED
    details=dict(path=str(incoming),sha256=expected,rows=win.manifest(read(incoming),True))
    shell=ct.WinDLL('shell32')
    ole=ct.WinDLL('ole32')
    shell.SHCreateItemFromParsingName.restype=win.HRESULT
    shell.SHCreateItemFromParsingName.argtypes=(win.wt.LPCWSTR,win.VOID,win.VOID,win.OUT)
    ole.CoInitializeEx.argtypes=(win.VOID,win.wt.DWORD)
    ole.CoInitializeEx.restype=win.HRESULT
    ole.CoUninitialize.argtypes=()
    ole.CoUninitialize.restype=None
    win.ok(ole.CoInitializeEx(None,2),'CoInitializeEx')
    try:result=win.verify(shell,'P6-original',details)
    finally:ole.CoUninitialize()
    assert result['success'] and result['files_ok']==len(details['rows'])
    return result
def main():
    cap=task_limits()
    u.check_plan()
    assert not AREA.exists()
    valid=json.loads(read(HOME/'technical-24-p5/complete.json'))
    assert valid['verified'] and valid['archive']['zip']==u.P5 and not valid['errors']
    inp,cfg=u.xm.example()
    write(AREA/'registration.json',receipt(dict(utc=now(),plan=u.PLAN,source_plan=u.xm.PLAN,logic=u.logic64.PLAN,merged=u.merged64.PLAN,link=u.xm.LINK,legacy=u.fusion.NOTE,
         programs={f:shafile(HOME/f) for f in ['p6pack64.py','p6build64.py','p5pack64.py','project64.py','p5build64.py','p4pack64.py','p4build64.py','asset64.py','standard64.py','shell64.py','p3pack64.py','p3adapter64.py','cut64.py','xnpack64.py','xnadapter64.py','fastxm64.py','xmadapter64.py','logic64.py','logicadapter64.py','merged64.py','p3build64.py','special64.py','compactexe64.py','budget128.py','forest64.py','auditlt64.py']},
         sources={k:sha(b) for k,b in inp.items()},model=u.xm.WEIGHTS,job=cap())))
    report={}
    source=u.initial(u.SOURCE)
    for mode in ('P6',):
        folder=AREA/'XP-2982'/mode
        raw,meta=u.make_zip(inp,cfg,cfg['theta'],'TECH-XP-2982',demo=True,mode=mode)
        assert meta['bytecode']==u.VERSIONS and meta['identical_rebuild']
        assert meta['without_reader']['attempts'][0]['omitted']==['splits.json'] and meta['link']['short_entry63_import']
        app=u.emit(folder/'standard',raw,meta)
        exe.validate(folder/'standard',meta['zip'])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            plain={k:z.read(k) for k in z.namelist() if k!='SHA256SUMS.txt'}
            caches={i.filename:i.compress_size for i in z.infolist() if i.filename.endswith('.pyc')}
        for k in u.RESOURCES:
            n='spanver/'+k
            assert source[n]==plain[n]
        if mode=='P6':
            for n,b in plain.items():
                if not n.endswith('.pyc'):write(folder/'portable/app'/n,b)
        report[mode]={n:meta[n] for n in ('zip','zip_bytes','zip_pass','model_json','model_packed','model_bytes',
            'theta','entry63','product','bytecode','identical_rebuild','manifest')}
        report[mode].update(browser=meta['browser'],reduction=meta['reduction'],pep=caches,source_legacy_exact=True,attempts=meta['attempts'],graph_sha=(meta['training_graph'] or {}).get('graph_sha'))
        print(mode,meta['zip_bytes'],meta['zip_pass'],meta['model_bytes'],sum(caches.values()),meta['link']['regex']['static_expressions'],flush=True)
    assert len(set(row['model_json'] for key,row in report.items() if key!='P0'))==1
    assert all(row['reduction']['full']==u.xm.WEIGHTS for row in report.values())
    assert all(set(row['reduction']['omitted'])==({'forest.E','forest.T'} if key!='P0' else set()) for key,row in report.items())
    previous=json.loads(read(HOME/'p5-artifacts/report.json'))['cases']['P5']
    assert all(json.loads(receipt(report['P6'][k]))==previous[k] for k in ('theta','model_packed','model_json','model_bytes','entry63','reduction'))
    assert report['P6']['product']==previous['product'] and report['P6']['pep']==previous['pep']
    bad=dict(cfg,forest=dict(cfg['forest']))
    bias,trees=cfg['forest']['W']
    rejected=0
    for size,leaves in ((1,4),(0,2),(2,3),(3,8)):
        altered=[[[[0,0]]*size,[0.]*leaves],*trees[1:]]
        bad['forest']['W']=[bias,altered]
        try:u.xm.check(bad,'P3')
        except ValueError:rejected+=1
        else:raise AssertionError(('Invalid format accepted',size,leaves))
    assert rejected==4 and sha(u.xm.exact_json(cfg))==u.xm.WEIGHTS
    assert meta['zip_pass'] and meta['without_reader']['zip']==u.P5 and meta['input_form']['zip']==u.project64.ZIP
    result=native(folder/'standard',meta['zip'])
    write(AREA/'shell.json',receipt(result))
    print('Windows Shell',result['files_ok'],meta['zip'],flush=True)
    write(AREA/'report.json',receipt(dict(utc=now(),plan=u.PLAN,source_plan=u.xm.PLAN,logic=u.logic64.PLAN,merged=u.merged64.PLAN,link=u.xm.LINK,invalid_models_rejected=rejected,cases=report,job=cap())))
    print('Complete',cap(),flush=True)
if __name__=='__main__':main()
