"""Recount provenance and byte equality of the three input matrices and second encoder run."""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import read,filehash,sat,ensure,listed,csvbytes
F='05f9a287b23e80e85b09e412c40932d8735853a085cfe7aea4a54b0a0abb3fdd'
P='35e7d7546bb44408b8b8f5d9a39b36e86b44d21e41ab5e7ec118a4ee14f0949c'
def clean(q):return {k:v for k,v in q.items() if k not in ('utc','seconds','complete')}
def prove(ev,source):
    d=ev/'inputs'
    meta=ensure(d/'registration.json',P)
    assert meta['plan']==filehash(d/'plan.md')=='d61a1183b85337e6b503ed52106d41b68623d44a2632e1f5c727c1175c4c523a'
    assert filehash(source/'plans/reproduction/plan.md')==meta['reproduction']
    for n,h in meta['programs'].items():assert filehash(listed(source/'code',n))==h
    control=ensure(d/'encoders.json',meta['archive'])
    assert {x['role'] for x in control['records'].values()}=={'train','val'}
    assert meta['old']['audit/isolation.json']==read(ev/'audit/open.json')['receipt_file']
    assert meta['old']['frozen.json']==filehash(ev/'frozen.json')
    test=d/'fresh'
    report=ensure(test/'complete.json',F)
    assert report['freeze']==meta['old']['frozen.json'] and report['reproduction']==meta['reproduction']
    assert not report['acceptance_access'] and not report['network']
    assert report['validation_inference']==report['semantic_inference']==0
    assert report['groups']==533 and report['pairs']==551 and report['equal']
    assert len(report['records'])==5
    for key,v in report['records'].items():assert v==filehash(listed(test,key))
    first=read(test/'start.json')
    assert first['source']==meta['old'] and first['notice']==P
    assert first['script']==filehash(source/'code/inputs63.py')
    sat([read(ev/'frozen.json')['utc'],meta['utc'],first['utc'],report['utc']])
    def same(path):
        q=ensure(ev/path,meta['old'][path])
        r=read(test/path)
        assert clean(q)==clean(r)
        return r
    r=same('oldref/train.features.json')
    assert r['source']==meta['features'] and (r['rows'],r['candidates'],r['tokens'])==(551,10085,20836)
    lex=same('oldrun/A/train_L.json')
    assert lex['n']==551 and clean(lex)==clean(control['records']['train_L'])
    prepared=same('rubert/start.json')
    assert prepared['lexical']==lex['sha256'] and prepared['source']==meta['programs']['rebuildB63.py']
    record=prepared['expected']
    assert record==control['records']['train_B'] and record['role']=='train' and record['n']==551
    assert record['source']==lex['source']==meta['checked']['spanver/evidence62.py']
    assert record['encoder']==meta['checked']['spanver/semantic62.py']
    assert record['versions']==prepared['versions']==['2.7.1+cpu','4.53.3','0.21.4']
    assert len(prepared['wheels'])==21 and len(record['hashes'])==6
    orig=ensure(ev/'rubert/proof.json',meta['old']['rubert/proof.json'])
    assert orig['start']==meta['old']['rubert/start.json']
    proof=read(test/'rubert/proof.json')
    assert proof['start']==filehash(test/'rubert/start.json')
    assert proof['all_equal'] and orig['all_equal']
    for f in [orig,proof]:
        for idx,row in enumerate(f['results'],1):
            assert row['count']==551 and row['iteration']==idx and row['sha256']==record['sha256']
        assert len(f['results'])==2
    checkpoints=read(d/'fixed.json')['inputs']
    assert len(report['hashes'])==4
    result=[]
    for code,loc,base,size in [('R','oldref/train.in.z',r,r['size']),('Z-L','oldrun/A/train_L.z',lex,lex['bytes']),
          ('Z-B1','rubert/train_B1.z',record,record['bytes']),('Z-B2','rubert/train_B2.z',record,record['bytes'])]:
        q=report['hashes'][loc]
        assert q['sha256']==checkpoints[loc]==base['sha256']
        assert q['size']==size
        result.append(dict(group=code,training_pairs=551,components=533,bytes=size,original=base['sha256'],
              repeated=q['sha256'],equal=True,validation_calls=0,acceptance_calls=0))
    return result
if __name__=='__main__':
    from collect63 import w,k,ev,copy,put
    assert __debug__
    path=w.parent/'inputs63-01'
    re=w.parent/'replay63-01'
    d=ev/'inputs'
    for n in ('encoders.json','plan.md','registration.json'):
        copy(w/'publication/inputs'/n,d/n)
    copy(re/'fixed.json',d/'fixed.json')
    for n in ('oldref/train.features.json','oldrun/A/train_L.json','rubert/start.json','rubert/proof.json'):
        copy(w/n,ev/n)
    info=ensure(path/'complete.json',F)
    for n,item in info['hashes'].items():
        assert (w/n).read_bytes()==(path/n).read_bytes()==(re/n).read_bytes()
        assert filehash(path/n)==item['sha256']
    for n in ['complete.json',*info['records']]:
        copy(path/n,d/'fresh'/n)
    rows=prove(ev,w)
    put(k/'tables/inputs.csv',csvbytes(rows))
    copy(w/'code/inputproof63.py',k/'tools/inputproof63.py')
    print('Input hashes checked against the source and replay',len(rows),F)
