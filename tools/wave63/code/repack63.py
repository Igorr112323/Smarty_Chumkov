"""Rebuild every locked original and amended candidate from the replica, before speed specialization."""
import sys,os,hashlib,json,zipfile
from pathlib import Path
import replicate63 as rr
from proofkit63 import suffix,package
def inspect_base(old,fresh):
    reports={}
    for stage in 'ABCDEHJK':
        a,b=(rr.read(w/'factory'/(stage+'.json')) for w in (old,fresh))
        assert a['full_repeat_exact'] and b['full_repeat_exact']
        assert a['total_fits']==b['total_fits']==12
        assert set(a['reports'])==set(b['reports'])
        groups={}
        for key in b['reports']:
            for base,pin in [(old,a),(fresh,b)]:
                d=base/'factory'/key
                data=rr.read(d/(stage+'.json'))
                assert rr.sha(d/(stage+'.json'))==pin['reports'][key]
                assert rr.sha(d/(stage+'.z'))==data['archive']
                if base==old:original=data
                else:
                    assert data['weights']==original['weights'] and data['archive']==original['archive']
                    assert data['bases']==original['bases'] and data['receipt']==original['receipt']
                    groups[key]=dict(archive=data['archive'],weights=data['weights'],A=data['bases'])
        reports[stage]=groups
    return reports
def generate(dest,stages):
    rr.guard(dest)
    os.environ.update(WORK63=str(dest),PLANS63=str(rr.PLAN),ISOLATION63=str(dest/'audit/isolation.json'),RUN62=str(dest/'audit'))
    sys.addaudithook(rr.off)
    import common63,continuity63
    common63.source=continuity63.source
    import ship63,extra63,relink63,late63,constant63,compat63
    assert common63.RUN==dest and dest!=rr.BASE
    area=dest/'rebuilt'
    if not stages or 'A' in stages:
        programs=inspect_base(rr.BASE,dest)
        rr.commit_receipt(area/'factory.json',dict(utc=rr.now(),verified=programs,program=rr.sha(Path(__file__))))
    if not stages:stages=sorted(p.parent.name for p in rr.BASE.glob('*/grid.g63'))
    for s in stages:
        assert s in set(ship63.FIRSTBATCH)|set('NOQRSTUVWXYZ')|{'AA','AC','AD','AE','AF','AG','AH','AI'}
        evidence=rr.compare(dest,s)
        first=s in ship63.FIRSTBATCH
        if first:factory,clear=ship63.release,ship63.compiled.cache_clear
        else:
            mod=extra63 if s=='N' else relink63 if s=='S' else late63
            factory,clear=mod.make,mod.kernel.cache_clear
        old=rr.BASE/('ship'+suffix(s))/s
        home=dest/('ship'+suffix(s))
        status=home/s/'index.json'
        if not status.exists():
            if s in ('AF','AH','AI'):
                assert late63.extra_code==constant63.ORIGINAL
                late63.extra_code=constant63.transform
            try:ship63.one_stage(s,home,factory,clear)
            finally:late63.extra_code=constant63.ORIGINAL
        fresh=rr.read(status)
        assert fresh['identical']
        entries=[]
        for it,ref in zip(fresh['items'],rr.read(old/'index.json')['items'],strict=True):
            name=it['name']
            p=compat63.prev.archive(it)
            assert p==(home/s/(name+'.zip'))
            assert p.read_bytes()==(old/(name+'.zip')).read_bytes()
            assert rr.drop(it,'selection')==rr.drop(ref,'selection')
            assert it['selection']==rr.sha(dest/s/'lock.json') and ref['selection']==rr.sha(rr.BASE/s/'lock.json')
            package(p,ref,ref)
            out=dict(name=name,config=it['config'],model=it['model_sha256'],raw_weights=it['raw_weights'],
                     theta=it['theta'],original=it['sha256'],validation=it['sha256'])
            if s in compat63.KEYS:
                amended,blob=compat63.patch(it)
                target=compat63.archive(amended)
                rr.create(target,blob)
                expected=rr.BASE/target.relative_to(dest)
                assert target.read_bytes()==expected.read_bytes()
                package(target,amended,amended)
                out.update(validation=amended['sha256'])
            entries.append(out)
        rr.commit_receipt(area/(s+'.json'),dict(utc=rr.now(),program=rr.sha(Path(__file__)),family=s,
                 options=evidence['options'],study=evidence['hashes'],packages=entries,
                 record=rr.sha(dest/'checked'/(s+'.json')),build=rr.sha(status)))
        print('Identical ZIPs',s,len(entries),rr.now(),flush=True)
    if len(stages)==39:verify_all(dest)
def verify_all(dest):
    rr.guard(dest)
    area=dest/'rebuilt'
    checks={};profiles={}
    proofs=rr.read(rr.BASE/'slate.json')
    assert len(proofs['plan_stage_order'])==39
    fixed=errata=options=0
    for s in proofs['plan_stage_order']:
        d=rr.read(area/(s+'.json'))
        h=rr.compare(dest,s)
        assert d['study']==h['hashes'] and d['program']==rr.sha(Path(__file__))
        options+=d['options']
        for item in d['packages']:
            approved=next(z for z in proofs['candidates'] if z['name']==item['name'])
            assert approved['stage']==s and approved['sha256']==item['validation']
            assert approved['config']==item['config'] and approved['model_sha256']==item['model']
            assert approved['raw_weights']==item['raw_weights'] and approved['theta']==item['theta']
            assert item['original']==approved.get('erratum',{}).get('original',item['validation'])
            assert item['name'] not in profiles
            profiles[item['name']]=item['validation']
            fixed+=1;errata+=int(item['original']!=item['validation'])
        checks[s]=rr.sha(area/(s+'.json'))
    assert options==555153 and fixed==253 and errata==139
    result=dict(utc=rr.now(),plan=rr.RP,families=checks,choices=options,measured_zips=fixed,unicode_zips=errata,
                original_zips=fixed,factory=rr.sha(area/'factory.json'),primary_roster=rr.sha(rr.BASE/'slate.json'),
                initial=rr.sha(dest/'begin.json'),prior=rr.sha(dest/'fixed.json'),proof=rr.sha(Path(__file__)),
                model_fitting=True,validation_calls=0,acceptance_calls=0,semantic_calls=0)
    rr.commit_receipt(area/'complete.json',result)
    print('Exact independent rebuild',len(checks),options,fixed,errata,rr.sha(area/'complete.json'))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    dest=rr.directory(sys.argv[1])
    if sys.argv[2:]==['check']:verify_all(dest)
    else:generate(dest,sys.argv[2:])

