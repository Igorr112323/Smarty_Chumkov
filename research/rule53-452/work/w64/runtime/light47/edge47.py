"""Forced switches, public defaults, rejection of corrupted assets and alternate interpreter path."""
import math,sys,json,hashlib,copy,collections,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
def review(t,pair,sample,op,observed,original,previous,reverse,trained):
    # Recreate the complete six classifiers of XGP, not the sparse head.
    g,w,off,base,possible,ae=observed
    detail=None
    if t.full_method.allowed(sample[0],op,possible,original):
        changes=[]
        for sense,heads in zip(t.full_method.signals(pair,reverse,trained),trained['bidirectional'],strict=True):
            x,_=t.full_method.featurize(pair,original,g,sense)
            for head in heads[:2]:
                u,v,w=t.full_method.predict(x,head)
                changes.append((u,.5*(u+v),.45*u+.30*v+.25*w))
        # No candidate is picked from alternatives at loc=0. The main check evaluates the real alternatives.
        detail=(original,abs(t.full_method.margin(g)),tuple(changes),None)
    item=((None,)*5+(previous,),detail)
    return t.full_method.decide_one(item,trained['recipe'])
def edges(t,root):
    core=t.full_method
    counts=collections.Counter()
    ledger=hashlib.sha256()
    p=t.plugin
    h=((2,5),)
    other=((3,6),)
    several=h+((7,8),)
    for g in (-.3,.4,math.nextafter(.7,0.),.7,math.nextafter(.7,1.),.77,.93,1.2):
        r=abs(core.margin(g))
        assert r==abs(p.margin196(g))
        threshold=(-.14-r)/.75
        for u in (-5.,threshold-1e-8,threshold-1e-10,math.nextafter(threshold,-math.inf),threshold,math.nextafter(threshold,math.inf),threshold+1e-10,threshold+1e-8,5.):
            eta=round(r+.75*u,10)
            assert p.below196(g,u)==(eta<-.14)
            counts['below' if eta<-.14 else 'equal' if eta==-.14 else 'above']+=1
            for possible in (False,True):
                for flag in (0,1,2):
                    state=(None,(0.,flag==1,flag==2))
                    for action in (('keep',),('clear',),('add',3,5)):
                        for original in ((),h,several):
                            for previous in ((),h,other,several):
                                eligible=core.allowed(state,action,possible,original)
                                gate=bool(possible and not flag and action[0]=='keep' and len(original)==1)
                                assert eligible==gate
                                controls=(None,)*5+(previous,)
                                changes=(None,(u,1234.,-9876.),None,None,None,None)
                                record=(original,r,changes,None) if eligible else None
                                expected=core.decide_one((controls,record),t.full['recipe'])
                                seen=() if gate and len(previous)==1 and p.below196(g,u) else previous
                                assert expected==seen
                                counts['forced']+=int(bool(previous) and not seen)
                                counts['different']+=int(previous==other and eligible)
                                counts['blocked']+=int(not eligible)
                                counts['total']+=1
                                ledger.update(t.freeze([g,u,original,previous,gate,seen]))
    assert min(counts[k]for k in ('below','above','equal','forced','different','blocked'))>0
    assert counts['total']==8*9*2*3*3*3*4
    # Invariance of discarded directions, alternate labels, token rows and localization.
    changed=copy.deepcopy(t.full)
    for i,direction in enumerate(changed['bidirectional']):
        for j,head in enumerate(direction):
            for k,row in enumerate(head[2]):
                if (i,j,k)==(0,1,0):continue
                for n in range(len(row)):row[n]=(-1)**n*1.25
                counts['unused']+=len(row)
    other_model=t.a.project('L47',changed)[0]
    assert t.freeze(other_model)==t.freeze(t.model)
    for a,d in t.cases()[-5:]:
        before=core.infer64(d,a,t.full)
        assert before==core.infer64(d,a,changed)==p.infer64(d,a,other_model)
        counts['invariant']+=1
        ledger.update(t.freeze([before]))
    return dict(checks=counts,sha=ledger.hexdigest())
def worker(tag,probe):
    import importlib
    t=importlib.import_module(probe)
    root=t.p._linked_plugin64()
    xmode=t.MODE
    counts=collections.Counter()
    transcript=hashlib.sha256()
    seen=0
    for key,pin in [('model64.json.z',t.p.MODEL_SHA),('runtime64.z',t.b.shafile(t.ROOT/'spanver/runtime64.z')),
                    ('share_calibration.json',t.p.CALIBRATION_SHA)]:
        raw=t.b.read(t.ROOT/'spanver'/key)
        tmp=HERE/tag/'corrupt'/xmode/t.KIND/sys.version.split()[0]/key
        t.b.write(tmp,raw[:-1]+bytes([raw[-1]^1]))
        try:t.p._verified(tmp,pin)
        except ValueError:counts['bad_resources']+=1
        else:raise AssertionError('Corrupted resource accepted')
    for text,doc in t.cases()[-16:]:
        pairs,op=t.xm.prep64(doc,text)
        if op[0]!='keep':continue
        for (pair,events),reverse in zip(pairs,t.full_method.reverse(doc,pairs),strict=True):
            s=t.xm.sample64(text,pair,events,t.full)
            saved=[]
            state,m0,ch,style=root._state64(text,pair,events,t.model,saved)
            x=root._features(text,pair[0],pair[1],state,ch,m0,style)
            assert m0==s[1] and x==s[2]
            rec=t.xx.record(text,pair,t.xx._support(t.xm.clean_document(doc)))
            assert xmode=='L47'
            coded=t.code.evidence(doc,text)
            datum=t.z.observed(s,pair[0]['coords'],op,t.full)
            if not datum[4]:continue
            original=t.method
            for delta in (-.16,0.,.16):
                for bias in (-100.,100.):
                    changed=copy.deepcopy(t.full)
                    for line in changed['heads'].values():line[2][:]=[0.]*len(line[2])
                    # Nonzero first standardized coordinate, independent of the fixture. Force +/- clipped corrections.
                    mu,scale,heads=changed['letters'][2]
                    mu[0]=-1048576;scale[0]=1
                    for row in heads[:2]:
                        row[:]=[0]*32
                        row[0]=int(delta*1048576)
                    switch=changed['xz'][1]
                    for direction in switch[2:]:
                        for row in direction:row[:]=[0.]*len(row)
                        direction[0][-1]=bias
                    mu,sigma,heads196=changed['bidirectional'][0][1]
                    mu[0]=0.;sigma[0]=1.
                    heads196[0][:]=[0.]*46
                    heads196[0][0]=-3. if delta<=0. else 3.
                    reduced=t.a.project(xmode,changed)[0]
                    for margin in (math.nextafter(.70,-1.),.70,math.nextafter(.70,1.)):
                        sample=(s[0],margin,x)
                        original_features,query=original.inputs(sample,pair,changed['tables'],margin)
                        features=t.plugin.features38(pair,state[0],reduced['tables'],margin)
                        assert features==original_features[2]
                        shifts=tuple(original.estimate(f,h) for f,h in zip(original_features,changed['letters'],strict=True))
                        shift=t.plugin.correction38(features,reduced['letters'])[2]
                        assert shift==shifts[2][1]==delta
                        for action in (op,('add',0,1)):
                            observed=t.z.observed(sample,pair[0]['coords'],action,changed)
                            g,w,off,base,can,ae=observed
                            assert can==(action[0]=='keep')
                            assert g==margin
                            options=original._variants(sample,pair,rec,base,changed,query)
                            profile=(None,observed,coded,switch,shifts,options)
                            previous=original.decide_one(profile,t.full_method.BASE)
                            expected=review(t,pair,sample,action,observed,options[0],previous,reverse,changed)
                            counts['removed']+=int(bool(previous)and not expected)
                            now=g+.5*shift
                            keep=original._choose(1,now,observed,coded,switch)
                            assert keep==t.plugin.active38(now,g,w,can,coded,reduced['xz'][1])
                            context=[doc,None,action,None]
                            check,out=root._select64(text,state,x,margin,reduced,context,pair)
                            assert check==g and out==expected
                            assert root._select64(text,state,x,margin,reduced,[doc,None,action,None],pair,saved[0])==(check,out)
                            if not can:assert keep==(now>=.70) and context[3] is None
                            else:assert context[3]==coded
                            assert previous==(() if not keep else ae if g<.70 else options[0])
                            if out:assert out==previous
                            before,after=g>=.70,now>=.70
                            counts[('p' if can else 'f')+str(int(before))+str(int(after))]+=1
                            counts[('confirmed' if keep else 'deactivation') if before else ('activation' if keep else 'unchanged_negative')]+=1
                            counts['different_recovery']+=int(keep and not before and ae!=options[0])
                            counts['boundary']+=int(g==.70)
                            counts['low']+=int(g<.70)
                            counts['high']+=int(g>.70)
                            transcript.update(t.freeze([g,now,can,keep,out]))
                            counts['comparisons']+=1
            seen+=1
    assert min(counts[k] for k in ('boundary','low','high','activation','confirmed','deactivation','unchanged_negative','different_recovery'))>0
    assert all(counts[c+a+b]>0 for c in 'pf' for a in '01' for b in '01')
    assert counts['comparisons']==36*seen
    assert counts['bad_resources']==3
    assert counts['removed']>0
    extra=edges(t,root)
    # Force only the standard library regex fallback in this new process.
    t.p._rt64_compile=t.p._rt64_regex(('foreign',))
    assert t.p._rt64_compile is re.compile
    t.p._linked_plugin64.cache_clear()
    t.p._entry64.cache_clear()
    (getattr(t.plugin,'_adjust_factory64',None) or t.p._adjust_factory64).cache_clear()
    for text,doc in t.cases()[:2]+t.cases()[-3:]:
        raw=t.full_method.infer64(doc,text,t.full)
        got=t.plugin.infer64(doc,text,t.model)
        assert got==raw
        expected=t.ed.adjust64(doc,text,raw,())[0]
        res=t.p.verify(text,doc)
        assert t.coordinates(res)==expected
        lex=t.p.verify(text,doc,backend='lexical')
        assert lex['meta']['offsets']=='unicode-zero-based-inclusive'
        counts['stdlib_regular_expressions']+=1
        counts['lexical']+=1
    print(json.dumps(dict(mode=t.PACKAGE,reference=xmode,additional=extra,results=counts,sha=transcript.hexdigest(),cases=seen)))
def main():
    import test47 as t
    usage=t.task_limits()
    tag,probe=sys.argv[1:3]
    assert tag.isalnum() and probe=='probe47'
    reports={}
    for mode,(folder,h) in t.BUNDLES.items():
        if mode!='L47':continue
        file=HERE/folder/mode/'selected.json'
        selected=json.loads(t.b.read(file))
        assert h==selected['sha256']
        area=HERE/selected['path']
        t.exe.validate(area,h)
        reports[mode]={}
        for version,py in t.b.CPYTHONS.items():
            for kind in ('standard','portable'):
                answer=t.run(py,area.parent/kind/'app',[str(Path(__file__).resolve()),tag,probe,'child'])
                reports[mode][version+'-'+kind]=answer
                t.b.write(HERE/tag/(mode+'-'+version+'-'+kind+'.json'),t.b.receipt(answer))
        assert len(set(map(lambda row:row['sha'],reports[mode].values())))==1
        assert len(set(map(lambda row:row['additional']['sha'],reports[mode].values())))==1
        print(mode,reports[mode][version+'-'+kind],flush=True)
    item=dict(program=t.b.shafile(Path(__file__)),probe=t.b.shafile(HERE/(probe+'.py')),jobs=reports,limits=usage())
    out=HERE/tag/'edge.json'
    t.b.write(out,t.b.receipt(item))
    print(t.b.shafile(out))
if __name__=='__main__':
    if len(sys.argv)==4:worker(*sys.argv[1:3])
    else:
        try:main()
        except Exception:
            import traceback
            import test47 as t
            t.b.write(HERE/(sys.argv[1]+'-failure.txt'),traceback.format_exc().encode('utf8'))
            raise
