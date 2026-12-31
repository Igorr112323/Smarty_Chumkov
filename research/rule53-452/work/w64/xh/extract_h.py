"""Frozen two-layer, input-only extraction for the XH diagnostic."""
from pathlib import Path
import sys,os,hashlib,io,time,itertools,re,bisect,math
HOME=Path(__file__).resolve().parent
sys.path[:0]=[str(HOME.parent),str(HOME.parent/'xb'),str(HOME.parent/'xc')]
from flow64 import *
from xb64 import _HEAD,_bounds
import align_xc as source
sys.addaudithook(source.no_network)
assert os.environ['HF_HUB_OFFLINE']==os.environ['TRANSFORMERS_OFFLINE']=='1'
assert __debug__ and os.environ['TOKENIZERS_PARALLELISM']=='false'
sys.path.insert(0,str(Path(os.environ['BDEPS63'])/'packages'))
P=HOME/'local'
def verified():
    assert sha(HOME/'plan.md')=='6d939dc6d3d1902e722aef036f4283e4dbe676d7974b6d86bdd6d5ce4932d94e'
    assert sha(Path(source.__file__))=='938e950ea9d96a642b7b9c07ba63a1b6899b52154c4e71ef9db45e9051e95454'
    rec=source.check_source()
    enc=source.sem.Semantic('B',source.MODELS,threads=1,expected=rec['model_files'])
    t=enc.t
    t.set_num_threads(1)
    if t.get_num_interop_threads()!=1:t.set_num_interop_threads(1)
    t.use_deterministic_algorithms(True)
    assert t.__version__=='2.7.1+cpu' and enc.versions==rec['versions']
    assert str(next(enc.net.parameters()).device)=='cpu' and not enc.net.training
    assert len(enc.net.encoder.layer)==3
    return rec,enc
def selection(docids,ansids):
    # Select complete fragments in local order. Never use a document ID or labels.
    if len(docids)<=144:return docids
    from collections import Counter
    cnt=Counter(docids)
    query=set(ansids)
    weight={x:1/math.sqrt(1+cnt[x]) for x in query}
    bigrams=set(zip(ansids,ansids[1:]))
    candidates=[]
    for lo in range(0,len(docids),36):
        v=docids[lo:lo+36]
        overlap=sum(weight.get(x,0.) for x in sorted(set(v)))
        big=len(set(zip(v,v[1:]))&bigrams)
        candidates.append((-overlap-.6*big,lo))
    selected=sorted(k for _,k in sorted(candidates)[:4])
    return [u for l in selected for u in docids[l:l+36]]
def chunks(enc,g):
    tok=enc.tok
    all_rows=[];by_row=[];atoms=[];statistics=collections.Counter()
    for k,r in enumerate(g):
        d=_HEAD.sub('\n',r['document_text'])
        a=r['model_output']
        docids=tok(d,add_special_tokens=False,verbose=False)['input_ids']
        out=tok(a,add_special_tokens=False,return_offsets_mapping=True,verbose=False)
        ans=out['input_ids']
        bounds=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
        ends=[h for _,h in bounds]
        ix=[]
        for l,h in out['offset_mapping']:
            j=bisect.bisect_left(ends,l)
            assert j<len(bounds) and l<h and h-1<=ends[j],(k,j,l,h)
            ix.append(j)
        assert set(ix)==set(range(len(bounds)))
        atoms.append((bounds,_bounds(a),bool(a.strip() in d)))
        ind=[]
        lo=0
        bag=set(docids);freq=collections.Counter(docids)
        pairs=set(zip(docids,docids[1:]))
        while lo<len(ans):
            hi=min(lo+112,len(ans));end=hi
            while hi>lo and hi<len(ans) and ix[hi-1]==ix[hi]:hi-=1
            if hi==lo:hi=end
            aid=ans[lo:hi];n=len(aid)
            did=selection(docids,aid)
            ids=[tok.cls_token_id]+did+[tok.sep_token_id]+aid+[tok.sep_token_id]
            mid=len(did)+2
            tt=[0]*mid+[1]*(n+1)
            attributes=[]
            hits=set(did)
            for i in range(lo,hi):
                l,h=out['offset_mapping'][i]
                word=a[l:h]
                x=ans[i]
                attributes.append((float(x in hits),float(x in bag),freq[x]/(freq[x]+2),
                    float(i>0 and (ans[i-1],x) in pairs),float(i+1<len(ans) and (x,ans[i+1]) in pairs),
                    float(any(t.isdigit() for t in word)),float(word[:1].isupper()),float(i and ix[i-1]==ix[i]),
                    i/len(ans),len(ans)/(len(ans)+50),len(docids)/(len(docids)+200),min(1.,len(word)/9)))
            ind.append(len(all_rows))
            all_rows.append((k,ids,tt,mid,n,ix[lo:hi],attributes))
            statistics.update(windows=1,document_pieces_available=len(docids),document_pieces_selected=len(did),answer_pieces_used=n,
                num_unk=sum(u==tok.unk_token_id for u in aid))
            lo=hi
        by_row.append(ind)
        statistics.update(pairs=1,tokens=len(bounds),answer_pieces=len(ans),multi=len(ind)>1)
    assert statistics['tokens']==20836 and statistics['answer_pieces_used']==statistics['answer_pieces']
    print('Window coverage',dict(statistics),flush=True)
    return all_rows,by_row,atoms,dict(statistics)
def fixed_rows(enc,rows):
    t=enc.t
    net=enc.net
    out=[]
    with t.no_grad():
        for r in rows:
            k,ids,typ,mid,n,idx,features=r
            u=t.tensor([ids],dtype=t.long)
            tt=t.tensor([typ],dtype=t.long)
            states=net(input_ids=u,token_type_ids=tt,attention_mask=t.ones_like(u),output_hidden_states=True,return_dict=True).hidden_states
            x=states[-2][0].detach().contiguous().numpy()
            assert x.dtype==np.float32 and np.isfinite(x).all() and x.shape==(len(ids),312)
            out.append(x)
            if len(out)%200==0:print('frozen inputs',len(out),now(),flush=True)
    return np.concatenate(out,axis=0)
def prep():
    rec,enc=verified()
    g,empty,_,splits,groups,r=source_train()
    assert not empty
    register=lock(HOME/'input_start.json',dict(utc=now(),plan=sha(HOME/'plan.md'),dependencies=rec,code=sha(Path(__file__)),
        external={t:sha(HOME.parent/t) for t in ['data64.py','flow64.py','xc/align_xc.py','xb/xb64.py']},schemes=r['schemes'],role='train'))
    rows,by,atoms,stats=chunks(enc,g)
    base=time.perf_counter()
    table=fixed_rows(enc,rows);one=time.perf_counter()
    second=fixed_rows(enc,rows);two=time.perf_counter()
    assert np.array_equal(table,second)
    del second
    payload=io.BytesIO()
    np.save(payload,table,allow_pickle=False)
    h=save_bytes(P/'lower2.npy',payload.getvalue())
    proof=lock(HOME/'inputs.json',dict(utc=now(),registered=sha(HOME/'input_start.json'),shape=list(table.shape),array=h,statistics=stats,
            repeat_exact=True,layout=digest([rows,by,atoms]),elapsed_s=[one-base,two-one]))
    print('Input stage verified',h,stats,flush=True)
if __name__=='__main__':prep()
