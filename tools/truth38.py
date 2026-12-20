"""Additional multilingual supervision using only English RAGTruth *train*.
Original offset text is verified before the same policy C1 is applied.
Download to memory, preserve no raw input archive. Never redistributes rows.
"""
import urllib.request
import hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
from tools.corpus38 import D,get,pack,protections,signature,digest,write_obj
from tools.data_quality import document_keys
from tools.synth38 import edit_result
from spanver.fact38 import checksum

REPO='https://github.com/ParticleMedia/RAGTruth'
PIN='c103204b9ce28d6bbad859304bf30de72b8ed8fe'
DIGESTS={'LICENSE':'b7fd7d6bdfe0cbba63c63a310914beb4a4acb8bf08da73849219f45385f5b244',
 'dataset/response.jsonl':'e4c2e4ac24fff676d8984cc61c35d791612fadc58015335d97dd632375e18073',
 'dataset/source_info.jsonl':'0dffc26ea9f3c1c3d7c7e8336b56ef1646e3cec876edffcca3c9c624d12d578b'}
QUOTA={'manual':192,'manualval':42}

def download(path):
    with urllib.request.urlopen('https://raw.githubusercontent.com/ParticleMedia/RAGTruth/'+PIN+'/'+path,timeout=90)as res:
        raw=res.read(25000001)
    assert hashlib.sha256(raw).hexdigest()==DIGESTS[path]
    return raw

def evidence(d):
    if d['task_type']=='QA':
        p=d['source_info']['passages']
        if isinstance(p,list):return '\n'.join(p)
        return p
    if d['task_type']=='Summary':return d['source_info']

def sample(row,doc):
    a=row['response']
    text=evidence(doc)
    if not isinstance(text,str) or not 240<=len(text)<=14000 or not 60<=len(a)<=1000:return None
    bad=[]
    for s in row['labels']:
        i,j=s['start'],s['end']
        if not 0<=i<=j<=len(a):return None
        if a[i:j]==s['text']:j-=1
        elif a[i:j+1]!=s['text']:return None
        if i>j or j>=len(a)or not a[i:j+1].strip():return None
        label='contradiction' if 'Conflict'in s['label_type']else'unsupported_addition'
        bad.append((i,j,label))
    x=edit_result(dict(domain='RAGTruth-'+doc['task_type'],document_text=text),a,bad,'human-english-C1')
    if x and len(x['spans'])==len(bad):return x

def build():
    license_text=download('LICENSE').decode()
    assert 'Copyright (c) 2023 Particle Media'in license_text
    info={r['source_id']:r for r in map(json.loads,download('dataset/source_info.jsonl').splitlines())}
    banned=protections()
    for name in ('challenge','authored','contrast','auxiliary','diverse','rewrite','mixture'):
        for x in get(name):banned.update(document_keys(x)|{signature(x['document_text']),signature(x['model_output'])})
    stats=Counter()
    buckets=defaultdict(list)
    for y in map(json.loads,download('dataset/response.jsonl').splitlines()):
        if y['split']!='train'or y['quality']!='good':continue
        stats['eligible_train']+=1
        d=info[y['source_id']]
        if d['task_type']not in ('Summary','QA'):continue
        x=sample(y,d)
        if not x:continue
        key=signature(x['document_text'])
        bucket='manualval' if int(digest('truth38:'+key)[:8],16)%5==1 else'manual'
        ids={key,signature(x['model_output'])}|document_keys(x)
        if ids&banned:continue
        buckets[bucket,d['task_type'],int(bool(x['spans']))].append((digest('choice38:'+str(y['id'])),x,ids))
    # Exactly one answer per document and at most one instance of any answer.
    results={}
    accepted=set()
    counts={}
    for k,quota in QUOTA.items():
        subset=[]
        for task in ('Summary','QA'):
            for mask in (1,0):
                n=0
                for _,x,ids in sorted(buckets[k,task,mask],key=lambda q:q[0]):
                    if accepted&ids:continue
                    accepted.update(ids)
                    n+=1
                    subset.append(x)
                    if n==quota:break
                counts[k+' '+task+' '+str(mask)]=n
        assert len(subset)>=80
        subset.sort(key=lambda x:digest('order38:'+x['document_text']))
        results[k]=pack(k,subset)
        print(k,results[k],flush=True)
    report=dict(repo=REPO,revision=PIN,license=license_text,sha256=DIGESTS,script=checksum(__file__),
        data='English RAGTruth train only. Human labels. No translation. QA and summaries. At most one answer per document. Source text verified for every original annotation. C1 conversion. No Data2txt.',
        strengths='A language-transfer experiment, not an additional test for the contract. No estimate of Russian prevalence.',
        split='SHA-256(truth38: + normalized-document signature) first 8 hex modulo 5 equals 1 for manualval. No document or normalized answer reused.',
        fit='manual',diagnostics='manualval',counts=counts,limits=QUOTA,fields=stats,outputs=results)
    write_obj(D/'manual.json',report)
    print('selected',counts,flush=True)
if __name__=='__main__':build()
