"""Multilayer evidence alignment, using the same local entailment encoder.

The pinned graph is left numerically intact. Three additional output entries
expose hidden states already computed by the encoder. The original classifier
logits remain the first result. No weights are fitted here.
"""
from __future__ import annotations
import hashlib,re
import numpy as np
from .native38 import Native,SIZE
from .fact38 import plain,_CITE

LAYERS=(4,8,11)
NATIVE='95743d9dedaa6e26190b7c2ca67b7edc2fbfe07618e83b4d1788b03fe478d1cc'

def var(n):
    assert n>=0
    result=bytearray()
    while n>127:
        result.append(128|(n&127));n>>=7
    result.append(n)
    return bytes(result)

def blob(index,value):
    return var(8*index+2)+var(len(value))+value

def output(layer):
    name=f'/deberta/encoder/layer.{layer}/output/LayerNorm/Add_1_output_0'.encode()
    # ValueInfoProto -> TypeProto -> Tensor -> TensorShapeProto.
    dim=blob(1,blob(2,b'batch_size'))+blob(1,blob(2,b'sequence_length'))+blob(1,b'\x08'+var(768))
    tensor=b'\x08\x01'+blob(2,dim)
    return blob(12,blob(1,name)+blob(2,blob(1,tensor)))

def enhanced(graph):
    if len(graph)!=SIZE or hashlib.sha256(graph).hexdigest()!=NATIVE:raise ValueError('base graph')
    # byte span of GraphProto on exactly the hash-checked revision.
    start=24;size=1116115036
    assert graph[18:24]==b'\x3a'+var(size)
    extra=b''.join(map(output,LAYERS))
    assert all(f'/deberta/encoder/layer.{n}/output/LayerNorm/Add_1_output_0'.encode() in graph for n in LAYERS)
    assert start+size<=len(graph)
    raw=memoryview(graph)
    return b''.join([raw[:19],var(size+len(extra)),raw[start:start+size],extra,raw[start+size:]])

def normalize(v):
    return v/np.maximum(1.e-6,np.sqrt(np.sum(v*v,axis=-1,keepdims=True)))

def statistics(m):
    if not len(m):return [0.]*7
    z=np.sort(m)
    a=z[:max(1,len(z)//4)]
    n=min(4,len(m))
    win=np.convolve(m,np.full(n,1./n),mode='valid')
    return [m.mean(),m.std(),m.min(),z[len(z)//2],a.mean(),win.min(),win.max()]

def comparison(activations,premise,hypothesis,valid,trace=None):
    f=[];vectors=[]
    if len(premise)==0 or len(hypothesis)==0:
        return np.zeros(3*2*7*5+3,dtype='f4'),np.zeros((3,768),dtype='i1')
    exact=np.equal.outer(hypothesis,premise)
    same=exact.any(1)
    novel=valid&~same
    f.extend([np.mean(valid),np.mean(same),np.mean(novel)])
    labels=np.arange(len(hypothesis))
    local_trace=[same.astype(float)]
    for layer,state in zip(LAYERS,activations,strict=True):
        v=state[0].astype('f4')
        left=v[1:1+len(premise)]
        right=v[-1-len(hypothesis):-1]
        if layer==8:vectors.append(right.mean(0)-left.mean(0))
        if layer in (8,11):vectors.append(v[0])
        mean=(left.sum(0)+right.sum(0))/(len(left)+len(right))
        for a,b in ((left,right),(left-mean,right-mean)):
            # Token-token cosine similarities, max support and mutuality.
            score=normalize(b)@normalize(a).T
            nearest=np.argmax(score,axis=1)
            best=score[labels,nearest]
            second=np.max(np.where(exact,-1.,score),axis=1)
            local=np.zeros_like(best)
            if len(local)>1:
                local[1:]=(np.diff(nearest)==1)
                local[:-1]=np.maximum(local[:-1],local[1:])
            reverse=score.argmax(0)
            mutual=(reverse[nearest]==labels)*1.
            if trace is not None:local_trace.extend([best,best-second,mutual*.7+local*.3])
            for values in (best[valid],best[novel],second[valid],best,mutual*.7+local*.3):
                f.extend(statistics(values))
    if trace is not None:
        trace.append(np.stack(local_trace,axis=1)[valid].astype('f4'))
    # Independent int8 compression of an activation, never of a training set.
    vectors=np.asarray(vectors)
    denom=np.maximum(np.sqrt(np.mean(vectors**2,axis=1,keepdims=True)),1.e-6)
    vectors=np.clip(np.rint(vectors*(24./denom)),-127,127).astype('i1')
    return np.array(f,dtype='f4'),vectors

class Alignment(Native):
    def evidence(self,p,h,limit=224,spans=None):
        # Use exactly the same truncation and input sequence as Native.
        context=self.tok.encode(p,add_special_tokens=False)
        claim=self.tok.encode(h,add_special_tokens=False)
        pi=context.ids;hi=claim.ids
        take=np.arange(len(hi),dtype='i4')
        maxh=limit-3-min(len(pi),int(.48*limit))
        if len(hi)>maxh:take=np.r_[take[:(maxh+1)//2],take[-(maxh//2):]]
        hi=[hi[k]for k in take]
        pi=pi[:limit-3-len(hi)]
        query=[self.bos]+pi+[self.sep]+hi+[self.sep]
        positions=claim.offsets
        valid=np.array([any(c.isalnum()for c in h[s:t])for s,t in (positions[k]for k in take)],dtype=bool)
        x=np.array([query],np.int64)
        outputs=self.net.run(None,{'input_ids':x,'attention_mask':np.ones_like(x)})
        self.calls+=1
        scores=[round(float(y),6)for y in outputs[0][0]]
        trace=[] if spans is not None else None
        features,dense=comparison(outputs[1:],pi,hi,valid,trace)
        if trace:
            offsets=np.array([positions[k]for k in take[valid]],dtype="i4").reshape(-1,2)
            spans.append((offsets,trace[0]))
        return scores,features,dense

    def features(self,a,source,limit=224,details=None):
        log=[];matches=[];dense=[]
        for l,r,p,h in source.tasks(a,'top'):
            trace=[] if details is not None else None
            scores,q,v=self.evidence(p,h,limit,trace)
            if trace:
                offsets,values=trace[0]
                original=a[l:r]
                masked=_CITE.sub(lambda q:" "*len(q[0]),original)
                # Reconstruct plain() character coordinates without a fuzzy search.
                if plain(original)!=h:raise ValueError('input normalization')
                positions=[m.start()+l for m in re.finditer(r'\S|(?<=\S)\s(?=\s*\S)',masked)]
                if len(positions)!=len(h):raise ValueError('offset map')
                if len(positions)and len(offsets):
                    mapped=np.array(positions,dtype='i4')
                    low=mapped[np.clip(offsets[:,0],0,len(positions)-1)]
                    high=mapped[np.clip(offsets[:,1]-1,0,len(positions)-1)]
                    details.append((l,r,low,high,values))
            if details is not None and len(details)==len(log):
                empty=np.array([],dtype='i4')
                details.append((l,r,empty,empty,np.zeros((0,19),'f4')))
            log.append([l,r,*scores])
            matches.append(q)
            dense.append(v)
        return log,np.stack(matches),np.stack(dense)

def expand(log,a,v,mat):
    # The encoder runs the entire answer once. If it contains just one unit
    # that same vector also represents the unit. No cross-answer grouping.
    index={(l,h-1):j for j,(l,h,*_)in enumerate(log)}
    ids=[index[tuple(pos)]for pos in np.concatenate([mat['F'],mat['B']])]
    return a[ids],v[ids]


def regional(details,bounds):
    """Support of subword pieces intersecting each proposed closed interval."""
    local=details[1:] if len(details)>1 else details
    if not local:return np.zeros((len(bounds),19*5+1),dtype='<f2')
    left,right,values=[np.concatenate(x)for x in zip(*(r[2:]for r in local))]
    out=[]
    for lo,hi in bounds:
        selected=(left<=hi)&(right>=lo)
        if not selected.any():
            out.append(np.zeros(19*5+1))
            continue
        a=values[selected];prior=values[~selected]
        mean=a.mean(0)
        diff=mean-(prior.mean(0)if len(prior)else mean)
        q=np.sort(a,axis=0)
        tail=q[:max(1,len(a)//4)].mean(0)
        out.append(np.concatenate([[1.],mean,tail,q[0],q[-1],diff]))
    return np.asarray(out,dtype='<f2')
