"""Portable formula conformance, using the recorded synthetic design, no predictor and no corpus."""
from pathlib import Path
import sys,math,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import filehash,read,sat,ensure,csvbytes
REG='7b51c753f5812e80428bc8abb3abdcb02a796b025351523b0ff65f0507dc98af'
COMPLETE='f9cd37de2ec212608d2df3680267b0d521159bc0b65ba296851190f4f6e52b9d'
def conformance(ev,src,base,execute=False):
    root=ev/'protocol'
    reg=ensure(root/'registration.json',REG)
    result=ensure(root/'complete.json',COMPLETE)
    assert result['equal'] and result['registration']==REG and result['original']==result['extracted']
    a=ensure(root/'repo.json',result['original'])
    b=ensure(root/'kit.json',result['extracted'])
    assert a==b and a['corpus_calls']==a['predictor_model_calls']==0
    sat([reg['utc'],result['utc']])
    assert reg['plan']==filehash(root/'plan.md')
    pin=read(ev/'audit/open.json')['approved']
    assert reg['formula']==pin['tools/rule39.py']
    assert reg['strict']==pin['spanver/evaluate.py']==filehash(base/'source/compact/spanver/evaluate.py')
    assert reg['universe']==pin['spanver/protocol_candidates.py']==filehash(base/'source/compact/spanver/protocol_candidates.py')
    assert reg['excerpt']==filehash(base/'source/protocol/coverage.py')
    for key,name in [('program','intervals63'),('code','cases63'),('independent','recount63')]:
        assert filehash(src/'code'/(name+'.py'))==reg[key]
    py=read(ev/'audit/environmentF.json')
    assert py['python310_exe']==reg['py310'] and py['python312_exe']==reg['py312']
    import intervals63 as cases
    if execute:assert cases.synthetic('kit',base/'source/compact',src/'code')==a
    rows=[];groups=[]
    for name,s,g,p,truth in cases.fixtures():
        check=a['fixtures'][name]
        assert len(s)==check['chars'] and list(map(list,p))==check['prediction'] and list(map(list,g))==check['reference']
        t=check['values']
        assert tuple(t[:12:4])==truth and len(t)==26
        for j,level in enumerate(cases.LABELS):
            tp,fp,fn,tn=t[4*j:4*j+4]
            rows.append(dict(case=name,chars=len(s),gold=' '.join(f'{l}..{r}' for l,r in g),
                         prediction=' '.join(f'{l}..{r}' for l,r in p),level=level,TP=tp,FP=fp,FN=fn,
                         TN=tn if j>=3 else None,outside=t[24] if j==5 else None,
                         correct_type=t[25] if j==2 else None,reference='protocol/kit.json'))
    assert len(rows)==a['explicit']*6==102
    for k,p in sorted(a['batch'].items()):
        variant,L=k.split('-')
        n=int(L)
        assert variant in ('mixed','word') and n==p['chars'] and 1<=n<=6
        assert p['lists']==1+n*(n+1)//2+math.comb(n+2,4)
        assert p['cases']==p['lists']**2 and p['cases']==sum(p['totals'][16:20])
        assert len(p['totals'])==26 and len(p['ordered'])==64
        groups.append(dict(variation=variant,chars=n,possible=p['lists'],scenarios=p['cases'],elements=25,
                    type_check=1,sha256=p['ordered'],reference='protocol/kit.json'))
    assert len(groups)==12 and sum(x['scenarios'] for x in groups)==a['exhaustive']==23828
    return {'synthetic-intervals.csv':rows,'synthetic-ranges.csv':groups}
def install():
    from collect63 import k,w,ev,copy,put
    for path in ('registration.json','complete.json','plan.md','repo.json','kit.json'):
        copy(w/'publication/protocol'/path,ev/'protocol'/path)
    for opt in ('intervals63.py','intervalproof63.py'):copy(w/'code'/opt,k/'tools'/opt)
    for name,table in conformance(ev,w,k).items():
        put(k/'tables'/name,csvbytes(table))
        print(name,len(table))
if __name__=='__main__':
    assert __debug__
    install()
