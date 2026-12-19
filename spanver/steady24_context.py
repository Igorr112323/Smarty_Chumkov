"""Compare answer representations at exactly the same positions with and without source keys."""
import re
import numpy as np
from .prec_evidence import Bilingual
from .support_windows import _HEADER
class Contrast(Bilingual):
    def chunks(self,a,d):
        tok=self.tok
        enc=tok(a,add_special_tokens=False,return_offsets_mapping=True,truncation=False,verbose=False)
        answer=enc['input_ids']
        doc=tok(_HEADER.sub(' ',d),add_special_tokens=False,truncation=False,verbose=False)['input_ids']
        offsets=enc['offset_mapping']
        # No target offsets or gold spans enter the retrieval step.
        for begin in range(0,len(answer),160):
            part=answer[begin:begin+160]
            terms=set(part)
            take=509-len(part)
            k=max(range(0,max(1,len(doc)-take+1),64),key=lambda i:len(terms.intersection(doc[i:i+take])))
            src=doc[k:k+take] or [tok.unk_token_id]
            ids=[tok.cls_token_id]+src+[tok.sep_token_id]+part+[tok.sep_token_id]
            yield ids,len(src),offsets[begin:begin+160]
    def encode(self,batch):
        torch=self.torch
        output=[[] for _ in batch]
        tasks=sorted([(i,*piece) for i,(a,d) in enumerate(batch) for piece in self.chunks(a,d)],key=lambda t:len(t[1]))
        def norm(x):return torch.nn.functional.normalize(x,dim=-1)
        with torch.inference_mode():
            for pos in range(0,len(tasks),5):
                b=tasks[pos:pos+5];n=len(b);length=max(len(ids) for _,ids,_,_ in b)
                ids=torch.zeros((n,length),dtype=torch.long);seg=ids.clone();pad=ids.clone()
                for j,(_,seq,m,off) in enumerate(b):
                    ids[j,:len(seq)]=torch.tensor(seq);seg[j,m+2:len(seq)]=1;pad[j,:len(seq)]=1
                ablate=pad.clone()
                for j,(_,seq,m,off) in enumerate(b):ablate[j,1:m+1]=0
                r=self.model(input_ids=ids.repeat(2,1),token_type_ids=seg.repeat(2,1),
                    attention_mask=torch.cat((pad,ablate)),output_hidden_states=True)
                logit=r.logits[:,1]-r.logits[:,0]
                for j,(case,seq,m,off) in enumerate(b):
                    a0=m+2;h=a0+len(off);cols=[];dense=[]
                    exact=(ids[j,a0:h,None]==ids[j,None,1:m+1])
                    cols.extend([exact.sum(1).float(),exact.any(1).float()])
                    for layer in [1,2,3]:
                        y=r.hidden_states[layer]
                        v=norm(y[j,a0:h]);u=norm(y[j+n,a0:h]);d=norm(y[j,1:m+1])
                        w=v@d.T;w0=u@d.T
                        best,ix=w.max(dim=1)
                        top=w.topk(min(m,3),dim=1).values
                        l=torch.arange(len(off));jump=ix-l
                        corr=(jump[:,None]-jump[None,:]).abs()<=2
                        near=(l[:,None]-l[None,:]).abs()<=4
                        nb=(corr&near).sum(1)/near.sum(1)
                        diff=y[j,a0:h]-y[j+n,a0:h]
                        cols.extend([best,best-top[:,-1],best-w0.max(dim=1).values,w.mean(1),w.std(1,unbiased=False),
                          (v*u).sum(1),diff.square().mean(1).sqrt(),norm(diff)@norm(d.mean(0)),nb,
                          ix.float()/m,w.masked_fill(exact,-1.).max(1).values])
                        if layer>1:
                            dense.extend([y[j,0],y[j,0]-y[j+n,0],y[j,a0:h].mean(0),diff.mean(0)])
                    f=torch.stack(cols,1)
                    stats=torch.stack((logit[j],logit[j+n],logit[j]-logit[j+n]))
                    output[case].append((np.asarray(off,dtype=np.int32),f.numpy(),torch.cat(dense+[stats]).numpy()))
        records=[]
        for pieces in output:
            if not pieces:
                records.append((np.array([[0,1]]),np.zeros((1,35)),np.zeros(2499)))
                continue
            lr,f,z=zip(*pieces)
            records.append((np.vstack(lr),np.vstack(f).astype('f2').astype(float),
                         np.average(z,axis=0,weights=list(map(len,f))).astype('f2').astype(float)))
        return records
