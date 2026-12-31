"""Synthetic header perturbations on open C only. No fitting or ranking."""
from pathlib import Path
import os,sys,re,json,math,string,collections
D=Path(__file__).resolve().parent
W=D.parent
sys.path[:0]=[str(W),str(W/'xi'),str(W/'xa'),str(W/'xc'),str(W/'xd')]
from flow64 import *
from xiportable import xi64 as xi
import xa64 as xa,xc64 as xc,xd64 as xd
RX=re.compile(r'(?m)^(##[ \t]+)([a-zA-Z]+-)?([0-9]+)([ \t]*)(\r?\n|$)')
letter=string.ascii_lowercase
def shift_letters(x):
    return x.translate(str.maketrans(letter+letter.upper(),letter[7:]+letter[:7]+letter[7:].upper()+letter[:7].upper()))
def variants(d):
    counts=collections.Counter('prefixed' if m[2] else 'numeric' for m in RX.finditer(d))
    changed=RX.sub(lambda m:m[1]+(m[2] or '')+m[3].translate(str.maketrans('0123456789','1234567890'))+m[4]+m[5],d)
    alpha=RX.sub(lambda m:m[1]+shift_letters(m[2] or '')+m[3]+m[4]+m[5],d)
    stripped=RX.sub(lambda m:m[5],d)
    assert len(d)==len(changed)==len(alpha)
    return counts,dict(digits=changed,prefix=alpha,remove=stripped)
def runpair(doc,a,m,im):
    theta=m['theta']
    assert im['theta']==theta
    ap,features=xa.infer_features64(doc,a,dict(m['a'],theta=theta))
    cp,other=xc.infer_features64(doc,a,dict(m['c'],theta=theta))
    assert features==other
    if a.strip() in xi.ent._lib_ground._HDR.sub('\n',doc):qp=()
    else:
        q=dict(name='Q-18651',stage='Q',weights={'theta':theta},recipe=(1,3,3,.7,.25,3))
        pred,_=xi.ent.analyze(a,doc,q)
        qp=tuple((t['start'],t['end']) for t in pred)
    blocks,op=xi.prep64(doc,a)
    raw=[];original=[]
    for (b,t),events in blocks:
        state,ch=xi.cost.inputs(a,b,t,events,im)
        original.extend(ch)
        raw.extend(xi.cost.decide(state,xi.LEGACY))
    assert all(tuple(x)==tuple(y) for x,y in zip(features,original,strict=True))
    marked=xd.finalize64(qp,op)
    combined=xd.combine64(a,(ap,cp,qp),op,m['recipe'])
    main=xi.sem_apply(tuple(raw),op)
    return (qp,marked,ap,cp,combined,tuple(raw),main),features
def examine():
    reg=read(D/'registration.json')
    assert reg['plan']==sha(D/'plan.md') and sha(W/'registration.json')==reg['registration']
    g,_,_,splits,groups,r=source_train()
    selected=('Q-18651','XS-0','XA-1554','XC-329','XD-251','AE-10036','XI-130')
    ref=[('xs','833'),('xs','0'),('xa','1554'),('xc','329'),('xd','251'),('xi','4914'),('xi','130')]
    z={}
    for folder,num in ref:
        if folder in z:continue
        path=W/folder/'local/coords.json'
        assert sha(path)==read(W/folder/'results.json')['local_coords']
        z[folder]=read(path)
    pins={k:sha(W/k/'results.json') for k in z}
    script=[Path(m.__file__) for m in [xi,xi.ent,xi.cost,xi.du,xi.proof,xa,xc,xd]]+[Path(__file__),W/'xi/xiportable/sem64.py']
    source={p.relative_to(W).as_posix():sha(p) for p in script}
    lock(D/'started.json',dict(utc=now(),registration=sha(D/'registration.json'),results=pins,source=source))
    data=[variants(r['document_text']) for r in g]
    counts=sum((k for k,_ in data),collections.Counter())
    summary={}
    for scheme,f in splits.items():
        log={};totals=collections.Counter();traces=[]
        for k in range(5):
            tag=scheme+str(k)
            h=W/'xd/models'/(tag+'-251.json')
            assert sha(h)==read(W/'xd/results.json')['models']['251|'+scheme][k]
            d=read(h)
            assert d['base']==[1554,329,833] and d['recipe']==['M','M',4,2,9]
            m=W/'xi/models'/(tag+'.json')
            assert sha(m)==read(W/'xi/training.json')['folds'][tag]['sha256']
            xi_model=read(m)
            for i in role(f,k)[1]:
                src=g[i]['document_text'];a=g[i]['model_output']
                keys,vs=data[i]
                pred,ft=runpair(src,a,d,xi_model)
                for (folder,num),p in zip(ref,pred,strict=True):
                    assert tuple(map(tuple,z[folder][scheme+'.C'][num][i]))==p
                totals['reference_matches']+=len(ref)
                if not keys:continue
                label='+'.join(sorted(keys))
                for mode,doc in vs.items():
                    if doc==src:continue
                    p2,x=runpair(doc,a,d,xi_model)
                    changed=sum(a!=b for a,b in zip(ft,x,strict=True))
                    vals=sum(sum(u!=v for u,v in zip(p,t,strict=True)) for p,t in zip(ft,x,strict=True))
                    row=log.setdefault(label+'.'+mode,dict(n=0,tokens=0,dimensions=0,changed_rows=0,changed_tokens=0,changed_values=0,
                      predictions={m:[0,0] for m in selected}))
                    row['n']+=1;row['tokens']+=len(ft);row['dimensions']+=5*len(ft)
                    row['changed_rows']+=bool(changed);row['changed_tokens']+=changed;row['changed_values']+=vals
                    for j,name in enumerate(selected):
                        row['predictions'][name][0]+=int(pred[j]!=p2[j])
                        row['predictions'][name][1]+=int(bool(pred[j])!=bool(p2[j]))
                    traces.append((mode,label,digest(ft),digest(x),digest(pred),digest(p2)))
            print('Headings',tag,totals['reference_matches'],now(),flush=True)
        assert totals['reference_matches']==551*len(selected)
        summary[scheme]=dict(totals=dict(totals),details=log,results=digest(traces))
        print(scheme,[(name,record['n'],record['changed_rows'],record['predictions']['XI-130'],record['predictions']['XD-251']) for name,record in log.items()],flush=True)
    lock(D/'complete.json',dict(utc=now(),header_counts=dict(counts),scope='C, train only',source=sha(D/'started.json'),metrics=False,
                names=selected,columns=['changed_coordinates','changed_nonempty'],results=summary))
if __name__=='__main__':examine()
