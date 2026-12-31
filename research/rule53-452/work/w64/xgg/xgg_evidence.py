"""Fixed, training-only support summaries. Never imports external inference code."""
import hashlib,json,math,re,struct
from collections import defaultdict
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgg') and __debug__
PUBLIC=Path('F:/Smarty_Chumkov_work/resources/public-models')
PIN=(('mnli','8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c',
      'MoritzLaurer/mDeBERTa-v3-base-mnli-xnli',
      '65af59b1ff4450b09ecbf13ca35c840dbf038b26ff8e10e5ea89ca724828ed1e',
      'deberta.embeddings.word_embeddings.weight','F16',251000,768),
     ('mini','0a71e92a985b6e1ad1828cf67ce9c459639c1dca',
      'MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli',
      '91b323ccf247ec1e3b5925d566230bae7c52de8147e6062b42e250089a3fc80b',
      'roberta.embeddings.word_embeddings.weight','F32',250002,384))
CYR=re.compile('[а-яё]{3,}')
def sha(path):
    value=hashlib.sha256()
    with path.open('rb') as src:
        while block:=src.read(2**20):value.update(block)
    return value.hexdigest()
def verify(reg):
    receipts={}
    for tag,rev,name,h,key,dtype,size,width in PIN:
        folder=PUBLIC/(tag+'-'+rev)
        p=folder/'receipt.json'
        assert folder==folder.resolve() and p==p.resolve() and sha(p)==reg[tag]
        rec=json.loads(p.read_bytes())
        assert rec['license']=='mit' and rec['rev']==rev and rec['model']==name
        assert rec['files']['model.safetensors']==h
        assert set(rec['files'])=={'README.md','config.json','model.safetensors','special_tokens_map.json',
          'tokenizer.json','tokenizer_config.json',('spm.model' if tag=='mnli' else 'sentencepiece.bpe.model')}
        for fn,digest in rec['files'].items():
            path=folder/fn
            assert path.resolve()==path and path.is_file() and sha(path)==digest
        assert 'license: mit' in (folder/'README.md').read_text(encoding='utf8').lower()
        cfg=json.loads((folder/'config.json').read_bytes())
        assert (cfg['hidden_size'],cfg['vocab_size'])==(width,size)
        receipts[tag]=dict(model=name,rev=rev,license=rec['license'],receipt=reg[tag],
          files=rec['files'],shape=[size,width],dtype=dtype,tensor=key,serialized_to_product=False)
    return receipts

def basis(pin):
    tag,rev,name,h,key,dtype,size,width=pin
    folder=PUBLIC/(tag+'-'+rev)
    src=folder/'model.safetensors'
    with src.open('rb') as f:
        n=struct.unpack('<Q',f.read(8))[0]
        assert 0<n<500000
        meta=json.loads(f.read(n))[key]
    assert meta['shape']==[size,width] and meta['dtype']==dtype
    start,end=meta['data_offsets']
    kind=np.dtype('<f2' if dtype=='F16' else '<f4')
    assert end-start==size*width*kind.itemsize and start>=0 and end+n+8<=src.stat().st_size
    points=json.loads((folder/'tokenizer.json').read_bytes())['model']
    assert points['type']=='Unigram' and len(points['vocab'])<=size
    terms={}
    for j,(tok,weight) in enumerate(points['vocab']):
        if tok.startswith('▁') and CYR.fullmatch(tok[1:]):
            terms.setdefault(tok[1:].replace('ё','е'),j)
    assert len(terms)>100
    raw=np.memmap(src,dtype=kind,mode='r',offset=8+n+start,shape=(size,width))
    arr=raw[list(terms.values())].astype(np.float64,copy=True)
    del raw
    arr-=arr.mean(axis=0)
    scales=np.linalg.norm(arr,axis=1,keepdims=True)
    assert np.all(scales>0)
    arr/=scales
    assert np.isfinite(arr).all()
    index={word:i for i,word in enumerate(terms)}
    return index,max(map(len,index)),arr

def identifier(word,index,maximum):
    if word[4] or not word[3] or not CYR.fullmatch(word[0]):return -1
    s=word[0]
    limit=max(3,min(5,(len(s)+1)//2))
    for j in range(min(maximum,len(s)),limit-1,-1):
        i=index.get(s[:j])
        if i is not None:return i
    return -1

def measure(source,reply,b):
    index,maximum,arr=b
    where=defaultdict(list)
    doc_ids=[];doc_pos=[]
    for j,w in enumerate(source):
        if w[3] and not w[4] and CYR.fullmatch(w[0]):where[w[1]].append(j)
        key=identifier(w,index,maximum)
        if key>=0:doc_ids.append(key);doc_pos.append(j)
    total=novel=0
    eligible=[]
    for j,w in enumerate(reply):
        if not w[3] or w[4] or not CYR.fullmatch(w[0]):continue
        total+=1
        if w[1] in where:continue
        novel+=1
        ident=identifier(w,index,maximum)
        if ident>=0:eligible.append((j,ident))
    base=(novel/max(1,total),len(eligible)/max(1,novel),len(doc_ids)/max(1,len(source)))
    extra=(0.,)*7
    if eligible and doc_ids:
        rows=[ident for _,ident in eligible]
        similarity=np.clip(arr[rows]@arr[doc_ids].T,-1.,1.)
        best=similarity.max(axis=1)
        avg=similarity.mean(axis=1)
        mutual=similarity.max(axis=0)
        pos={k:v for v,k in enumerate(doc_pos)}
        gap=[];matched=[];near=[]
        for i,(j,_) in enumerate(eligible):
            refs={k for t in range(max(0,j-5),min(len(reply),j+6))
                    if t!=j for k in where.get(reply[t][1],())}
            context={pos[x] for t in refs for x in range(t-12,t+13) if x in pos}
            loc=max(float(similarity[i,k]) for k in context) if context else float(best[i])
            gap.append(float(best[i])-loc)
            matched.append(float(np.any((similarity[i]>=best[i]-1e-12)&(similarity[i]>=mutual-1e-12))))
            near.append(max(0.,loc))
        novelty=sorted((1.-x for x in near),reverse=True)
        top=max(1,(len(novelty)+3)//4)
        extra=(float(best.mean()),float((best-avg).mean()),math.fsum(gap)/len(gap),
               math.fsum(matched)/len(matched),math.fsum(novelty)/len(novelty),
               math.fsum(novelty[:top])/top,float(best.std()))
    stats=tuple(round(v*4096.) for v in (*base,*extra))
    assert len(stats)==10 and all(abs(x)<=8192 for x in stats)
    return stats,(total,novel,len(eligible),len(doc_ids))

def summaries(rt,g,extended,digest):
    staged=[]
    for row,storage in zip(g,extended,strict=True):
        cache={}
        clean=rt.xm.clean_document(row['document_text'])
        gd=rt.xx.ground
        src=[gd._norm(m.group(),cache) for m in gd._TOK.finditer(clean)]
        assert len(storage[0])==1
        reply=storage[0][0][0][1]
        staged.append((src,reply))
    all_features=[];details={}
    for pin in PIN:
        pair_runs=[]
        for repeat in range(2):
            b=basis(pin)
            vectors,totals=zip(*(measure(src,reply,b) for src,reply in staged))
            summary=dict(external_pieces=len(b[0]),dimension=b[2].shape[1],public_basis=hashlib.sha256(b[2].tobytes()).hexdigest(),
                         vector_hash=digest(vectors),input_only=True,n=len(vectors),
                         totals=list(map(sum,zip(*totals))),columns=10)
            pair_runs.append((vectors,summary))
            del b
        assert pair_runs[0]==pair_runs[1]
        all_features.append(pair_runs[0][0])
        details[pin[0]]=dict(pair_runs[0][1],twice=True)
    return tuple(zip(*all_features)),details
