"""Select by the lower of two val scores. Both calibrations see only non-target labels."""
import sys,numpy as np
from tools.cross23_meter import data,cache,storelock,measure,read,OUT,store
from tools.swap_eval import summarize
from spanver.cross23_snap import emit
from spanver.cross23_snap import options as profile,thresholds
from pathlib import Path
GATE=read(Path("tools/cross23_consensus_lock.json"))["plans"]["balanced"]["cfg"]
assert GATE["source"]=="natural" and GATE["signal"]=="count" and GATE["edge"]=="short"
def collect(tag,m,bags):
    original='v' if tag=='mirror' else tag
    posts=cache('post23-'+original)
    if tag=='mirror':
        assert [(k,i) for k,i,p in bags]==[(k,i) for k,i,p in cache('cross23-v')]
    rules=thresholds(read(Path("tools/cross23_guard_lock.json"))["plans"])
    seq={};stats=cache('cond23')
    for name,src in [('natural','plain')]:
        aligned=cache('align23-'+name)
        built=[]
        for j,(k,i,p) in enumerate(bags):
            kk=k if tag not in ('c','mirror') else (k+1)%5
            rec=aligned[str((kk,i))]
            built.append(profile(m.rows[i]['model_output'],m.rows[i]['document_text'],p,posts[src][j],stats[str((kk,i))],rec,GATE['cut'],rules))
        seq[name]=built
        print(tag,name,len(built),flush=True)
    return seq

def predict(records,cfg):
    return [emit(z,cfg) for z in records[cfg['source']]]
def producer(tag,m,bags):
    records=collect(tag,m,bags)
    return lambda cfg:predict(records,cfg)

def valid():
    m,bags=data('v');paired=cache('cross23-mirror')
    left=collect('v',m,bags);right=collect('mirror',m,paired)
    prev=read(Path('tools/cross23_jury_lock.json'))['plans']
    prototype=next(z for z in left['natural'] if z['force'] is None)
    plans={};ranks={}
    for parent in ('stability','rank-soft','rank-weight','rank-median'):
        if parent not in prev:continue
        for edge in prototype['edges']:
            for veto in prototype['flags']:
                cfg=dict(prev[parent]['cfg'],edge=edge,veto=veto)
                a=m.measure(bags,predict(left,cfg))[0]
                b=m.measure(paired,predict(right,cfg))[0]
                rank=(min(a['span'],b['span']),a['span']+b['span'],-a['raw'][1]-b['raw'][1])
                if parent=='rank-soft' and (veto=='none' or edge=='original'):
                    key='single-'+(edge if veto=='none' else veto)
                    plans[key]=dict(cfg=cfg)
                if not a['valid'] or not b['valid']:continue
                names=['overall',parent,'veto-'+veto]
                if max(a['token_fpr'],b['token_fpr'])<=.245 and min(a['token'],b['token'])>=.535:
                    names+=['stable','robust-'+parent]
                for k in names:
                    if k not in ranks or rank>ranks[k]:ranks[k]=rank;plans[k]=dict(cfg=cfg)
    for k,z in plans.items():
        z['val']=m.measure(bags,predict(left,z['cfg']),True)[0]
        z['mirror']=m.measure(paired,predict(right,z['cfg']),True)[0]
    storelock('snap',plans,'stable' if 'stable' in plans else 'overall')
if __name__=='__main__':
    if '--final' in sys.argv:measure('snap',producer)
    else:valid()
