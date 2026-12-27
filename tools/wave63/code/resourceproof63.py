"""Validate recorded launch, job limit and source parity on separate artificial documents."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import *
DS=[[1291,32199],[2386,52431],[187433,250393],[1907,1982465],[1999907,1994021]]
def hardware(ev,source):
    scope=ev/'resources'
    cases=scope/'observations'
    d=read(cases/'completed.json')
    meta=ensure(cases/'start.json',d['start'])
    reg=ensure(scope/'registration.json',meta['registration'])
    assert not meta['test'] and meta['cases']==DS and meta['time_limit']==240 and meta['bytes']==2_000_000_000
    assert meta['cpu'].bit_count()==2
    build=ensure(ev/'function/operations/identity.json',reg['identity'])
    assert meta['identity']==reg['identity']
    assert reg['freeze']==build['frozen']==filehash(ev/'frozen.json')
    assert reg['plan']==meta['plan']==filehash(scope/'plan.md')=='ec24c390b7fcf3e0d7fe7919f427c76da645c15caea921681b177d4f28fcdad8'
    assert meta['zip']==build['zip'] and meta['exe']==build['exe']
    assert meta['py10']==read(ev/'audit/environmentF.json')['python310_exe']
    for key,n in [('script','bounded63'),('job','job63'),('service','service63')]:
        assert meta[key]==filehash(source/'code'/(n+'.py'))
    sat([build['utc'],reg['utc'],meta['utc']])
    last=meta['utc']
    rows=[]
    for i,(t,nd) in enumerate(zip(d['trials'],DS,strict=True)):
        for mode,row in zip(('zip310','exe'),t['results'],strict=True):
            path=cases/('case'+str(i))/(mode+'.json')
            assert read(path)==row
            pre=ensure(path.with_suffix('.start.json'),row['start'])
            assert pre['initial']==d['start'] and pre['index']==i==row['case'] and mode==pre['mode']==row['mode']
            assert [row['answer_chars'],row['document_chars']]==pre['sizes']==nd
            sat([last,pre['utc'],row['utc'],d['utc']]);last=row['utc']
            assert row['cap']==meta['bytes']//4096*4096 and row['affinity']==meta['cpu'] and row['elapsed_ns']>0
            if row['valid']:
                assert row['mask_observed'] and row['status']=='finished' and row['exit']==0 and not row['issue']
                assert 0<row['one']<=row['peak']<=row['cap']
                assert len(row['output'])==64 and row['tokens']>0 and row['spans']>=0
            rows.append(dict(case=i,format=mode,requested=meta['bytes'],effective=row['cap'],logical_processors=meta['cpu'].bit_count(),
                 chars_A=nd[0],chars_D=nd[1],peak_group=row['peak'],largest_process=row['one'],token_count=row['tokens'],
                 spans=row['spans'],success=row['valid'],same_pair=t['success'],input_a=row['a'],input_d=row['d'],
                 output=row['output'],receipt=filehash(path)))
        a,b=t['results']
        assert (a['a'],a['d'])==(b['a'],b['d'])
        assert t['success']==(a['valid'] and b['valid'] and a['output']==b['output'])
    assert d['all_pass']==all(t['success'] for t in d['trials'])
    return rows
if __name__=='__main__':
    from collect63 import copy,k,w,ev,put
    assert __debug__
    names=['plan.md','registration.json','observations/start.json','observations/completed.json']
    for i in range(5):
        names+=['observations/case'+str(i)+'/'+kind+s for kind in ('zip310','exe') for s in ('.start.json','.json')]
    for n in names:copy(w/'publication/resources'/n,ev/'resources'/n)
    rows=hardware(ev,w)
    put(k/'tables/resources.csv',csvbytes(rows))
    copy(w/'code/resourceproof63.py',k/'tools/resourceproof63.py')
    print('Records',len(rows),'maximum',max(q['peak_group'] for q in rows),'valid',sum(q['success'] for q in rows))
