"""Publish only the measured archives and aggregate, open evidence."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect63 import *
from additional63 import *
def prepare_extra():
    publish(['S/ablation/start.json','S/ablation/validation.json','uncertainty.json',
            'optional/runtime.json','function/operations/paired030.json','function/operations/unpacked030.json'])
    for name in ('folds','events'):
        path=w/('logs-live'+('fold' if name=='folds' else 'audit')+'63.txt')
        val=json.loads(path.read_text('utf8').strip().splitlines()[-1])
        jot(ev/'audit'/('check-'+name+'.json'),val)
    src=b/'evidence'
    ensure(src/'annotation.json',ANNOTATION)
    copy(src/'annotation.json',ev/'audit/annotation.json')
    old=ensure(src/'functional.json',FUNCTIONAL)
    small={n:old[n] for n in ('fixture_sha','test_sha','m7','protocol_version','utc','zip_sha')}
    assert all(type(x)==int for row in old['m7'].values() for x in row['counts'].values())
    jot(ev/'audit/previous_m7.json',dict(small,original=FUNCTIONAL))
    for n in ('foldmix','diagnostic'):
        path=w/'calibration'/(n+'.json')
        d=read(path)
        if n=='foldmix':
            for item in d['data'].values():
                for a in 'ACT':
                    d0=item[a]
                    d0['number']=len(d0['rows'])
                    d0['counter_hash']=digest(d0.pop('rows'))
        else:
            for item in d['fold'].values():
                item['counter_hash']=digest(item.pop('observations'))
        jot(ev/'calibration'/(n+'.json'),dict(d,aggregate_of=filehash(path)))
    for name,it,rel,out in cases(w):
        package(w/rel,it,it)
        copy(w/rel,k/out)
        print('Validated',out,it['sha256'],flush=True)
    stats=tab.procedure(ev,read(ev/'slate.json')['plan_stage_order'],read(ev/'validation/complete.json'),True)[0]
    out=diagnostics(ev,code,k,stats)
    for n,d in out.items():
        put(k/'tables'/n,csvbytes(d))
        print('Rows',n,len(d),flush=True)
    copy(code/'additional63.py',k/'tools/additional63.py')
if __name__=='__main__':
    if not __debug__:raise SystemExit('need asserts')
    prepare_extra()
