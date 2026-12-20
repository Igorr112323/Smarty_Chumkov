"""Development data integrity. Reports only cardinalities and input digests."""
from collections import Counter,defaultdict
import itertools,json
from tools.scoreboard38 import REPORT,ROOT,data,export
from tools.corpus38 import get,signature,protections
from tools.data_quality import document_keys
from tools.naturalcheck38 import inputs as natural
from spanver.fact38 import checksum
from tools.extract38 import key

def inspect(rows):
    keys=set()
    questions=set()
    count=Counter()
    overlap=0
    for x in rows:
        d=x['document_text']
        a=x['model_output']
        assert d.strip()and a.strip() and '\x00'not in d+a
        keys.update(document_keys(x))
        keys.add(signature(d))
        questions.add(signature(a))
        bounds=[]
        for s in x.get('spans',[]):
            l=s['start'];r=s['end']
            assert type(l)is int and type(r)is int and 0<=l<=r<len(a)
            assert a[l:r+1].strip()
            bounds.append((l,r))
        bounds.sort()
        assert len(bounds)==len(set(bounds))
        overlap+=sum(r>=t for (_,r),(t,_)in zip(bounds,bounds[1:]))
        count[len(bounds)]+=1
    assert overlap==0
    value=dict(n=len(rows),unique_documents=len(set(r['document_text']for r in rows)),
        unique_answers=len(questions),positive=len(rows)-count[0],spans=sum(a*b for a,b in count.items()),
        by_span_count={str(k):v for k,v in sorted(count.items())},overlapping=overlap)
    return value,keys,questions

def main():
    r,v,f,h=data()
    output={}
    groups=dict(train=r,val=v)
    aux=['auxiliary','parallel','mixture','paraphrase','authored','challenge','diverse','contrast','rewrite','manual','manualval','workshop','russian','russianval','notes','notesval']
    for x in aux:groups[x]=get(x)
    groups['original']=natural()
    from tools.prosecheck38 import dataset as prose
    groups['prose']=prose()
    ban=protections()
    docs={}
    answers={}
    for label,rows in groups.items():
        meta,docs[label],answers[label]=inspect(rows)
        if label not in ('train','val'):
            meta['blocked_keys_matched']=len((docs[label]|answers[label])&ban)
            assert meta['blocked_keys_matched']==0,(label,meta['blocked_keys_matched'])
        output[label]=meta
        print(label,meta['n'],meta['spans'],flush=True)
    def item(x):
        return key(x['model_output'],x['document_text'])
    for child,parent in [('parallel','auxiliary'),('paraphrase','mixture')]:
        assert set(map(item,groups[child]))<=set(map(item,groups[parent]))
        output[child]['subset_of']=parent
    withheld=['val','authored','challenge','contrast','original','prose','manualval','workshop','russianval','notesval']
    splits={}
    for label in withheld:
        for train in groups:
            if train==label:continue
            name=label+' vs '+train
            cnt=len(docs[label]&docs[train])
            dup=len(answers[label]&answers[train])
            assert cnt==0,name
            splits[name]=dict(document_keys=cnt,normalized_answers=dup)
    cross={}
    for domain in sorted(set(x['domain']for x in r)):
        def pool(test):
            return set().union(*(document_keys(x)for x in r if (x['domain']==domain)==test))
        cross[domain]=len(pool(True)&pool(False))
        assert not cross[domain]
    folds={}
    for j in range(5):
        def pool(test):
            return set().union(*(document_keys(x)for x,k in zip(r,f)if (k==j)==test))
        folds[j]=len(pool(True)&pool(False))
        assert not folds[j]
    out=dict(groups=output,train_against_validation=splits,train_cross_domain=cross,
        train_cross_fold=folds,open_split_digests={k:checksum('out/data/'+k+'.jsonl')for k in ('train','val')},
        source_sha={k:checksum(ROOT/(k+'.jsonl.gz'))for k in aux},
        methodology='Normalized and raw exact document keys, incl. declared ids. Not a guarantee of no semantic paraphrases. Duplicate normalized answer formulations are counted separately.',
        script=checksum(__file__))
    export(REPORT/'development-isolation.json',out)
    print('done',sum(x['normalized_answers']for x in splits.values()),flush=True)
if __name__=='__main__':main()
