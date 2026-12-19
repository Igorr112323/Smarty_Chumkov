"""One pair at a time. No labels or split-specific information enters the encoder."""
from pathlib import Path
import math
import numpy as np
from tools.pivot_prepare import rows,OUT
from spanver.support_windows import _HEADER

def vectors(answer,source,tok,model,torch):
    enc=tok(answer,add_special_tokens=False,return_offsets_mapping=True,verbose=False)
    doc=tok(_HEADER.sub(' ',source),add_special_tokens=False,verbose=False)['input_ids'] or [tok.unk_token_id]
    f=[];h=[];offset=[]
    norm=torch.nn.functional.normalize
    for start in range(0,len(enc['input_ids']),152):
        a=enc['input_ids'][start:start+152]
        length=min(509-len(a),320)
        if len(doc)>length:
            group=set(a)
            positions=sorted(set(range(0,len(doc)-length,32))|{len(doc)-length})
            pos=max(positions,key=lambda i:len(group.intersection(doc[i:i+length])))
            d=doc[pos:pos+length]
        else:d=doc
        m=len(d);b=m+2;e=b+len(a)
        idx=torch.tensor([[tok.cls_token_id]+d+[tok.sep_token_id]+a+[tok.sep_token_id]]).repeat(2,1)
        mask=torch.ones_like(idx);mask[1,1:m+1]=0
        seg=torch.zeros_like(idx);seg[:,b:]=1
        out=model(input_ids=idx,attention_mask=mask,token_type_ids=seg,output_attentions=True,
                  output_hidden_states=True,return_dict=True)
        exact=(idx[0,b:e,None]==idx[0,None,1:m+1])
        data=[exact.any(1).float()[:,None],exact.sum(1).float()[:,None]]
        vec=[]
        for level in [4,8,10,12]:
            v=out.hidden_states[level]
            ans=v[0,b:e];off=v[1,b:e];keys=v[0,1:m+1]
            sim=norm(ans,dim=1)@norm(keys,dim=1).T
            weaker=norm(off,dim=1)@norm(keys,dim=1).T
            best,where=sim.max(1)
            data.append(torch.stack([best,best-weaker.max(1).values,
               sim.mean(1),sim.std(1,unbiased=False),sim.masked_fill(exact,-1).max(1).values,
               (norm(ans,dim=1)*norm(off,dim=1)).sum(1),(ans-off).norm(dim=1)/28,
               where.float()/m],1))
            att=out.attentions[level-1][0,:,b:e,1:m+1].transpose(0,1)
            total=att.sum(2)
            prob=att/total.clamp_min(1e-9)[:,:,None]
            entropy=-(prob*prob.clamp_min(1e-9).log()).sum(2)/math.log(max(2,m))
            oncopy=(prob*exact[:,None,:]).sum(2)
            data.extend([total,entropy,oncopy,prob.max(2).values])
            if level in (8,12):
                vec.extend([v[0,0],v[0,0]-v[1,0],ans.mean(0),(ans-off).mean(0)])
        vec.append(out.logits.flatten())
        f.append(torch.cat(data,1).numpy())
        h.append(torch.cat(vec).numpy())
        offset.extend(enc['offset_mapping'][start:start+len(a)])
        del out
    assert len(f) and all(0<=l<r<=len(answer) for l,r in offset)
    return np.asarray(offset,dtype=np.int32),np.vstack(f),np.average(h,axis=0,weights=list(map(len,f)))

def main():
    import torch
    from transformers import BertForSequenceClassification,BertTokenizerFast
    torch.set_num_threads(2)
    path=OUT/'nli-half'
    model=BertForSequenceClassification.from_pretrained(path,use_safetensors=True,local_files_only=True,
                                                    attn_implementation='eager').eval()
    assert model.config.id2label[0]=='entailment' and model.config.num_hidden_layers==12
    tok=BertTokenizerFast.from_pretrained(path,local_files_only=True)
    ds=rows()
    assert len(ds)==701
    items=[]
    with torch.inference_mode():
        for i,r in enumerate(ds):
            items.append(vectors(r['model_output'],r['document_text'],tok,model,torch))
            if i%50==0:print(i,flush=True)
    lr,x,d=zip(*items)
    arrays=dict(lr=np.vstack(lr),x=np.vstack(x).astype('f2'),d=np.stack(d).astype('f2'),size=np.asarray(list(map(len,x))))
    assert all(np.isfinite(a).all() for a in arrays.values())
    assert sum(a.nbytes for a in arrays.values())<40*1024*1024
    np.savez_compressed(OUT/'32-probe.npz',**arrays)
    print(arrays['x'].shape,arrays['d'].shape,flush=True)
if __name__=='__main__':main()
