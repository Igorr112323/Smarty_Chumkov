"""Dual-target verified E2 headers and stock portable bytecode. No detector invocation."""
from pathlib import Path
import io,sys,datetime,zipfile,json
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import task_limits,write,read,shafile,receipt,PACKED,sha
import speed64 as u
import speedexe64 as exe
import assets4a as a
ART=HOME/'speed-artifacts'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    cap=task_limits()
    a.require()
    u.check_plan()
    assert not ART.exists()
    cfg=a.xs()
    p=a.plugin('XS')
    write(ART/'registration.json',receipt(dict(utc=now(),plan=u.e2.PLAN,parent_plan=a.PLAN,
       programs={n:shafile(HOME/n) for n in ('e2cache64.py','speed64.py','speedexe64.py','speedbuild64.py')},
       sources={n:v for n,v in a.PINS.items() if n in ('xs/xs64.py','runtime/technical-plugin/sem64.py')},cpu=cap())))
    report={}
    data=read(u.SOURCE/'spanver/entry63.py')
    generated,cache=u.e2.generate(data)
    write(ART/'cache.json',receipt(cache))
    print('Original',len(data),'new',len(generated),'expressions',cache['versions']['3.10.11']['expression_count'],flush=True)
    for mode in u.MODES:
        path=ART/'XS'/mode
        raw,m=u.make_zip(p,cfg,cfg['theta'],'TECH-XS',demo=True,mode=mode)
        assert m['bytecode']==list(u.CPYTHONS) and m['link']['short_entry63_import']
        assert m['identical_rebuild']
        app=u.emit(path/'standard',raw,m)
        exe.validate(path/'standard',m['zip'])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            plain={n:z.read(n) for n in z.namelist() if n!='SHA256SUMS.txt'}
            breakdown={n:i.compress_size for i in z.infolist() if (n:=i.filename).endswith('.pyc')}
        assert len(breakdown)==4
        if mode in ('V2','V3'):
            for n,v in plain.items():
                if not n.endswith('.pyc'):write(path/'portable/app'/n,v)
        trim={k:v for k,v in plain.items() if k!='spanver/ranker_weights_v26.zlib'}
        trim['README.txt']+='Опциональная ranker_weights_v26.zlib отсутствует. Только оценка объёма.\n'.encode('utf8')
        estimate,_=u.archive(trim)
        report[mode]={k:m[k] for k in ['zip','zip_bytes','zip_pass','model_json','theta','product','entry63','original_entry63',
              'bytecode','identical_rebuild','manifest','legacy_json']}
        report[mode].update(only_estimate_no_v26=len(estimate),pyc_sizes=breakdown)
        print(mode,m['zip_bytes'],m['zip_pass'],'estimate without v26',len(estimate),breakdown,flush=True)
    write(ART/'report.json',receipt(dict(utc=now(),plan=u.e2.PLAN,cases=report,job=cap())))
    print('Done',cap(),flush=True)
if __name__=='__main__':main()
