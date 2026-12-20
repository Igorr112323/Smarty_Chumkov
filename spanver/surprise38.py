"""Within-request masked-language evidence from a small frozen Russian model.

The trained model files are read as numeric arrays from a pinned archive.
No unpickling, Python execution, network, label, or feature table is involved.
The negative vocabulary is fixed and answers from different calls never mix.
"""
from __future__ import annotations
import math,re,zipfile
from pathlib import Path
import numpy as np
from .fact38 import Source,checksum,plain
from .levels38 import intervals

ASSETS={'rubert.w':'137fa2b1d944dae19c74456dfe8fac2f780d9acf34e037f5d1e37acba1157768',
        'rubert.tok':'45cc9f974145661db6bc020795839d1dc371adc19a9c78b910393209b4fe5efc'}
V,H,L,HEADS=83828,312,3,12
STEPS=3
MARKS=('lift','decline','logit_gain','familiarity','surprise','novel','certain','lost','supported','unexpected','conflict')
SUMMARY=('average','std','max','min','high','fraction')
COLUMNS=[f'mask_{level}_{name}'for name in MARKS for level in SUMMARY]+['mask_cosine','mask_start','mask_selection','mask_content','mask_count']
POOL=[f'mask_{a}_{key}'for key in ('lift','decline','surprise','supported','conflict') for a in ('above','best','spread')]

def normalized(h):
    return h/np.maximum(np.linalg.norm(h,axis=-1,keepdims=True),1.e-7)

def gelu(x):
    # Standard tanh approximation. This is a feature extractor, not a
    # claim of bit-equivalence with the original training implementation.
    return .5*x*(1+np.tanh(.79788456*x*(1+.044715*x*x)))

class Russian:
    def __init__(self,directory,development=False):
        from tokenizers import Tokenizer
        root=Path(directory)
        weights,tok=(('pytorch_model.bin','tokenizer.json') if development else tuple(ASSETS))
        if checksum(root/weights)!=ASSETS['rubert.w'] or checksum(root/tok)!=ASSETS['rubert.tok']:
            raise ValueError('unsupported Russian encoder')
        self.tokenizer=Tokenizer.from_file(str(root/tok))
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        self.count=0
        with zipfile.ZipFile(root/weights)as z:
            def read(idx,shape):
                raw=z.read('archive/data/'+str(idx))
                return np.frombuffer(raw,dtype='<f4').reshape(shape)
            W={1:read(1,(V,H)),2:read(2,(2048,H)),3:read(3,(2,H)),4:read(4,H),5:read(5,H)}
            for k in range(L):
                base=6+16*k
                shapes=[(H,H),H]*4+[H,H,(600,H),600,(H,600),H,H,H]
                for j,t in enumerate(shapes):W[base+j]=read(base+j,t)
            W.update({56:read(56,V),57:read(57,(H,H)),58:read(58,H),59:read(59,H),60:read(60,H)})
        self.w=W
        self.qkv=[(np.concatenate([W[b],W[b+2],W[b+4]]),np.concatenate([W[b+1],W[b+3],W[b+5]]))for b in (6,22,38)]
        # Static comparison pool, augmented with tokens from the current
        # document. These scores are log odds relative to that pool.
        self.reference=np.unique(np.r_[np.arange(106,3090,11),np.arange(3112,V,97)])
    def norm(self,x,i):
        z=x-x.mean(axis=-1,keepdims=True)
        return z/np.sqrt((z*z).mean(axis=-1,keepdims=True)+1.e-12)*self.w[i]+self.w[i+1]
    def affine(self,x,idx):
        return x@self.w[idx].T+self.w[idx+1]
    def encode(self,ids,group):
        batch,n=ids.shape
        self.count+=batch
        x=self.norm(self.w[1][ids]+self.w[2][:n]+self.w[3][group],4)
        for k,(layer,bias)in enumerate(self.qkv):
            b=6+16*k
            q,key,v=(x@layer.T+bias).reshape(batch,n,3,HEADS,H//HEADS).transpose(2,0,3,1,4)
            dots=(q@key.swapaxes(-1,-2))*(1./math.sqrt(H//HEADS))
            p=np.exp(dots-dots.max(axis=-1,keepdims=True))
            p/=p.sum(axis=-1,keepdims=True)
            y=(p@v).transpose(0,2,1,3).reshape(batch,n,H)
            a=self.norm(x+self.affine(y,b+6),b+8)
            x=self.norm(a+self.affine(gelu(self.affine(a,b+10)),b+12),b+14)
        return x
    def masked(self,tokens,words,evidence):
        p=len(evidence)
        offset=p+2 if p else 1
        n=len(tokens)
        a=np.tile([2]+(evidence+[3]if p else [])+tokens+[3],(STEPS,1))
        group=np.zeros(a.shape[1],dtype='i4')
        if p:group[offset:]=1
        i=np.asarray(words)%STEPS
        j=np.arange(n)+offset
        a[i,j]=4
        y=self.encode(a,group)
        z=y[i,j]
        pooled=y[:,0].mean(0)
        return self.norm(gelu(self.affine(z,57)),59),pooled
    def readings(self,answer,source):
        t=self.tokenizer.encode(answer,add_special_tokens=False)
        targets=t.ids[:84]
        n=len(targets)
        if n==0:return np.zeros(len(COLUMNS),dtype='f4')
        groups=t.word_ids[:n]
        groups=[j if k is None else k for j,k in enumerate(groups)]
        query,rank,pick=source.retrieve(answer)
        evidence=' '.join(source.passages[k].text for k in pick[:2])
        proof=self.tokenizer.encode(evidence,add_special_tokens=False).ids[:92]
        if not proof:proof=[1]
        pool=np.unique(np.r_[self.reference,targets,proof])
        z,q=self.masked(targets,groups,[])
        y,d=self.masked(targets,groups,proof)
        x=np.concatenate([z,y])
        logits=x@self.w[1][pool].T+self.w[56][pool]
        correct=logits[np.arange(2*n),np.searchsorted(pool,np.tile(targets,2))]
        u,v=correct.reshape(2,n)
        best=logits.max(axis=1)
        price=best+np.log(np.exp(logits-best[:,None]).sum(axis=1))-correct
        before,after=price.reshape(2,n)
        overlap=np.isin(targets,proof)
        gain=before-after
        iscontent=np.array([bool(re.search(r'[\dA-Za-zА-Яа-яЁё]',s))and len(s.strip('#'))>=2 for s in t.tokens[:n]])
        if not iscontent.any():iscontent[:]=True
        indices=np.where(iscontent)[0]
        lift=np.tanh(np.maximum(0.,gain)/4.)
        decline=np.tanh(np.maximum(0.,-gain)/3.)
        pressure=np.tanh(after/8.)
        novel=(~overlap).astype('f4')
        certainty=np.exp(-after*.4)
        features=np.column_stack((lift,decline,np.tanh((v-u)/6.),np.exp(-before*.4),pressure,
            novel,certainty,novel*decline,overlap*lift,novel*pressure,
            np.maximum(0,pressure-lift)*(.5+.5*novel)))
        b=features[indices]
        top=max(1,int(math.ceil(len(b)*.20)))
        grouped=np.stack([b.mean(0),b.std(0),b.max(0),b.min(0),
            np.sort(b,axis=0)[-top:].mean(0),(b>.5).mean(0)],axis=1)
        other=[normalized(q)@normalized(d),normalized(y[0])@normalized(z[0]),
            float(overlap.mean()),float(iscontent.mean()),math.log1p(len(indices))]
        result=np.r_[grouped.ravel(),other].astype('f4')
        if not np.isfinite(result).all():raise ValueError('invalid readings')
        return result

    def rows(self,a,src):
        full,parts=intervals(a)
        return np.array([self.readings(plain(a[i:j]),src) for i,j in parts])

def extend(m,data):
    from .grounds38 import within
    d=data.astype('f8')
    i=m['I']
    assert d.shape==(len(i),len(COLUMNS))
    ix=[COLUMNS.index('mask_average_'+name)for name in ('lift','decline','surprise','supported','conflict')]
    pieces=[]
    for j in ix:
        v=d[:,j]
        hi=within(v,i)
        lo=within(v,i,'min')
        mean=within(v,i,'mean')
        pieces.extend([v-mean[i],v-hi[i],hi[i]-lo[i]])
    z=np.column_stack([d,*pieces])
    pooled=[np.column_stack([within(v,i,mode)for v in d.T])for mode in ['mean','min','max']]
    extra=[mode+'_'+n for mode in ['mean','min','max']for n in COLUMNS]
    return {**m,'U':np.column_stack([m['U'],z.astype('f4')]),'unit_names':np.array(list(m['unit_names'])+COLUMNS+POOL),
        'X':np.column_stack([m['X'],*pooled]).astype('f4'),'names':np.array(list(m['names'])+extra)}
