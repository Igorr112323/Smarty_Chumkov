"""Local Russian three-way entailment for retrieved evidence and individual claims."""
import re
from collections import Counter
from math import log
from .support_windows import content, words, _HEADER

CLAIM = re.compile(r'.+?(?:[.!?;](?=\s|$)|\n|$)')
def claims(answer):
    out = []
    for m in CLAIM.finditer(answer):
        s = m.group().strip()
        if s:
            l = m.start()+m.group().find(s)
            out.append((l,l+len(s)-1,s))
    return out

def tasks(a,d):
    """Rank source sentences by rare terms in the claim, never by reference spans."""
    sentences = [s for _,_,s in claims(_HEADER.sub('\n',d)) if len(s)>4]
    bags = [set(content(words(s))) for s in sentences]
    df = Counter(w for bag in bags for w in bag)
    parts = claims(a)
    spans = [(0,len(a)-1,a)]
    if len(parts)>1:
        spans.extend(x for x in parts if len(x[2])>=10)
    for start,end,s in spans:
        bag = set(content(words(s)))
        weights = {w:1+log((len(bags)+1)/(df[w]+1)) for w in bag}
        def score(j):
            hit = sorted(bag & bags[j])
            return sum(weights[w] for w in hit)/(1+.012*len(bags[j]))
        best = sorted(range(len(sentences)),key=score,reverse=True)
        selected = best[:(4 if len(s)>290 else 2)]
        premise = ' '.join(sentences[j] for j in selected)
        yield start,end,premise,s

class NLI:
    def __init__(self,model_dir,threads=2):
        import torch
        from transformers import BertTokenizerFast, BertForSequenceClassification
        torch.set_num_threads(threads)
        self.torch = torch
        self.tok = BertTokenizerFast.from_pretrained(model_dir,local_files_only=True)
        model = BertForSequenceClassification.from_pretrained(model_dir,use_safetensors=True,local_files_only=True).eval()
        if model.config.id2label!={0:'entailment',1:'contradiction',2:'neutral'}:
            raise ValueError('unsupported labels')
        self.engine = torch.backends.quantized.engine
        if self.engine in ('x86','fbgemm','onednn'):
            torch.ao.quantization.quantize_dynamic(model,{torch.nn.Linear},dtype=torch.qint8,inplace=True)
        self.model = model

    def encode(self,premise,hypothesis):
        return self.tok(premise,hypothesis,max_length=384,truncation=True,
                        return_attention_mask=True,return_token_type_ids=True)

    def batch(self,encoded):
        with self.torch.inference_mode():
            x = self.tok.pad(encoded,padding=True,return_tensors='pt',verbose=False)
            logits = self.model(**x).logits
            return logits.softmax(-1).tolist()

    def predict(self,a,d):
        return [(l,r,*self.batch([self.encode(p,h)])[0]) for l,r,p,h in tasks(a,d)]
