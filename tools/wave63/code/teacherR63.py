"""R / first stage. A-only, group cross-fitted supervision with an exported tree teacher."""
from common63 import *
from continuity63 import source
from admission63 import admission,keys,v7
from spanver import fresh_ranker as fr, claims
from spanver.module import lexical_session
from spanver.local_ranker import logistic
from spanver.measurement import hit
import lean63 as lean
from collections import Counter
import ast
D1=dict(max_iter=140,max_leaf_nodes=31,learning_rate=.08,l2_regularization=5.,min_samples_leaf=25)
PLAN='7c34fe9452312a4d01a5fef4107499e1177ba35fe12aecf3df067f8c68c5336b'
P=RUN/'R'/'teacher'
REF=Path(os.environ['W61_PREV'])/'train_detector_ranker.py'
ARCHIVE=RUN/'oldref/train.in.z'
def link():
    assert sha(REF)=='e6dcf9f0f0d874773f0c63457b7cd6c9e140a1ac3c828e75b8d8c751ca265967'
    assert sha(Path(fr.__file__))=='10c6e770f44f1452982d5e2d979a83a5cd8b1c0ab3c293778cb27fdc2b80bb57'
    assert sha(ROOT/'spanver/measurement.py')=='c3bd508751b05de6f184ca4414d2b1b0f1810ab534cfb7050f03edc8b0d68796'
    allowed={'fit','fit_pair','params_of','fit_pair_matrix','export'}
    tree=ast.parse(REF.read_text('utf8'))
    funcs=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in allowed]
    assert {x.name for x in funcs}==allowed
    ns=dict(np=np,fr=fr,fresh_ranker=fr,SEED=0)
    exec(compile(ast.Module(body=funcs,type_ignores=[]),str(REF),'exec'),ns)
    return ns

def raw(a,d):
    with lexical_session():
        ctx=fr.Context(a,d)
        return [(l,r,ctx.vector(t,l,r)[0]) for l,r,t in claims.candidate_spans(a)]
def inputs(g):
    assert sha(ARCHIVE)=='4fbe6b67e2fd3e3c6101305961c6f84e45cc3cf1f6d5715acfd4893234ce8cd5'
    assert sha(ARCHIVE)==read(Path(os.environ['W61_CODE'])/'proof.json')['train.features']['sha256']
    old=unpack(ARCHIVE)
    cache={}
    count=0
    for r,z in zip(g,old,strict=True):
        n=z['base']
        q=[(l,t,z['vec'][j]) for j,(l,t) in enumerate(z['pos'][:n])]
        a,d=r['model_output'],r['document_text']
        assert raw(a,d)==q,'D1 stateless features not in sync'
        cache[(a,d)]=q
        count+=len(q)
    assert count==10085
    print('features',len(g),count,'verified',now(),flush=True)
    return cache

def safe(g,v,rows,train):
    allowed={g[i]['pair_id'] for i in train}
    documents={hashlib.sha256(g[i]['document_text'].encode()).hexdigest() for i in train}
    banned=set().union(*(keys(r) for r in g+v if r['pair_id'] not in allowed))
    subset=[]
    for r in rows:
        t=r['source_dataset']
        if t=='approved-train-derived-microclaims':continue
        if t=='ru_clause_gen_v19':
            assert not r.get('donor_corpora') and not r['spans'] and r['clean']
        elif t=='rushallu_style_v26_regenerated':
            if r['source_pair'] not in allowed or r['donor_document_sha256'] not in documents:continue
        elif r['pair_id'] not in allowed:continue
        if not keys(r)&banned:subset.append(r)
    lineage=v7.lineage_index(subset)
    assert allowed<=lineage.keys() and not set().union(*lineage.values())&banned
    return subset

def design(rows,cache):
    vectors=[];labels=[];weights=[];groups=[]
    for r in rows:
        key=(r['model_output'],r['document_text'])
        if key not in cache:cache[key]=raw(*key)
        table=cache[key]
        spans=[(q['start'],q['end']) for q in r['spans']]
        groups.append((r,len(vectors),[(l,t) for l,t,x in table]))
        base=1./math.sqrt(max(1,len(table)))
        for l,t,x in table:
            y=int(any(hit((l,t),g) for g in spans))
            vectors.append(x)
            labels.append(y)
            weights.append(base*(4. if y else 1.))
    x=np.array(vectors,dtype=float);y=np.array(labels);w=np.array(weights,dtype=float)
    assert x.shape==(len(y),57) and np.isfinite(x).all() and set(y)=={0,1}
    return x,y,w,groups
def predict(a,d,xy,probs,gate):
    rows=[dict(start=l,end=r,risk=float(p),vector=x) for (l,r,x),p in zip(xy,probs,strict=True)]
    vec=fr.pair_features(rows,a,d)
    g=logistic(vec,gate,len(fr.PAIR_FEATURE_NAMES))
    b=max(probs,default=0.)
    out=[]
    for block,w in lean.prepare(a,d):
        scores=[]
        for _,_,left,right,_ in block['bounds']:
            length=right+1-left
            x=max((z['risk']*max(0,min(right,z['end'])-max(left,z['start'])+1)/length for z in rows),default=0.)
            scores.append(float(x))
        out.append((g,float(b),scores))
    return out

def twice(func,dataset,test,cache):
    x,y,w,groups=dataset
    flat=[v for ad in test for _,_,v in cache[ad]]
    vx=np.array(flat,dtype=float)
    accepted=None
    for repeat in range(2):
        model=func['fit'](x,y,w,D1)
        forest=func['export'](model)
        gate,_=func['fit_pair'](model,x,groups)
        pr=model.predict_proba(vx)[:,1]
        exported=np.array([fr.predict_candidate(forest,v) for v in flat])
        gap=float(np.max(np.abs(exported-pr)))
        assert gap<1.e-10
        result=[];k=0
        for a,d in test:
            xy=cache[a,d]
            with lexical_session():result.append(predict(a,d,xy,exported[k:k+len(xy)],gate))
            k+=len(xy)
        assert k==len(exported)
        report=dict(matrix=hashlib.sha256(x.tobytes()+y.tobytes()+w.tobytes()).hexdigest(),
            shape=list(x.shape),pos=int(y.sum()),trees=digest(forest),gate=digest(gate),
            probability=digest(exported.tolist()),max_gap=gap,targets=digest(result))
        if repeat:assert accepted==report
        else:accepted=report
    return result,report

def load(key):
    p=P/key
    proof=read(p/'proof.json')
    assert sha(p/'targets.z')==proof['archive']
    data=unpack(p/'targets.z')
    assert proof['targets']==digest(data)
    return data,proof
def run():
    assert plan('R')==PLAN
    g,v,t,f,_,rec=source()
    func=link()
    files={n:sha(CODE/n) for n in ('teacherR63.py','common63.py','continuity63.py','admission63.py','lean63.py','ground63.py')}
    lock(P/'start.json',dict(utc=now(),plan=PLAN,old=sha(REF),cache=sha(ARCHIVE),assignments=rec['schemes'],
        files=files,teacher=D1,seed=0))
    cache=inputs(g)
    records={}
    for s,k in ([(s,k) for s in f for k in range(5)]+[('full',0)]):
        part=f[s if s!='full' else 'v7']
        ix=role(part,k)[0] if s!='full' else list(range(len(g)))
        name=s+str(k) if s!='full' else 'full'
        p=P/name
        rows,ancestors=admission(g,v,t,ix,s,k)
        if not (p/'proof.json').is_file():
            out={}
            fits=[]
            for j in sorted(set(part[i] for i in ix)):
                train=[i for i in ix if part[i]!=j]
                test=[i for i in ix if part[i]==j]
                assert not set(train)&set(test)
                subset=safe(g,v,rows,train)
                z=design(subset,cache)
                print('R matrix',name,j,z[0].shape,now(),flush=True)
                args=[(g[i]['model_output'],g[i]['document_text']) for i in test]
                pred,how=twice(func,z,args,cache)
                how.update(inner=j,train=digest(train),test=digest(test),n_fit=len(train),n_target=len(test),
                    sources=Counter(r['source_dataset'] for r in subset),ordered=v7.digest([r['pair_id'] for r in subset]),
                    crossings=0,repeat=True)
                fits.append(how)
                assert not set(map(str,test))&set(out)
                out.update((str(i),pred[idx]) for idx,i in enumerate(test))
                lock(p/(str(j)+'.json'),how)
                print('R inner',name,j,how['trees'][:15],how['max_gap'],now(),flush=True)
            assert set(out)==set(map(str,ix))
            pack(p/'targets.z',out)
            lock(p/'proof.json',dict(utc=now(),start=sha(P/'start.json'),lineage=ancestors,fit=digest(ix),
                folds=fits,targets=digest(out),archive=sha(p/'targets.z')))
        saved,proof=load(name)
        assert set(saved)==set(map(str,ix)) and digest(ancestors)==digest(proof['lineage'])
        assert proof['fit']==digest(ix) and proof['start']==sha(P/'start.json')
        assert all(d['repeat'] and not d['crossings'] for d in proof['folds'])
        records[name]=sha(p/'proof.json')
    lock(P/'ready.json',dict(utc=now(),groups=records,plan=PLAN,n_fits=35,repeats=2))
    print('teacher complete',sha(P/'ready.json'),now(),flush=True)

if __name__=='__main__':run()
