"""Russian factual consistency data, public *training* partition only.

RuFacts has pair labels, including possible omissions. Its evidence is
unrelated to any primary validation source. One-statement projections here
are weak training data. They are not reported as expert span annotations.
"""
from __future__ import annotations
from collections import Counter,defaultdict
import hashlib,json,re,urllib.request
from tools.corpus38 import D,get,pack,protections,signature,digest,write_obj
from tools.data_quality import document_keys
from tools.synth38 import edit_result
from spanver.fact38 import checksum,Bag,segments

SOURCE='https://huggingface.co/datasets/akozlova/RuFacts'
PIN='e7479e7a64b58c410a6da6e350d34066fef3e493'
SHA='8d5b69761f953dc701e23bdc7d4e018faa7e2af32e2daf207f3c556ddcfe4f77'
LIMITS={'russian':410,'russianval':96}
PRIOR=('auxiliary','mixture','authored','challenge','diverse','contrast','rewrite','manual','manualval','workshop')

def ingest():
    url=SOURCE+'/resolve/'+PIN+'/raw/train.json'
    with urllib.request.urlopen(url,timeout=75)as response:
        raw=response.read(5_000_000)
    assert hashlib.sha256(raw).hexdigest()==SHA
    return [json.loads(line)for line in raw.splitlines() if line.strip()]

def eligible(r):
    document=r['evidence'].strip()
    answer=r['claim'].strip()
    label=int(r['label'])
    if label not in (0,1):return
    if not (42<=len(document)<=1640 and 38<=len(answer)<=410):return
    if len(list(segments(answer)))!=1 or '\x00'in document+answer:return
    if not re.search('[а-яА-ЯёЁ]{3}',answer):return
    # RuFacts also labels missing details as inconsistent. A wholly copied
    # substring with no added content therefore makes a poor positive.
    if label and answer.casefold()in document.casefold():return
    a,d=Bag(answer,{}),Bag(document,{})
    if min(len(d.bag),len(a.bag))<3:return
    changed=len(a.bag-d.bag)
    overlap=len(a.bag&d.bag)/len(a.bag)
    if label and not changed and ' не 'not in answer:return
    raw=edit_result(dict(domain='RuFacts',document_text=document),answer,
        [(0,len(answer)-1,'unsupported_addition')]if label else [],'pair-level-RuFacts')
    if not raw:return
    return raw,overlap

def build():
    ban=protections()
    for name in PRIOR:
        for row in get(name):
            ban.update(document_keys(row)|{signature(row['document_text']),signature(row['model_output'])})
    q=defaultdict(list)
    pool=ingest()
    for row in pool:
        sample=eligible(row)
        if not sample:continue
        pair,share=sample
        a=pair['model_output']
        doc=signature(pair['document_text'])
        keys=document_keys(pair)|{doc,signature(a)}
        if ban&keys:continue
        k='russianval'if int(digest('factual38:'+doc)[:8],16)%5==2 else 'russian'
        label=int(bool(pair['spans']))
        hard=(label==0 and share<.43) or (label==1 and share>.54)
        q[k,label,hard].append((digest('rub38:'+a+doc),keys,pair))
    outputs={};counts={};used=set()
    for k,limit in LIMITS.items():
        chosen=[]
        for label in [0,1]:
            past=len(chosen)
            hard=sorted(q[k,label,True],key=lambda x:x[0])
            natural=sorted(q[k,label,False],key=lambda x:x[0])
            picks=hard[:limit//2]+natural+hard[limit//2:]
            for _,keys,pair in picks:
                if used&keys:continue
                chosen.append(pair)
                used.update(keys)
                if len(chosen)-past==limit:break
            counts[k+'-'+str(label)]=len(chosen)-past
        chosen.sort(key=lambda p:digest('sequence38:'+p['model_output']))
        assert len(chosen)>90
        outputs[k]=pack(k,chosen)
        print(k,outputs[k],flush=True)
    write_obj(D/'russian.json',dict(source=SOURCE,version=PIN,path='raw/train.json',raw_sha256=SHA,
        license='CC BY 4.0',attribution='RuFacts by akozlova and collaborators. Training split via Hugging Face.',
        prior=PRIOR,n_available=len(pool),outputs=outputs,script=checksum(__file__),
        scope='One eligible statement per unique answer and normalized source. 0=consistent, 1=inconsistent. Project a positive to its entire single statement. No gold offsets available. Omission-only and noisy labels may persist.',
        selection='First eight digits of SHA-256(factual38: + normalized document signature) modulo five equals two for russianval. Development validation only. Take up to half hard pairs, by within-pair lexical overlap, balance classes.',
        raw_counts=counts))
if __name__=='__main__':build()
