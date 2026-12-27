"""Publish a compact allowlist of the reproduction records and reverify against the study before export."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect63 import k,w,ev,copy,put,read,filehash,forbidden,csvbytes,listed
import reproduction63 as rr
rep=w.parent/'replay63-01'
def tables():
    return rr.replay(w,w,rep,ev/'audit/open.json')
def supply(stages):
    yield 'facts/start.json'
    yield 'factory/start.json'
    yield 'factory/ready.json'
    for n in rr.BUILD:
        yield f'factory/{n}.json'
        for a in rr.FULL:yield f'factory/{a}/{n}.json'
    for a in ('S/layers','R/teacher','Z/teacher'):
        yield a+'/start.json'
        yield a+'/ready.json'
        if a=='S/layers':
            yield a+'/checks.json'
            for z in rr.FULL:yield a+'/'+z+'.json'
        else:
            for z in rr.FOLDS+['full']:yield a+'/'+z+'/proof.json'
    for f in ('rubert/start.json','rubert/proof.json','AG/axis.json'):yield f
def everything(stages):
    yield 'begin.json'
    yield 'fixed.json'
    yield 'rebuilt/complete.json'
    yield 'rebuilt/factory.json'
    for n in rr.ALL:yield f'steps/{n}.json'
    yield from supply(stages)
    for n in stages:
        yield f'checked/{n}.json'
        yield f'rebuilt/{n}.json'
        yield 'ship'+rr.suffix(n)+'/'+n+'/index.json'
        for f in rr.META[:4]:yield n+'/'+f
        if (w/n/'full.json').exists():yield n+'/full.json'
def binaries(stages):
    for name in rr.ALL:
        item=read(rep/'steps'/(name+'.json'))
        assert item['log']==filehash(listed(rep/'logs',item['logfile']))
    for name in stages:
        val=read(rep/f'checked/{name}.json')['hashes']
        for artifact in ['coords.z','grid.g63']+([] if name in rr.JOINT else ['signals.z']):
            assert val[artifact]==filehash(rep/name/artifact)==filehash(w/name/artifact)
        for key in ('models','layers','teacher'):
            if key not in val:continue
            def blobs(root):
                path=root/name/key
                return {p.relative_to(path).as_posix():filehash(p) for p in path.rglob('*')
                     if p.is_file() and p.suffix in ('.z','.b85','.npz','.dat','.gz','.details')}
            a,b=blobs(rep),blobs(w)
            assert a==b and val[key]==dict(files=len(a),digest=rr.digest(a))
    for x in read(w/'slate.json')['candidates']:
        s=x['stage'];z=x['name']+'.zip'
        original=Path('ship'+rr.suffix(s))/s/z
        assert filehash(w/original)==filehash(rep/original)==x.get('erratum',{}).get('original',x['sha256'])
        if 'erratum' in x:
            amended=Path('unicode/releases')/s/z
            assert filehash(w/amended)==filehash(rep/amended)==x['sha256']
    for key in rr.FULL:
        for s in rr.BUILD:
            for d in (rep,w):
                p=d/'factory'/key/s
                assert filehash(p.with_suffix('.z'))==read(p.with_suffix('.json'))['archive']
def publish(install):
    t=tables()
    stages=read(w/'slate.json')['plan_stage_order']
    binaries(stages)
    work=[(w,u,ev) for u in supply(stages)]+[(rep,v,ev/'replay') for v in everything(stages)]
    assert len({str(d/u) for _,u,d in work})==len(work)
    for root,path,dest in work:
        f=listed(root,path)
        blob=f.read_bytes()
        assert not any(u in blob for u in forbidden)
        assert b'Users' not in blob
        assert f.suffix=='.json'
        target=listed(dest,path)
        if target.is_file():assert target.read_bytes()==blob
    print('Archive and input cross-checks',len(work),'numeric receipts',flush=True)
    for file,rows in t.items():print(file,len(rows),flush=True)
    if install:
        for root,path,dest in work:
            copy(root/path,dest/path)
        again=rr.replay(ev,w)
        assert again==t
        for name,data in t.items():put(k/'tables'/name,csvbytes(data))
        copy(w/'code/reproduction63.py',k/'tools/reproduction63.py')
        print('Published proof',filehash(rep/'rebuilt/complete.json'),flush=True)
if __name__=='__main__':
    assert sys.argv[1:] in (['audit'],['install']) and __debug__
    publish(sys.argv[1]=='install')
