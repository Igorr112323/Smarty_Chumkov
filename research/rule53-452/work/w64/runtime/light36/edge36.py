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
            if xmode!='L35':
                coded=t.code.evidence(doc,text)
                g,w,off,base,possible,ae=t.z.observed(s,pair[0]['coords'],op,t.full)
                if not possible:continue
            for margin in (math.nextafter(.70,-1.),.70,math.nextafter(.70,1.)):
                for bias in (-100.,100.):
                    changed=copy.deepcopy(t.full)
                    for line in changed['heads'].values():line[2][:]=[0.]*len(line[2])
                    if xmode!='L35':
                        switch=changed['xz'][1]
                        for direction in switch[2:]:
                            for row in direction:row[:]=[0.]*len(row)
                            direction[0][-1]=bias
                    reduced=t.a.project(xmode,changed)[0]
                    sample=(s[0],margin,x)
                    g,out=root._select64(text,state,x,margin,reduced,[doc,None,op,None],pair)
                    if xmode=='L36':
                        gate,w,off,base,can,ae=t.z.observed(sample,pair[0]['coords'],op,changed)
                        assert gate==g and can
                        story=t.z.mf.describe(pair,t.z.mf.Source(doc))
                        active,alternative,old=t.method._first(sample,rec,story,coded,changed,op)
                        options=t.method._options(sample,pair,rec,changed,op)
                        expected=options[0][0] if active[2] else ()
                        if g>=.70:counts['confirmed' if expected else 'deactivation']+=1
                    elif xmode=='L35':
                        expected=t.method._one(sample,None,rec,None,changed)
                        assert g==t.xm.gate64(sample,changed)[12]
                    else:
                        gate,w,off,base,can,ae=t.z.observed(sample,pair[0]['coords'],op,changed)
                        assert gate==g and can
                        if xmode=='L34':
                            expected=t.z.one64(sample,pair[0]['coords'],None,coded,op,rec,changed)
                        else:
                            item=t.z.compute(g,1,w,coded,(),changed['xz'][1],True)
                            use=t.method._take(g>=.70,True,t.method._value(item,.25,w)[2],2,0)
                            located=t.z.localize(sample,rec,changed,base)
                            expected=() if not use else ae if g<.70 else located
                            if use and g<.70:
                                counts['different_recovery']+=int(ae!=located)
                                counts['activation']+=1
                            counts['confirmed']+=int(use and g>=.70)
                        if g>=.70 and not expected:counts['deactivation']+=1
                    assert out==expected
                    counts['boundary']+=int(g==.70)
                    counts['low']+=int(g<.70)
                    counts['high']+=int(g>.70)
                    transcript.update(t.freeze([g,out]))
                    counts['comparisons']+=1
            seen+=1
    assert min(counts[k]for k in ('boundary','low','high'))>0
    if xmode!='L35':assert counts['deactivation']>0
    if xmode=='L36':assert counts['confirmed'] and counts['deactivation']
    if xmode=='L33':assert counts['activation'] and counts['confirmed'] and counts['different_recovery']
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
    print(json.dumps(dict(mode=xmode,results=counts,sha=transcript.hexdigest(),cases=seen)))
def main():
    import test36 as t
    usage=t.task_limits()
    tag,probe=sys.argv[1:3]
    assert tag.isalnum()
    reports={}
    for mode,(folder,h) in t.BUNDLES.items():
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
    else:main()
