"""Forced switches, public defaults, rejection of corrupted assets and alternate interpreter path."""
import math,sys,json,hashlib,copy,collections,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
def additions(t,root):
    # Construct spans from actual coordinates and compare all quantities to the full source.
    core=t.full_method
    original=t.full['recipe']
    api=root._xx64()
    counts=collections.Counter()
    ledger=hashlib.sha256()
    gate0=.70
    sides=(.4,math.nextafter(gate0,0.),gate0,math.nextafter(gate0,1.),1.1)
    shifts=(.3749999999,math.nextafter(.375,0.),.375,math.nextafter(.375,1.),.3750000001,2.,-2.)
    legal=(0.,False,False,(),(),())
    equal=('keep',)
    for n in (1,4,20,24,25,48,49,60,98):
        for style in (0,1):
            labels=['слово']*n
            if style:
                for ix in range(1,n,5):labels[ix]='но'
                for ix in range(3,n,7):labels[ix]='часть,'
                for ix in range(9,n,13):labels[ix]='конец.'
            coords=[];text=''
            for i,word in enumerate(labels):
                if text:text+=('\n' if style and i%17==0 else ' ')
                coords.append((len(text),len(text)+len(word)-1))
                text+=word
            coords=tuple(coords)
            words=tuple((s,s,0,True,False,False) for s in labels)
            pair=({'coords':coords},words)
            bounds=tuple(t.slots.groups(text,coords,words,b)for b in (True,False))
            assert bounds==tuple(api.groups81(text,coords,words,b)for b in (True,False))
            if not style:
                assert [len(x)for x in bounds]==[(n+23)//24,(n+47)//48]
            raw=tuple(tuple(((i+2*j)%11)/11. for j in range(14))for i in range(n))
            rec=(coords,raw,(),())
            def signals(x):return tuple((x,)*n for _ in range(11))
            single=(coords[-1],)
            whole=((coords[0][0],coords[-1][1]),)
            double=(coords[0],coords[-1])
            first=((*coords[0],'=',4),)
            all_equal=((*whole[0],'=',4),)
            marked=((*coords[-1],'!',3),)
            tests=(
              ('first',(),(),(),legal,(),equal),
              ('h',(),single,whole,legal,(),equal),
              ('xp',(),(),single,legal,first,equal),
              ('proof',(),(),(),legal,marked,equal),
              ('reject',(),(),(),legal,all_equal,equal),
              ('part',(),(),(),legal,first,equal),
              ('prior',single,(),(),legal,(),equal),
              ('multiple',(),double,double,legal,(),equal),
              ('prior_multiple',double,double,double,legal,(),equal),
              ('complete',(),single,single,(0.,True,False,(),(),()),(),equal),
              ('clean',(),single,single,(0.,False,True,(),(),()),(),equal),
              ('clear',(),single,single,legal,(),('clear',)),
              ('add',(),single,single,legal,(),('add',0,1)))
            for kind,prev,anchor,on,marks,events,op in tests:
                real=(((),marks,None,None,None,events),.4875,())
                small=(((),marks,None,None,events),.4875)
                width=t.z.width(coords,on)
                allowed=core.areas(real,op,anchor,on,coords,bounds)
                if not anchor and op==equal and not marks[1]and not marks[2]:
                    assert api.propose81(small,coords,on,bounds)==(allowed[0] if allowed else ())
                if kind=='reject':assert not allowed
                if kind=='part'and allowed:
                    assert allowed[0]!=whole
                    counts['later_group']+=1
                counts['choices_over_one']+=int(len(allowed)>1)
                counts['capped']+=int(len(allowed)==17)
                counts['fractional']+=int(0.<width<1.)
                for g in sides:
                    view=core.design(real,pair,rec,op,g,width,on,anchor,(bounds,signals(.125)))
                    if view:
                        design=api.features81(small,rec,g,width,view[0][0],bounds)
                        shadow=core.design(real,pair,rec,op,g,width,on,anchor,(bounds,signals(-9.5)))
                        assert design==view[2][0]==shadow[2][0] and len(design)==44
                        counts['components']+=44
                    else:assert not allowed
                    for step in shifts:
                        head=[[4095.]+[0.]*43,[1.]*44,[step]+[0.]*43]
                        review=None
                        if view:
                            shift=core.predict(view[2][0],head)
                            assert api.score81(design,head)==shift==round(step,10)
                            review=(view[0][0],abs(view[1]),((shift,10.,double),))
                            price=round(-abs(view[1])+.80*shift,10)
                            counts['below' if price<.30 else 'equal'if price==.30 else 'above']+=1
                            assert api.allowed81(g,shift)==(price>.30)
                        expected=core.decide_one(((None,)*5+(prev,),review),original)
                        trace={}
                        picked=api.gate81(text,pair,small,rec,op,g,width,on,anchor,prev,head,trace=trace)
                        assert picked==expected
                        if prev:assert picked==prev
                        assert bool(trace)==bool(not prev and view)
                        if trace:assert trace==dict(x=design,h=view[0][0],delta=shift)
                        counts[kind]+=1
                        counts['new_empty_xp']+=int(not prev and bool(picked) and not on)
                        counts['new_active_xp']+=int(not prev and bool(picked) and bool(on))
                        counts['kept_empty']+=int(not prev and not picked)
                        counts['total']+=1
                        ledger.update(t.freeze([kind,n,style,g.hex(),step.hex(),prev,picked]))
    assert counts['total']==9*2*13*5*7
    assert min(counts[k]for k in ('below','equal','above','new_empty_xp','new_active_xp','kept_empty','later_group','capped','fractional'))>0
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
        for pair,events in pairs:
            s=t.xm.sample64(text,pair,events,t.full)
            state,m0,ch,style=root._state64(text,pair,events,t.model)
            x=root._features(text,pair[0],pair[1],state,ch,m0,style)
            assert m0==s[1] and x==s[2]
            rec=t.xx.record(text,pair,t.xx._support(t.xm.clean_document(doc)))
            assert xmode=='L44'
            coded=t.code.evidence(doc,text)
            datum=t.z.observed(s,pair[0]['coords'],op,t.full)
            if not datum[4]:continue
            original=t.method
            fields=t.slots.traces(text,pair,t.slots.source(t.xm.clean_document(doc)))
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
                            previous=original.decide_one(profile,t.full_method.PARENT)
                            identity=t.full_method.design(sample,pair,rec,action,g,w,base,options[0],fields)
                            review=t.full_method.project(identity,changed)
                            expected=t.full_method.decide_one(((None,)*5+(previous,),review),changed['recipe'])
                            counts['added']+=int(not previous and bool(expected))
                            now=g+.5*shift
                            keep=original._choose(1,now,observed,coded,switch)
                            assert keep==t.plugin.active38(now,g,w,can,coded,reduced['xz'][1])
                            context=[doc,None,action,None]
                            check,out=root._select64(text,state,x,margin,reduced,context,pair)
                            assert check==g and out==expected
                            if not can:assert keep==(now>=.70) and context[3] is None
                            else:assert context[3]==coded
                            assert previous==(() if not keep else ae if g<.70 else options[0])
                            if previous:assert out==previous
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
    extra=additions(t,root)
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
    import test44 as t
    usage=t.task_limits()
    tag,probe=sys.argv[1:3]
    assert tag.isalnum()
    reports={}
    for mode,(folder,h) in t.BUNDLES.items():
        if mode!='L44':continue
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
            import test44 as t
            t.b.write(HERE/(sys.argv[1]+'-failure.txt'),traceback.format_exc().encode('utf8'))
            raise
