"""Recover the W4 report after a tuple-to-list mismatch in reporting. Never rewrite a ZIP or prior result."""
from pathlib import Path
import sys,json,io,zipfile,datetime
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import w4pack64 as u
import compactexe64 as exe
from bundle64 import write,read,shafile,receipt,sha
from budget128 import task_limits
AREA=HOME/'w4-artifacts'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    cap=task_limits()
    u.check_plan()
    mode='W4'
    folder=AREA/'XN-6229'/mode
    path=folder/'standard'
    assert not (AREA/'report.json').exists()
    meta=json.loads(read(path/'receipt.json'))
    auto=json.loads(read(AREA/'registration.json'))
    assert all(shafile(HOME/k)==v for k,v in auto['programs'].items())
    source=u.initial(u.SOURCE)
    method=meta['reduction']['method']
    assert method==[2,.5,.3,[1.2,.3,.25],True]
    old=json.loads(read(HOME/'xn-artifacts/report.json'))['cases']['W2']
    assert all(meta[k]==old[k] for k in ('theta','model_packed','model_json','model_bytes','entry63','reduction'))
    assert meta['identical_rebuild'] and meta['demo'] and meta['bytecode']==['3.10.11']
    exe.validate(path,meta['zip'])
    raw=read(path/u.PACKED)
    assert sha(raw)==meta['zip']
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        plain={k:z.read(k) for k in z.namelist() if k!='SHA256SUMS.txt'}
        caches={i.filename:i.compress_size for i in z.infolist() if i.filename.endswith('.pyc')}
    for k in u.RESOURCES:
        n='spanver/'+k
        assert source[n]==plain[n]
    for n,b in plain.items():
        assert read(path/'app'/n)==b
        if not n.endswith('.pyc'):assert read(folder/'portable/app'/n)==b
    inp,cfg=u.xm.example()
    fresh,again=u.once(inp,cfg,cfg['theta'],'TECH-XN-6229',demo=True,mode=mode)
    assert raw==fresh and json.loads(receipt(dict(again,identical_rebuild=True)))==meta
    assert type(again['reduction']['method']) is tuple and list(method)==method
    case={n:meta[n] for n in ('zip','zip_bytes','zip_pass','model_json','model_packed','model_bytes',
            'theta','entry63','product','bytecode','identical_rebuild','manifest')}
    case.update(reduction=meta['reduction'],pep=caches,source_legacy_exact=True,attempts=meta['attempts'],graph_sha=(meta['training_graph'] or {}).get('graph_sha'))
    write(AREA/'report.json',receipt(dict(utc=now(),plan=u.cut64.PLAN,xn_plan=u.xm.PLAN,logic=u.logic64.PLAN,
        merged=u.merged64.PLAN,link=u.xm.LINK,cases={mode:case},job=cap(),recovery=shafile(Path(__file__).resolve()),
        correction='In-memory method tuple in original reporting was compared with a JSON list. Canonical receipts match fully. ZIP unchanged.')))
    print('Unchanged',meta['zip'],cap())
if __name__=='__main__':main()
