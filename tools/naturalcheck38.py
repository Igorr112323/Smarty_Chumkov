"""Supplementary authored stress set. Report original and C1 spans separately."""
import argparse,os,time,json,zlib
from pathlib import Path
from tools.natural38 import rows
from tools.convert_labels_v3 import convert_pair
from tools.corpus38 import protections,signature
from tools.data_quality import document_keys
from tools.scoreboard38 import ROOT,REPORT,report,export,concise,sha
from tools.extract38 import enable_runtime,key
from tools.vectors38 import engine
from spanver.fact38 import Source,checksum
from spanver.support38 import guard_engine,guard_scores
from spanver.serve38 import Verifier
from tools.build38 import read_decision,head


def inputs():
    data=rows()
    banned=protections()
    assert all(not ((document_keys(x)|{signature(x['document_text']),signature(x['model_output'])})&banned)for x in data)
    assert len(data)==100 and len(set(x['document_text']for x in data))==20
    return data

def compute(net_type):
    h=enable_runtime()
    cases=inputs()
    path=ROOT/f'original-{net_type}.json'
    begin=time.monotonic()
    net=engine(3) if net_type=='nli'else guard_engine(os.environ['SPANVER_NLI_HOME'],3)
    saved=[]
    for i,x in enumerate(cases):
        a=x['model_output'];d=x['document_text']
        src=Source(d)
        z=net.run(a,src,kind='top',limit=224) if net_type=='nli'else guard_scores(net,a,src)
        saved.append([key(a,d),z])
        if i%20==0:print(net_type,i,net.calls,round(time.monotonic()-begin,2),flush=True)
    export(path,saved)
    print(path,net.calls,checksum(path),round(time.monotonic()-begin,2),flush=True)


class Cached:
    def __init__(self,items):
        self.items=items

    def run(self,a,src,**options):
        return self.items

    def predict(self,p,s,k):
        x=self.items[self.index]
        self.index+=1
        return x[2:]


def apply(tag):
    plan=read_decision(tag)
    config=plan['settings']
    assert config['encoder']=='native' and config.get('context','bridge')=='bridge'and config.get('context_limit',320)==320
    sample=inputs()
    gold=[convert_pair(x)for x in sample]
    views=[json.loads((ROOT/f'original-{v}.json').read_bytes())for v in ('nli','guard')]
    if config.get('alignment')or config.get('masked'):raise ValueError('requires live extra activations')
    from tools.prosecheck38 import archived
    predictor,bundle_sha=archived(tag)
    assert config==predictor.config
    predictions=[]
    for k,row in enumerate(sample):
        a=row['model_output'];d=row['document_text']
        assert all(seq[k][0]==key(a,d)for seq in views)
        predictor.net=Cached(views[0][k][1])
        predictor.guard=Cached(views[1][k][1])if config.get('guard')else None
        if predictor.guard:predictor.guard.index=0
        boxes=[(l,r)for l,r,_ in predictor.decide(a,d)]
        if predictor.guard:assert predictor.guard.index==len(predictor.guard.items)
        predictions.append(boxes)
    obj=dict(id=tag,bundle=bundle_sha,documents=20,pairs=len(sample),code=checksum('tools/natural38.py'),
        original=report(sample,predictions,domains=False)['total'],converted=report(gold,predictions,domains=False)['total'])
    export(REPORT/('natural-'+tag+'.json'),obj)
    for scope in ('original','converted'):print(scope,concise(obj[scope]),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action')
    a=p.parse_args().action
    if a in ('nli','guard'):compute(a)
    else:apply(a)
