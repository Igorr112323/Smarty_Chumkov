"""Forced switches, public defaults, rejection of corrupted assets and alternate interpreter path."""
import math,sys,json,hashlib,copy,collections,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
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
            assert xmode=='L39'
            coded=t.code.evidence(doc,text)
            proof=t.cuts.observe(text,pair,rec,t.cuts.source(t.xm.clean_document(doc)))
            datum=t.method.facts(s,rec,t.full,op)
            if not datum[4] or not t.method.proposals(s,datum,rec,op,proof):continue
            for bias in (-100.,100.):
                changed=copy.deepcopy(t.full)
                for line in changed['heads'].values():line[2][:]=[0.]*len(line[2])
                switch=changed['xz'][1]
                for direction in switch[2:]:
                    for row in direction:row[:]=[0.]*len(row)
                    direction[0][-1]=bias
                mu,scale,coeff=changed['joint']['3']
                mu[0]=4095;scale[0]=1.
                coeff[:]=[0.]*len(coeff)
                reduced=t.a.project(xmode,changed)[0]
                for y in (-10.,-.500001,-.50,-.499999,1.):
                    # First coordinate of the retained action is exactly 4096.
                    coeff[0]=y;reduced['keep'][2][0]=y
                    for margin in (math.nextafter(.70,-1.),.70,math.nextafter(.70,1.)):
                        sample=(s[0],margin,x)
                        for action in (op,('add',0,1)):
                            facts=t.method.facts(sample,rec,changed,action)
                            g,w,off,base,can,ae,h=facts
                            assert can==(action[0]=='keep') and g==margin
                            controls=t.method.legacy(facts,coded,changed)
                            enc=t.method.encode(sample,rec,action,proof,facts)
                            encoded=None
                            if enc:
                                choices,vectors,_,radius,_=enc
                                items=tuple(t.method.rawscore(v,changed['joint']['3']) for v in vectors)
                                assert items[0]==y
                                encoded=(choices,radius,{3:items})
                            profile=(controls,encoded,{})
                            expected=t.method.decide_one(profile,changed['recipe'])
                            context=[doc,None,action,None]
                            check,out=root._select64(text,state,x,margin,reduced,context,pair)
                            assert check==g and out==expected
                            if g<.70:
                                assert context[3] is None and not out
                                counts['below']+=1
                            elif not can:
                                assert context[3] is None and out==h
                                counts['fixed']+=1
                            else:
                                assert context[3]==coded
                                assert (bias>0)==t.plugin.veto39(g,w,coded,reduced['drop'])
                                if bias>0:
                                    assert not out and len(context)==4
                                    counts['veto']+=1
                                else:
                                    assert len(context)==5 and context[4] is not None
                                    assert out==(h if y>=-.50 else ())
                                    counts['confirmed' if out else 'deactivation']+=1
                                    counts['tie_kept']+=int(y==-.50)
                            counts['boundary']+=int(g==.70)
                            counts['low']+=int(g<.70)
                            counts['high']+=int(g>.70)
                            transcript.update(t.freeze([g,y,bias,can,out]))
                            counts['comparisons']+=1
            seen+=1
    assert min(counts[k] for k in ('boundary','low','high','below','fixed','confirmed','deactivation','veto','tie_kept'))>0
    assert counts['comparisons']==60*seen
    assert counts['bad_resources']==3
    # Force only the standard library regex fallback in this new process.
    t.p._rt64_compile=t.p._rt64_regex(('foreign',))
    assert t.p._rt64_compile is re.compile
    t.p._linked_plugin64.cache_clear()
    t.p._entry64.cache_clear()
    (getattr(t.plugin,'_adjust_factory64',None) or t.p._adjust_factory64).cache_clear()
    for text,doc in t.cases()[:2]+t.cases()[-3:]:
        raw=t.method.infer64(doc,text,t.full)
        got=t.plugin.infer64(doc,text,t.model)
        assert got==raw
        expected=t.ed.adjust64(doc,text,raw,())[0]
        res=t.p.verify(text,doc)
        assert t.coordinates(res)==expected
        lex=t.p.verify(text,doc,backend='lexical')
        assert lex['meta']['offsets']=='unicode-zero-based-inclusive'
        counts['stdlib_regular_expressions']+=1
        counts['lexical']+=1
    print(json.dumps(dict(mode=t.PACKAGE,reference=xmode,results=counts,sha=transcript.hexdigest(),cases=seen)))
def main():
    import test41 as t
    usage=t.task_limits()
    tag,probe=sys.argv[1:3]
    assert tag.isalnum()
    reports={}
    for mode,(folder,h) in t.BUNDLES.items():
        if mode!='L42':continue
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
            import test41 as t
            t.b.write(HERE/(sys.argv[1]+'-failure.txt'),traceback.format_exc().encode('utf8'))
            raise
