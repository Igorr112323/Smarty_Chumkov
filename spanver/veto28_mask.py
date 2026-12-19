"""Offline masked-word reconstruction, comparing the same tokens with and without context."""
from pathlib import Path
import re,hashlib
import numpy as np
from .support_windows import _HEADER

class Masked:
    def __init__(self,root='models/rubert-tiny2'):
        import torch
        from transformers import BertConfig,BertForPreTraining,BertTokenizerFast
        self.torch=torch
        torch.set_num_threads(2)
        root=Path(root)
        self.tok=BertTokenizerFast.from_pretrained(root,local_files_only=True)
        self.model=BertForPreTraining(BertConfig.from_json_file(str(root/'config.json')))
        f=root/'pytorch_model.bin'
        with f.open('rb') as opened:
            if hashlib.file_digest(opened,'sha256').hexdigest()!='137fa2b1d944dae19c74456dfe8fac2f780d9acf34e037f5d1e37acba1157768':
                raise ValueError('Unexpected local checkpoint')
        w=torch.load(f,map_location='cpu',weights_only=True)
        problems=self.model.load_state_dict(w,strict=False)
        if problems.missing_keys or set(problems.unexpected_keys)-{'bert.embeddings.position_ids','bert.embeddings.token_type_ids'}:
            raise RuntimeError(problems)
        self.model.eval()

    def one(self,a,d):
        torch=self.torch;tok=self.tok
        enc=tok(a,add_special_tokens=False,return_offsets_mapping=True,truncation=False,verbose=False)
        ids=enc['input_ids'];off=enc['offset_mapping'];word=enc.word_ids()
        doc=tok(_HEADER.sub(' ',d),add_special_tokens=False,truncation=False,verbose=False)['input_ids']
        if not ids:return np.zeros(12*9)
        records=[]
        for i in range(0,len(ids),144):
            body=ids[i:i+144];n=len(body);terms=set(body)
            begin=max(range(0,max(1,len(doc)-215),72),key=lambda j:len(set(doc[j:j+288])&terms))
            src=doc[begin:begin+288] or [tok.unk_token_id]
            seq=[tok.cls_token_id]+src+[tok.sep_token_id]+body+[tok.sep_token_id]
            start=len(src)+2
            groups=torch.tensor([k%4 for k in word[i:i+n]])
            x=torch.tensor(seq).repeat(4,1)
            x[groups,start+torch.arange(n)]=tok.mask_token_id
            x=x.repeat(2,1)
            mask=torch.ones_like(x);mask[4:,1:start-1]=0
            seg=torch.zeros_like(x);seg[:,start:]=1
            with torch.inference_mode():
                y=self.model.bert(input_ids=x,attention_mask=mask,token_type_ids=seg).last_hidden_state
                v=y[torch.cat([groups,groups+4]),start+torch.arange(n).repeat(2)]
                # Compete against document and answer vocabulary plus a fixed background.
                # These are relative scores, not full-vocabulary perplexities.
                vocab=sorted(set(src+body+list(range(128,min(24000,self.model.config.vocab_size),37))))
                decoder=self.model.cls.predictions
                z=decoder.transform(v)
                logits=z@decoder.decoder.weight[vocab].T+decoder.bias[vocab]
                logp=torch.log_softmax(logits,dim=1)
                index={q:j for j,q in enumerate(vocab)}
                right=logp[torch.arange(2*n),torch.tensor([index[q] for q in body]*2)]
                margin=right-logp.amax(1)
                entropy=-(logp.exp()*logp).sum(1)
                freq=torch.tensor([src.count(w) for w in body])
                delta=right[:n]-right[n:]
                F=torch.stack([right[:n],right[n:],delta,margin[:n],margin[n:],entropy[:n],
                    entropy[n:],entropy[n:]-entropy[:n],(delta<-.25).float(),(delta>.5).float(),
                    (margin[:n]==0).float(),(freq==0).float()],1)
                records.append(F.numpy())
        M=np.vstack(records).astype(float)
        keep=np.array([bool(re.search(r'\w',a[l:h])) for l,h in off])
        if keep.any():M=M[keep]
        size=min(7,len(M))
        c=np.vstack([np.zeros((1,M.shape[1])),np.cumsum(M,axis=0)])
        W=(c[size:]-c[:-size])/size
        return np.concatenate([M.mean(0),M.std(0),*np.quantile(M,[.1,.5,.9],axis=0),
            W.min(0),W.max(0),W[0],W[-1]])
