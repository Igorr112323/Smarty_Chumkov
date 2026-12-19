"""Independent bilingual entailment measurements conditional on retrieved source units."""
from pathlib import Path
import hashlib
from .claim_inference import claims
from .support_windows import _HEADER
from .prec_context import WORD,roots
from .protocol_candidates import candidate_spans

def tasks(answer,document):
    parts=[x[2] for x in claims(_HEADER.sub(' ',document)) if len(x[2])>=10] or [document]
    key=lambda t:set(roots(WORD.findall(t.lower().replace('ё','е'))))
    bags=list(map(key,parts))
    for l,h,s in candidate_spans(answer):
        target=key(s)
        def score(i):
            return len(target&bags[i])/(1.+.016*len(bags[i]))
        ids=sorted(range(len(parts)),key=score,reverse=True)
        # Compare the best individual premise with a wider window and a weakly related control.
        for reference in (parts[ids[0]],' '.join(parts[i] for i in sorted(ids[:3])),parts[ids[-1]] if len(ids)>1 else ''):
            yield reference,s

class Bilingual:
    def __init__(self,path='out/nli20'):
        from transformers import BertForSequenceClassification,BertTokenizerFast
        import torch
        torch.set_num_threads(2)
        self.torch=torch
        with (Path(path)/'model.safetensors').open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!='bf08cca45624a7df05977fd8b910f3e6a07a99409ac1bdb6ed3183452c12b31a':
                raise ValueError('unexpected NLI revision')
        self.tok=BertTokenizerFast.from_pretrained(path,local_files_only=True)
        self.model=BertForSequenceClassification.from_pretrained(path,use_safetensors=True,local_files_only=True).eval()
        assert self.model.config.id2label[1]=='entailment'
    def batch(self,examples):
        if not examples:
            return []
        pairs=list(dict.fromkeys(examples))
        order=sorted(range(len(pairs)),key=lambda i:len(pairs[i][0])+len(pairs[i][1]))
        out={}
        with self.torch.inference_mode():
            for j in range(0,len(order),22):
                todo=[pairs[t] for t in order[j:j+22]]
                tokens=self.tok(todo,padding=True,truncation=True,max_length=320,return_tensors='pt')
                probs=self.model(**tokens).logits.softmax(-1)[:,1].tolist()
                out.update(zip(todo,probs))
        return [out[t] for t in examples]
    def __call__(self,a,d):
        result=self.batch(list(tasks(a,d)))
        return [result[j:j+3] for j in range(0,len(result),3)]
