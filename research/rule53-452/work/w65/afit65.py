"""Reconstruct the exact answer forest already verified in each of the eleven refits."""
from assess65 import *
from afit import answer65 as portable
import train65 as tr,replay65 as rp,pathfit63 as pf,base64,struct,sklearn
D=U/'afit'
REGAF='f90141dddea04c4aa874f9f58f3b4176d3445e0c8b03669655a465d9cce69c2d'
REPLAY='e485732bd1be8190361c183917e3cfd73ede43442b75647338633f86d2569dfe'
ORIGIN='d3474aef8d435c93a0b0e723c27b2a38b0c5073808bbe970d478ddd9fd892ad7'
PROG=Path(__file__).resolve()
def check():
    s=tr.current()
    assert sha(D/'registration.json')==REGAF and sha(D/'plan.md')==read(D/'registration.json')['plan']
    assert sha(D/'answer65.py')=='4bdd693751d09c92f2a7d485769b55663b75521dfc7d29a61edb746c9b20a1e5'
    assert sha(rp.LANE/'complete.json')==ORIGIN and sha(V/'oldref/train.in.z')=='4fbe6b67e2fd3e3c6101305961c6f84e45cc3cf1f6d5715acfd4893234ce8cd5'
    assert sha(Path(pf.__file__))=='bda9ec92a9e1b73b86c78b4afc1d1ad48529c89f93e5f1adf3f5c104f1714e6a'
    rp.verify_start(REPLAY)
    return dict(script=sha(PROG),reg=REGAF,portable=sha(D/'answer65.py'),input=sha(V/'oldref/train.in.z'),
                version=s['versions'],sklearn=sklearn.__version__,numpy=np.__version__,baseline=ORIGIN)
def export(m,n):
    assert m['n']==3 and len(m['trees'])==192 and n<255
    keys={};out=bytearray();nodes=0
    for tree in m['trees']:
        col,left,right,cut,y=[np.frombuffer(base64.b64decode(t),dtype='<i4' if i<3 else '<f8')for i,t in enumerate(tree)]
        assert len(col)==len(cut) and len(y)==3*len(cut)
        out.extend(struct.pack('<H',len(col)));nodes+=len(col)
        for j,c in enumerate(col):
            if c<0:
                b=y[3*j:3*j+3].tobytes()
                ref=keys.setdefault(b,len(keys))
                out.extend(struct.pack('<BH',255,ref))
            else:
                assert left[j]==j+1 and j+1<right[j]<len(col) and c<n
                out.extend(struct.pack('<BHd',c,right[j],cut[j]))
    head=struct.pack('<4sHHH',b'R65A',n,len(keys),len(m['trees']))
    return head+b''.join(keys)+out,nodes,len(keys)
def fit(tag):
    assert re.fullmatch('[a-z][a-z0-9]+',tag)
    control=check()
    folder=D/tag;folder.mkdir()
    key=once(folder/'start.json',dict(utc=now(),input=control,refits=11))
    g,t,f,groups,m=train_only()
    fs=unpack(V/'oldref/train.in.z')
    assert len(g)==len(fs)==551
    linked=tr.base_functions()
    outputs={}
    for label in tr.ALL:
        sub=folder/label
        s,k=tr.parts(label)
        a,c,test,_,lineage=selection(s,k,f,g,t)
        assert not lineage['crossings'] and lineage['rejected_v19']==1218
        assert not set(a)&set(c+test) and not set(c)&set(test) and len(a+c+test)==551
        _,prior,proof=rp.fitting(label,[a,c,test])
        assert proof==read(rp.LANE/'complete.json')['fits'][label]
        x=[];y=[]
        for j in a:
            row=g[j];spans=pf.coords(row['spans']);tokens=pf.covered_tokens(row['model_output'],spans)
            portion=len(tokens)/len(fs[j]['tx'])
            x.append(fs[j]['group'])
            y.append([int(bool(spans)),portion,int(portion>=.5)])
        design=hashlib.sha256(np.asarray(x,dtype='<f4').tobytes()+np.asarray(y,dtype='<f8').tobytes()).hexdigest()
        start=once(sub/'start.json',dict(utc=now(),input=key,label=label,fit_rows=digest(a),source=proof,design=design,values=len(x)))
        model=linked['forest_model'](x,y,'answer')
        assert digest(model)==prior['part']['answer']==read(D/'registration.json')['parts'][label]
        raw,nodes,nleaf=export(model,len(x[0]))
        enc=portable.load(raw)
        answer=np.asarray([portable.estimate(enc,z) for z in x],dtype='<f8')
        verify=linked['predict_forest'](model,x)
        assert np.isfinite(answer).all() and answer.tobytes()==verify.astype('<f8').tobytes()
        packed=zlib.compress(raw,9)
        h=save_bytes(sub/'weights.z',packed)
        assert sha(sub/'weights.z')==h and zlib.decompress((sub/'weights.z').read_bytes())==raw
        outputs[label]=once(sub/'complete.json',dict(utc=now(),label=label,start=start,portable_bytes=len(packed),model=digest(model),
                  fit_rows=digest(a),n=len(a),decisions=answer.size,matched=True,weights=h,uncompressed=hashlib.sha256(raw).hexdigest(),
                  distinct_leaves=nleaf,nodes=nodes))
        print(label,len(a),len(packed),answer.size,h[:16],now(),flush=True)
    assert len(set(outputs.values()))==11 and check()==control
    print('Final',once(folder/'complete.json',dict(utc=now(),start=key,outputs=outputs,script=sha(PROG))),flush=True)
if __name__=='__main__':fit(*sys.argv[1:])
