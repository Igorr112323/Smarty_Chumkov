"""OOF teachers. No textual input, weights or detector signals from other folds at fitting time."""
from common63 import *
from continuity63 import source
from rebuildB63 import checked_cache
from spanver import statement62 as st,evidence62 as ev
import fitA as old
import zipfile
import lean63 as lean
P=RUN/'Z/teacher'
PLAN='390a33d5998f28034175938bfeabe8e7578b96f49b70c20da0fed91f4dfafd3a'
PRIOR='13e7d6e62600382d2989dc95e96b8aa7266a6aec13ca4616f69ff931b414dd70'
def baseline():
    path=Path(os.environ['BASE62'])/'evidence/experiments.zip'
    assert sha(path)==PRIOR
    entries={}
    with zipfile.ZipFile(path) as z:
        for item in ('A/training_B2.json','A/training_B2_full.json'):
            ref=json.loads(z.read(item))
            assert ref['branch']=='B2'
            assert ref['source']=={Path(i.__file__).name:sha(Path(i.__file__)) for i in [old,ev,st]}
            for k in ref['fits']:
                key=k['scheme'] if k['scheme']=='full' else k['scheme']+str(k['fold'])
                entries[key,k['code']]=k
    assert len(entries)==22
    return entries
def slice_only(matrices,ix):
    result=[]
    for part in matrices:
        mask=np.isin(part[2],ix)
        q=tuple(x[mask] for x in part)
        assert set(q[2])==set(ix)
        result.append(q)
    return result
def proof(arrays):
    return [dict(n=int(x[0].shape[0]),dim=int(x[0].shape[1]),sha=hashlib.sha256(
        b''.join(t.tobytes() for t in x)).hexdigest()) for x in arrays]
def fit(arrays,ix,kind,check):
    enc,model=old.fit_model(arrays,ix,kind)
    if check:
        other,_=old.fit_model(arrays,ix,kind)
        assert enc==other
    return model,dict(sha256=hashlib.sha256(enc.encode()).hexdigest(),bytes=len(enc),index_sha=digest(ix),code=kind)
def mix(x,y):return [(a+b)*.5 for a,b in zip(x,y,strict=True)]
def transfer(models,fs,extra,bounds):
    (a,b),(c,d)=[st.predict_both(m,fs,extra) for m in models]
    pair=mix(a,c)
    options=list(zip(fs['loc'],[mix(x,y) for x,y in zip(b,d,strict=True)],strict=True))
    units=[]
    for _,_,start,end,_ in bounds:
        weights=[(max(0,min(end,r)+1-max(start,l)),p) for (l,r),p in options]
        n=sum(w for w,p in weights)
        units.append([sum(w*p[j] for w,p in weights)/n for j in range(2)] if n else pair)
    return [pair,units]

def load(key):
    path=P/key
    raw=unpack(path/'target.z')
    info=read(path/'proof.json')
    assert info['targets']==digest(raw) and info['archive']==sha(path/'target.z')
    assert set(map(int,raw.keys()))==set(info['included'])
    return raw,info
def process(arrays,part,key,idx,ids,bounds,features,extra):
    node=P/key
    if (node/'proof.json').is_file():
        _,meta=load(key)
        assert meta['included']==idx and meta['start']==sha(P/'start.json')
        return
    models_=[]
    target={}
    blocks=sorted({part[i] for i in idx})
    assert len(blocks)==(5 if key=='full' else 3)
    for block in blocks:
        train=[i for i in idx if part[i]!=block]
        omitted=[i for i in idx if part[i]==block]
        assert not set(ids[i] for i in train)&set(ids[i] for i in omitted)
        inner=slice_only(arrays,train)
        enc,info=zip(*(fit(inner,train,k,True) for k in 'EF'))
        models_.append(dict(teachers=info,fit=digest(train),rows=len(train),case=digest(omitted),
            size_target=len(omitted),matrices=proof(inner),block=block,repeat=True,intersection=0))
        for i in omitted:
            assert str(i) not in target
            target[str(i)]=transfer(enc,features[i],extra[i],bounds[i])
    assert set(map(int,target.keys()))==set(idx)
    node.mkdir(parents=True,exist_ok=True)
    p=node/'target.z'
    if not p.exists():pack(p,target)
    assert unpack(p)==target
    rec=lock(node/'proof.json',dict(utc=now(),archive=sha(p),targets=digest(target),included=idx,
        fit=digest(idx),folds=models_,start=sha(P/'start.json')))
    load(key)
    print('inner',key,len(idx),rec['targets'][:14],now(),flush=True)

def main():
    assert plan('Z')==PLAN
    ref=baseline()
    g,_,_,splits,groups,receipt=source()
    fs,bert=checked_cache()
    extra=[[t[1] for t in row] for row in bert]
    arrays=old.data_matrices(g,fs,extra)
    ids={i:h for h,q in enumerate(groups) for i in q}
    bounds=[]
    for z in g:
        blocks=list(lean.prepare(z['model_output'],z['document_text']))
        assert len(blocks)==1
        bounds.append(blocks[0][0]['bounds'])
    jobs={s+str(k):(part,role(part,k)[0]) for s,part in splits.items() for k in range(5)}
    jobs['full']=(splits['v7'],list(range(len(g))))
    lock(P/'start.json',dict(utc=now(),plan=PLAN,code=sha(Path(__file__)),prior=PRIOR,
        encoder=sha(RUN/'rubert/proof.json'),schemes=receipt['schemes'],matrices=proof(arrays)))
    for key,(part,ix) in jobs.items():
        p=P/'comparisons'/(key+'.json')
        if not p.exists():
            data=slice_only(arrays,ix)
            entries=[]
            for code in 'EF':
                _,rec=fit(data,ix,code,False)
                expect=ref[key,code]
                assert len(ix)==expect['train']
                entries.append(dict(found=rec,ok=all(rec[k]==expect[k] for k in rec),expected=expect['sha256']))
            lock(p,dict(utc=now(),records=entries,start=sha(P/'start.json')))
        assert read(p)['start']==sha(P/'start.json') and all(x['ok'] for x in read(p)['records']),key
        print('reference',key,'both matched',now(),flush=True)
    for key,(part,ix) in jobs.items():process(arrays,part,key,ix,ids,bounds,fs,extra)
    out={k:sha(P/k/'proof.json') for k in jobs}
    summary={k:sha(P/'comparisons'/(k+'.json')) for k in jobs}
    lock(P/'ready.json',dict(utc=now(),plan=PLAN,groups=out,start=sha(P/'start.json'),comparison=summary))
    print('teacher complete',sha(P/'ready.json'),now(),flush=True)
if __name__=='__main__':main()
