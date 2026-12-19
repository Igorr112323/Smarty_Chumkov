"""Read the representation of the retrieved source and the candidate from a frozen encoder."""
import numpy as np
from .prec_evidence import Bilingual,tasks

class Latent(Bilingual):
    def embed(self,pairs):
        if not pairs:
            return []
        torch=self.torch
        out={}
        order=sorted(dict.fromkeys(pairs),key=lambda v:len(v[0])+len(v[1]))
        with torch.inference_mode():
            for j in range(0,len(order),20):
                todo=order[j:j+20]
                tok=self.tok(todo,padding=True,truncation=True,max_length=240,return_tensors='pt')
                rep=self.model.bert(**tok,output_hidden_states=True)
                flags=tok['token_type_ids']
                def mean(hidden,which):
                    mask=((flags==which)&tok['attention_mask'].bool()).unsqueeze(-1)
                    return (hidden*mask).sum(1)/mask.sum(1).clamp(min=1)
                h=rep.last_hidden_state
                ans=mean(h,1)
                delta=ans-mean(h,0)
                vec=torch.cat((h[:,0],ans,delta,rep.hidden_states[-2][:,0]),1)
                out.update(zip(todo,vec.numpy().astype(np.float16)))
        return [out[p] for p in pairs]

    def __call__(self,a,d):
        return self.embed(list(tasks(a,d))[1::3])
