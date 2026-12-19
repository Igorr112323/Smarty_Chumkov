"""Frozen local representations of a claim, source evidence and their joint reading."""
import numpy as np
from .claim_inference import tasks
from .support_windows import _HEADER

def embed(b,source,claim):
    tok,torch=b['tokenizer'],b['torch']
    enc=tok([source,claim,source],text_pair=['','',claim],truncation=True,padding=True,max_length=384,return_tensors='pt')
    with torch.inference_mode():
        hidden=b['model'](**enc,output_hidden_states=True).hidden_states
        last=hidden[-1]
        pooled=last[:,0,:]
        norm=torch.nn.functional.normalize
        doc,ans,both=norm(pooled)
        signals=[]
        for level in (1,-1):
            h=norm(hidden[level],dim=-1)
            def real(j):
                return h[j,1:max(2,int(enc['attention_mask'][j].sum())-2)]
            d=real(0)
            a=real(1)
            u,v=a@d.T,d@a.T
            mutual=(v.argmax(1)[u.argmax(1)]==torch.arange(len(u))).float().mean()
            signals.extend([h[0,0]@h[1,0],h[0,0]@h[2,0],h[1,0]@h[2,0],mutual,
                             norm(d.mean(0),dim=0)@norm(a.mean(0),dim=0)])
            for mat in (u,v):
                top=mat.max(1).values
                signals.extend([top.mean(),top.std(unbiased=False),top.min(),top.max(),(top<.55).float().mean()])
        return np.concatenate([ans.numpy(),doc.numpy(),both.numpy(),np.abs((ans-doc).numpy()),
                               np.asarray([float(s) for s in signals])]).astype('float32')

def vectors(b,a,d):
    clean=_HEADER.sub('',d).strip()
    for l,r,source,claim in tasks(a,d):
        yield (l,r),embed(b,clean if len(clean)<1100 else source,claim)
