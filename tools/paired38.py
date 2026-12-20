"""Independent counterfactual evidence in long Russian answers.

Public training shard only. Labels here are noisy. Keep a response fixed and
withdraw one of its cited documents, keeping the other relevant documents.
Only score missing sentences with a large exclusive content-word difference.
No original prose or example identifiers are included in the public report.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
import html,itertools,json,os,re,time,shutil
from tools.corpus38 import protections,signature,pack,digest,write_obj,D,ROOT,get
from tools.data_quality import document_keys
from tools.synth38 import edit_result
from spanver.fact38 import Bag,checksum,segments,plain

DATASET='https://huggingface.co/datasets/Vikhrmodels/Grounded-RAG-QA-RU'
REVISION='9e46479d3f7b6216e28c06ae25d54135a796afec'
SHA='dac1cfd45e665a0cb4ae105f063d0d9642c217c843fd1625d98f3a22d688a34c'
FILE='data/train-00000-of-00002.parquet'
TAG=re.compile(r'</?[a-zA-Z][^>]{0,450}>')
FOOT=re.compile(r'\[(?:\d+|источник[^\]]{0,50})\]',re.I)
BLANK=re.compile(r'\s+')
CUT=re.compile(r'(?m)^\s*(?:\d+[.)]|[-•*])\s+')
TARGETS={'diverse':(356,132),'contrast':(82,36)}

def acquire():
    from tools.fetch38 import fetch
    store=Path(os.environ['SPANVER_BENCH_HOME'])/'vikhr0.parquet'
    if not store.exists() and shutil.disk_usage(store.parent).free<140000000:raise OSError('low workspace disk')
    fetch(DATASET+'/resolve/'+REVISION+'/'+FILE,store,SHA)

def stripped(s):
    return BLANK.sub(' ',FOOT.sub(' ',TAG.sub(' ',html.unescape(s)))).strip()

def keys(s):
    return document_keys(dict(document_text=s))|{signature(s)}

def source(c,block):
    try:
        docs=json.loads(c[0]['content'])
        relevant=json.loads(c[-2]['content'])
        a=c[-1]['content'].strip()
        assert c[0]['role']=='documents' and c[-1]['role']==c[-2]['role']=='assistant'
        if not isinstance(relevant,list) or not relevant or not isinstance(docs,list):return
        if not 240<=len(a)<=1360 or '\0' in a or len(CUT.findall(a))>3:return
        if signature(a)in block:return
        parts=list(segments(a))
        if not 3<=len(parts)<=10:return
        use=[];spare=[];owned={signature(a)}
        for k in docs:
            raw=k['content']
            content=stripped(raw)
            if not 120<=len(content)<=5500 or '\0' in content:return
            owned.update(keys(raw)|keys(content))
            if k['doc_id']in relevant:use.append(content)
            else:spare.append(content)
        if len(use)!=len(relevant) or len(set(use))!=len(use):return
        if not owned.isdisjoint(block):return
        return a,use,spare,parts,owned
    except (ValueError,TypeError,KeyError,IndexError):return

def counterfactual(a,parts,docs,extra):
    cache={}
    facts=[Bag(plain(a[i:j]),cache).short for i,j in parts]
    ref=[Bag(s,cache).short for s in docs]
    other=set().union(*(Bag(s,cache).short for s in extra))
    choices=[]
    for t,active in enumerate(ref):
        rest=other.union(*(text for j,text in enumerate(ref)if t!=j))
        unsupported=[]
        unresolved=0
        supported=0
        for (l,h),q in zip(parts,facts):
            if len(q)<3:continue
            distinct=len(q&(active-rest))
            full=len(q&active)/len(q)
            kept=len(q&rest)/len(q)
            if distinct>=3 and full>=.48 and kept<=.44 and full-kept>=.24:
                unsupported.append((l,h-1,'unsupported_addition'))
            elif kept>=.48:
                supported+=1
            elif distinct>=2 and kept<.4:
                unresolved+=1
        if not (1<=len(unsupported)<=5 and supported and not unresolved):continue
        fraction=sum(h-l+1 for l,h,_ in unsupported)/len(a)
        if not .07<=fraction<=.83:continue
        incomplete='\n\n'.join([d for j,d in enumerate(docs)if j!=t]+extra)
        choices.append((abs(fraction-.4),incomplete,unsupported))
    if not choices:return
    _,shorter,issues=min(choices)
    d='\n\n'.join(docs+extra)
    clean=edit_result(dict(domain='joint',document_text=d),a,[],'full evidence')
    defect=edit_result(dict(domain='joint',document_text=shorter),a,issues,'source removed')
    if defect and len(issues)==len(defect['spans']):return [clean,defect]

def build():
    import duckdb
    start=time.monotonic()
    file=Path(os.environ['SPANVER_BENCH_HOME'])/'vikhr0.parquet'
    if checksum(file)!=SHA:raise ValueError('wrong training shard')
    block=protections()
    # Also protect every intact training and diagnostic document in branch A.
    for name in ('auxiliary','challenge','authored'):
        for r in get(name):
            block.update(document_keys(r))
            block.add(signature(r['model_output']))
            block.update(signature(t)for t in r['document_text'].split('\n\n')if t.strip())
    con=duckdb.connect(config={'threads':'1','memory_limit':'600MB','allow_unsigned_extensions':'false',
        'autoinstall_known_extensions':'false','autoload_known_extensions':'false'})
    cur=con.execute("select cluster, id, conversation from read_parquet(?) where type='good'",[str(file)])
    buckets={k:[]for k in TARGETS}
    counts=Counter()
    taken=set()
    ledger={k:set()for k in TARGETS}
    def selected(k):
        return all(counts[k,str(i)]>=n for i,n in enumerate(TARGETS[k]))
    exhausted=False
    while True:
        batch=cur.fetchmany(80)
        if not batch:break
        for cluster,ident,c in batch:
            counts['read']+=1
            if cluster in taken:continue
            h=int(digest('paired38:'+str(cluster))[:8],16)
            k='contrast' if h%5==1 else 'diverse'
            if selected(k):continue
            info=source(c,block)
            if not info:continue
            a,use,spare,parts,owned=info
            # Do not sample different questions belonging to the same cluster.
            # Supervise positives only when there is actual evidence left.
            kind='0' if len(use)>1 else '1'
            if counts[k,kind]>=TARGETS[k][int(kind)]:continue
            extra=spare[:1] if h%3==2 else []
            if kind=='0':
                result=counterfactual(a,parts,use,extra)
                if not result:continue
            else:
                result=[edit_result(dict(domain='single',document_text='\n\n'.join(use+extra)),a,[],'single evidence')]
            finalkeys=set().union(*(keys(x['document_text'])for x in result))
            if not finalkeys.isdisjoint(block):continue
            if any(len(r['document_text'])>18000 for r in result):continue
            block.update(owned|finalkeys)
            ledger[k].update(owned|finalkeys)
            taken.add(cluster)
            buckets[k].extend(result)
            counts[k,kind]+=1
        if counts['read']%1200==0:print(counts['read'],[len(v)for v in buckets.values()],round(time.monotonic()-start,1),flush=True)
        if all(selected(k) for k in TARGETS):exhausted=True;break
    con.close()
    assert not ledger['contrast']&ledger['diverse']
    print('selected',counts,flush=True)
    assert all(len(x)>50 for x in buckets.values())
    summary={k:pack(k,v) for k,v in buckets.items()}
    record=dict(dataset=DATASET,revision=REVISION,license='Apache-2.0 as declared by dataset producer',
        file=FILE,sha256=SHA,script=checksum(__file__),scanned=counts['read'],
        shared_keys=0,cluster_rule='sha256(paired38:<cluster>)[:8] modulo 5 == 1 for contrast; no cluster repeated',
        supervision='weak evidence withdrawal from synthetic answers; C1 localization. Distinct from official data. No parquets redistributed.',
        training='diverse',validation='contrast',clusters={k:sum(counts[k,t]for t in '01')for k in buckets},
        requested_quotas=TARGETS,quotas_met=exhausted,outputs=summary)
    write_obj(D/'paired.json',record)
    print(summary,round(time.monotonic()-start,1),flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--fetch',action='store_true')
    if p.parse_args().fetch:acquire()
    else:build()
