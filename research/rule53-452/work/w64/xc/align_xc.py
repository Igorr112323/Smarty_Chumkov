"""XC. Only frozen, public train evidence. No labels or network calls are needed for the encoder."""
from pathlib import Path
import hashlib,json,os,sys,zlib
from importlib import metadata
import numpy as np
from spanver import semantic62 as sem,evidence62 as ev
from common63 import digest,read,sha,lock,now,jbytes

HERE=Path(__file__).resolve().parent
BASE=Path(os.environ['WORK63'])
SRC=BASE/'rubert'
MODELS=Path(os.environ['BERT63']).resolve()
TRAIN_DIGEST='51f7e562e4c7809e2318b80565e0582a57c5b5f9b2d7b1a046f2956aa121c808'
LEX='2f9be3f6e51a79bd7a3a3c9db163383e594a21503b2340335cd0ed2f9bec36aa'
FIRST='90e4566e6313e31155bb7c879d6381d6192c250a10f3716bad5689cd2e4f0f6e'
PROOF='acc0e129ddce49d7a62c0d1fa5fbbc705a59f5efa76ceb3e59100a73168f7c08'
BUILD='30fb0e219c0faf70bb820c2de586b9287ecc2fd048dd163fd025ccc3cc9b2a5c'
DIM=3*(10*3+5*6)+6+24
def no_network(event,args):
    if event in ('socket.connect','socket.sendto','socket.getaddrinfo'):
        raise RuntimeError('XC forbids any network request')

def secure(p):
    assert p==p.resolve(strict=True) and p.is_file() and not p.is_symlink() and p.drive=='F:'
    return p

def check_source():
    assert os.environ['HF_HUB_OFFLINE']=='1' and os.environ['TRANSFORMERS_OFFLINE']=='1'
    assert os.environ['TOKENIZERS_PARALLELISM']=='false' and os.environ['OMP_NUM_THREADS']=='1'
    assert sha(secure(SRC/'start.json'))==FIRST and sha(secure(SRC/'proof.json'))==PROOF
    orig=read(SRC/'start.json')
    check=read(SRC/'proof.json')
    registered=read(HERE.parent/'registration.json')
    assert orig['train']['training_data_sha256']['train.jsonl']==registered['registry']
    assert orig['schemes']==registered['schemes']
    assert orig['plan']==sha(secure(BASE/'plans/bert/plan.md'))
    assert orig['source']==sha(secure(BASE/'code/rebuildB63.py'))==BUILD
    assert check['all_equal'] and check['start']==FIRST and len(check['results'])==2
    ref=orig['expected']
    assert (ref['role'],ref['n'],ref['sha256'])==('train',551,TRAIN_DIGEST)
    assert sha(secure(Path(sem.__file__)))==ref['encoder']
    assert sha(secure(Path(ev.__file__)))==ref['source']
    for j,res in enumerate(check['results'],1):
        assert res['iteration']==j and res['count']==551 and res['sha256']==TRAIN_DIGEST
        assert sha(secure(SRC/('train_B%d.z'%j)))==TRAIN_DIGEST
    assert sha(secure(BASE/'oldrun/A/train_L.z'))==orig['lexical']==LEX
    assert sem.files(MODELS,'B')==ref['hashes'] and len(ref['hashes'])==6
    for part,val in ref['hashes'].items():
        assert sha(secure(MODELS/part))==val
    versions=[metadata.version(k) for k in ('torch','transformers','tokenizers')]
    assert versions==ref['versions']==orig['versions']==['2.7.1+cpu','4.53.3','0.21.4']
    assert len(orig['wheels'])==21
    for wheel,val in orig['wheels'].items():
        assert sha(secure(Path(os.environ['BDEPS63'])/'wheels'/wheel))==val
    return dict(previous=FIRST,proof=PROOF,code=BUILD,versions=versions,
        caches=[TRAIN_DIGEST,TRAIN_DIGEST],used_copy=1,lexical=LEX,model_files=ref['hashes'],
        train=registered['registry'],schemes=registered['schemes'],units='answer then evidence62.units',
        weights='frozen',lexical_code=ref['source'],encoder_code=ref['encoder'],wheels=digest(orig['wheels']))

def _roles(text,offsets,source):
    """Content, numerals, initial uppercase, unseen stems, noninitial pieces."""
    roots={ev.russian_stem(ev.norm(m[0])) for m in ev._WORD.finditer(source)}
    words=list(ev._WORD.finditer(text))
    out=[]
    j=0
    for lo,hi in offsets:
        while j<len(words) and words[j].end()<=lo:j+=1
        if j>=len(words) or words[j].start()>=hi:
            out.append((0,0,0,0,0))
            continue
        word=words[j][0]
        norm=ev.norm(word)
        numeric=word[0].isdigit()
        major=bool(numeric or len(word)>2 and norm not in ev._IGNORE)
        out.append((major,numeric,word[0].isupper(),major and ev.russian_stem(norm) not in roots,lo>words[j].start()))
    return np.asarray(out,dtype=bool).reshape(-1,5)

def _summarize(raw,roles):
    summary=[]
    for v in (raw.mean(0),raw.min(0),raw.max(0)):
        summary.extend(v.tolist())
    for key in range(5):
        subset=raw[roles[:,key],:6]
        summary.extend(subset.mean(0).tolist() if len(subset) else [0.]*6)
    return summary

def _aligned(model,premise,answer):
    tok=model.tok
    torch=model.t
    src=tok(premise,add_special_tokens=False,return_offsets_mapping=True)
    tgt=tok(answer,add_special_tokens=False,return_offsets_mapping=True)
    p=src['input_ids'][:192];h=tgt['input_ids']
    if not p or not h:return [0]*DIM
    support=premise[:src['offset_mapping'][len(p)-1][1]]
    roles=_roles(answer,tgt['offset_mapping'],support)
    assert len(roles)==len(h)
    pids=np.asarray(p)
    traces=[[],[],[]]
    means=[]
    with torch.inference_mode():
        for start in range(0,len(h),124):
            part=h[start:start+124]
            ids=[tok.cls_token_id]+p+[tok.sep_token_id]+part+[tok.sep_token_id]
            cut=len(p)+2
            encoded=model.net(input_ids=torch.tensor([ids]),token_type_ids=torch.tensor([[0]*cut+[1]*(1+len(part))]),
                output_hidden_states=True,output_attentions=True)
            ix=np.arange(len(part))
            for layer in range(3):
                reps=torch.nn.functional.normalize(encoded.hidden_states[layer+1][0],dim=1)
                a=reps[cut:-1];d=reps[1:cut-1]
                cos=(a@d.T).numpy()
                match=cos.argmax(1)
                nearest=cos[ix,match]
                runners=np.partition(cos,-2,axis=1)[:,-2] if len(p)>1 else nearest
                mutual=(cos.argmax(0)[match]==ix)
                att=encoded.attentions[layer][0,:,cut:-1,1:cut-1].mean(0).numpy()
                att_idx=att.argmax(1)
                mass=att.sum(1)
                exact=(pids[match]==np.asarray(part))
                gap=np.diff(match,prepend=match[0])
                ordered=(gap>0)&(gap<=5)
                neighbor=(np.abs(gap)<=4)
                neighbor[0]=False
                confidence=att[ix,match]/np.maximum(mass,1.e-10)
                row=np.stack([nearest,nearest-runners,mutual,match==att_idx,ordered,exact,
                    neighbor,mass,confidence,np.abs(match-att_idx)/len(p)],axis=1)
                traces[layer].append(row.astype(np.float64))
                if layer==2:
                    difference=(a.mean(0)-d.mean(0)).numpy().astype(float)
                    means.append((len(part),difference.reshape(13,24).mean(0)))
    out=[]
    for parts in traces:
        matrix=np.vstack(parts)
        assert matrix.shape==(len(h),10)
        out.extend(_summarize(matrix,roles))
    out.extend(roles.mean(0).tolist())
    out.append(len(h)/max(1,len(p)))
    out.extend((sum(n*v for n,v in means)/len(h)).tolist())
    assert len(out)==DIM and np.isfinite(out).all()
    return [int(round(z*100000.)) for z in out]

def table(model,texts):
    rows=[]
    for i,(d,a) in enumerate(texts):
        src=ev.Source(d)
        cache={}
        items=[a]+[a[l:r+1] for l,r in ev.units(a)]
        units=[]
        for t in items:
            if t not in cache:cache[t]=_aligned(model,src.retrieve(t),t)
            units.append(cache[t])
        rows.append(units)
        if (i+1)%100==0:print('XC contexts',i+1,now(),flush=True)
    return rows

def inputs(texts,record,put):
    assert len(texts)==551
    previous=read(SRC/'start.json')
    assert previous['expected']['role']=='train'
    cache=json.loads(zlib.decompress((SRC/'train_B1.z').read_bytes()))
    lex=[ev.features(a,d) for d,a in texts]
    lex_data=zlib.compress(jbytes(lex),5)
    assert hashlib.sha256(lex_data).hexdigest()==LEX
    assert len(cache)==len(lex)==551
    assert all(len(z)==1+len(v['loc']) for z,v in zip(cache,lex,strict=True))
    assert all(len(t)==3 and all(len(v)==30 and np.isfinite(v).all() for v in t) for z in cache for t in z)
    print('XC train-only input identity and length checked',sum(map(len,cache)),flush=True)
    target=HERE/'local/alignment.z'
    proof=HERE/'alignment.json'
    if not proof.exists():
        passes=[]
        for j in (1,2):
            model=sem.Semantic('B',MODELS,threads=1,expected=record['model_files'])
            assert model.versions==record['versions']
            model.t.use_deterministic_algorithms(True)
            assert not model.net.training and model.t.get_num_threads()==1
            assert str(next(model.net.parameters()).device)=='cpu'
            rows=table(model,texts)
            del model
            assert all(len(x)==len(y) for x,y in zip(rows,cache,strict=True))
            payload=zlib.compress(jbytes(rows),5)
            sig=put(target,payload)
            passes.append(dict(pass_index=j,digest=digest(rows),compressed=sig,units=sum(map(len,rows))))
            print('XC contextual pass',j,sig,now(),flush=True)
        assert passes[0]['compressed']==passes[1]['compressed']
        lock(proof,dict(utc=now(),source=record,start=sha(HERE/'start.json'),passes=passes,
                  dimensions=DIM,unit='answer and statement',feature_repeat_exact=True))
    receipt=read(proof)
    assert receipt['start']==sha(HERE/'start.json') and receipt['source']==record and receipt['feature_repeat_exact']
    assert sha(target)==receipt['passes'][0]['compressed']==receipt['passes'][1]['compressed']
    vectors=json.loads(zlib.decompress(target.read_bytes()))
    assert digest(vectors)==receipt['passes'][0]['digest']==receipt['passes'][1]['digest']
    groups=[]
    for l,b,x in zip(lex,cache,vectors,strict=True):
        channels=[np.asarray([l['main'],*l['blocks']],float),
                  np.asarray(b,float).reshape(len(b),90),np.asarray(x,float)/100000.]
        assert all(np.isfinite(q).all() and q.shape[0]==len(l['loc'])+1 for q in channels)
        groups.append((l['loc'],channels))
    return groups
