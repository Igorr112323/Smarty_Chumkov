"""Retrieve local evidence for propositions. Inputs are only two texts.
Offsets always point into the unmodified answer. No cross-request text cache.
"""
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re

from .module import STOPWORDS
from .russian_stem import russian_stem

_HEADER = re.compile(r"(?m)^[ \t]*#{2,}\s*[^\n]{0,100}\n")
_CITE = re.compile(r"\[\s*\d+(?:(?:[,;–\-])\s*\d+)*\s*\]")
_SPACE = re.compile(r"\s+")
_WORD = re.compile(r"\d+(?:[.,]\d+)?|[^\W\d_]+", re.UNICODE)
_STOP = STOPWORDS | frozenset("также который которая которые которого эту всех самого согласно например будет собой этом это могут может более когда чем для этом его него него ними него всех она много после своей такой одну через которых если другие таких такие свои между них поэтому этого одну тогда таким каждый раз просто почти есть можно важно этом могут было будет только этим является являются были иногда часто обычно такие тот том хотя например образом включая".split())
_SPLIT = re.compile(r"""(?P<end>[.?!…]+[»”"')\]]*|;)(?=\s|$)|(?P<newline>[\r\n]+)""")
_ABBR = re.compile(r"(?:\b(?:т|е|д|п|им|проф|ул|д-р|рис|просп|кв|табл|руб|гг|англ|ред|ок|см|др|акад|обл|мин|ср|тех|млн|тыс|доц)|\b[а-яёa-z])\.$", re.I)
_SPLIT_LONG = re.compile(r"[,;:]\s+|\s+(?:однако|хотя|причём|который|которые|включая|при этом)\s+",re.I)


def plain(s):
    return _SPACE.sub(" ", _CITE.sub(" ", s)).strip()


def trim(s, i, j):
    while i < j and s[i].isspace():
        i += 1
    while i < j and s[j-1].isspace():
        j -= 1
    return i,j


def segments(text):
    """Return half-open offsets, preserving Russian abbreviations and decimals."""
    left = 0
    for m in _SPLIT.finditer(text):
        if m['end'] == '.' and m.end()<len(text):
            last = text[max(left,m.end()-16):m.end()]
            if _ABBR.search(last) or re.fullmatch(r"\s*\d{1,2}\.",text[left:m.end()]):
                continue
        end = m.start() if m["newline"] else m.end()
        i,j = trim(text,left,end)
        if j > i:
            yield i,j
        left=m.end()
    i,j = trim(text,left,len(text))
    if j>i:
        yield i,j


def split_passages(d):
    for a,b in segments(d):
        while b-a > 460:
            chunk=d[a:a+450]
            options = [m.start()+1 for m in _SPLIT_LONG.finditer(chunk) if m.start()>=180]
            stop = max(options,default=chunk.rfind(" "))
            if stop<180:
                stop=440
            yield d[a:a+stop].strip()
            a+=stop
        if b>a:
            yield d[a:b].strip()


def stem(w):
    w=w.lower().replace("ё","е").replace(",",".")
    return russian_stem(w) if len(w)>3 else w


def tokens(text):
    return [m[0] for m in _WORD.finditer(text)]


class Bag:
    def __init__(self,text,cache):
        self.text = text
        self.words = tokens(text)
        self.terms=[]
        self.keys=[]
        self.names=set()
        self.nums=set()
        for i,w in enumerate(self.words):
            low=w.casefold().replace("ё","е")
            if not low[0].isdigit() and (low in _STOP or len(w)<2):
                continue
            k=cache.get(low)
            if k is None:
                k=cache[low]=stem(low)
            self.terms.append(k)
            self.keys.append(k[:5] if not k[0].isdigit() else k)
            if w[0].isdigit():
                self.nums.add(k)
            elif (i>0 and w.istitle()) or w.isupper():
                self.names.add(k)
        self.bag=set(self.terms)
        self.short=set(self.keys)
        self.pairs=set(zip(self.terms,self.terms[1:]))


class Source:
    def __init__(self,d):
        self.parser={}
        self.full=_HEADER.sub("\n",d).strip()
        self.passages=[Bag(plain(t),self.parser) for t in split_passages(self.full) if len(t)>=3]
        if not self.passages:
            self.passages=[Bag(plain(d),self.parser)]
        self.raw=Bag(self.full,self.parser)
        self.df=Counter(k for p in self.passages for k in p.bag)
        self.total=len(self.passages)
        self.idf={k:1+math.log((self.total+1)/(v+1)) for k,v in self.df.items()}

    def rank(self,s):
        q=Bag(s,self.parser)
        weights={w:self.idf.get(w,0)*(1.6 if w in q.nums or w in q.names else 1.)
                 for w in sorted(q.bag)}
        def score(p):
            common=sum(v for k,v in weights.items() if k in p.bag)
            approx=len(q.short & p.short)
            return (common+.38*approx+.96*len(q.pairs & p.pairs))/(1+.013*len(p.bag))
        ranking=sorted(range(self.total),key=lambda i:-score(self.passages[i]))
        return q,ranking

    def retrieve(self,text):
        q,rank=self.rank(text)
        best=self.passages[rank[0]]
        # Reward new evidence rather than another copy of the first sentence.
        used={rank[0]}
        seen=q.bag & best.bag
        context=[rank[0]]
        for _ in range(3):
            missing=q.bag - seen
            if not missing:
                break
            def merit(k):
                p=self.passages[k]
                fresh=len(missing & p.bag)
                common=len(q.bag & p.bag)
                return (fresh+.08*common)/(1+.01*len(p.bag))
            candidates=[k for k in rank[:18] if k not in used]
            if not candidates:
                break
            choice=max(candidates,key=merit)
            p=self.passages[choice]
            if not missing & p.bag:
                break
            context.append(choice)
            used.add(choice)
            seen.update(p.bag)
        if len(context)==1 and len(rank)>1 and len(best.text)<130:
            context.append(rank[1])
        return q,rank,context

    def tasks(self,answer,kind="top"):
        parts=list(segments(answer))
        full=trim(answer,0,len(answer))
        entries=[full]+[e for e in parts if e!=full and e[1]-e[0]>=6]
        for i,j in entries:
            hypothesis=plain(answer[i:j])
            q,rank,picks=self.retrieve(hypothesis)
            if kind=="top":
                take=picks[:3] if (i,j)==full else [rank[0]]
            elif kind=="context":
                take=picks[:4]
                if len(take)==1 and self.total>1:
                    k=rank[0]-1 if rank[0]>0 else 1
                    take=take+[k]
            elif kind=="second":
                take=[rank[min(1,len(rank)-1)]]
            else:
                raise ValueError(kind)
            premise=" ".join(self.passages[k].text for k in take)
            yield (i,j,premise,hypothesis)


MODEL_ID="MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
REVISION="b5113eb38ab63efdd7f280f8c144ea8b13f978ce"
ASSETS={"model_quantized.onnx":"18307c3bcb5d896a624c077af061b259d341829f3d13c8b3d49a044e28d4fe6a",
        "tokenizer.json":"e23095eb61ba944c7be3a5d3e8ec19e37ce7ced0daa03550bde03e83c21b3f8a"}


def checksum(path):
    hasher=hashlib.sha256()
    with Path(path).open("rb") as f:
        for part in iter(lambda:f.read(1<<20),b""):
            hasher.update(part)
    return hasher.hexdigest()


class Entailment:
    """Pinned model. One sequence at a time so other pairs never affect logits."""
    def __init__(self,root,threads=4):
        root=Path(root).resolve()
        for k,v in ASSETS.items():
            if checksum(root/k)!=v:
                raise ValueError("Unexpected model digest for "+k)
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np=np
        self.tok=Tokenizer.from_file(str(root/"tokenizer.json"))
        self.tok.no_padding()
        self.tok.no_truncation()
        self.bos=self.tok.token_to_id("[CLS]")
        self.sep=self.tok.token_to_id("[SEP]")
        options=ort.SessionOptions()
        options.intra_op_num_threads=threads
        options.inter_op_num_threads=1
        options.add_session_config_entry("session.intra_op.allow_spinning","0")
        self.net=ort.InferenceSession(str(root/"model_quantized.onnx"),sess_options=options,
                                      providers=["CPUExecutionProvider"])
        self.calls=0

    def encode(self,premise,hypothesis,limit):
        p=self.tok.encode(premise,add_special_tokens=False).ids
        h=self.tok.encode(hypothesis,add_special_tokens=False).ids
        maxh=limit-3-min(len(p),int(.48*limit))
        if len(h)>maxh:
            h=h[:(maxh+1)//2]+h[-(maxh//2):]
        p=p[:limit-3-len(h)]
        return [self.bos]+p+[self.sep]+h+[self.sep]

    def predict(self,premise,hypothesis,limit=224):
        ids=self.encode(premise,hypothesis,limit)
        x=self.np.array([ids],self.np.int64)
        self.calls+=1
        scores=self.net.run(None,{"input_ids":x,"attention_mask":self.np.ones_like(x)})[0][0]
        return [round(float(v),6)for v in scores]

    def run(self,answer,source,kind="top",limit=224):
        return [[i,j,*self.predict(p,h,limit)] for i,j,p,h in source.tasks(answer,kind)]
