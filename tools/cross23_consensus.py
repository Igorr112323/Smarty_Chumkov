"""Select by the lower of two val scores. Both calibrations see only non-target labels."""
import sys,numpy as np
from tools.cross23_meter import data,cache,storelock,measure,read,OUT,store
from tools.swap_eval import summarize
from spanver.cross23_place import emit
from spanver.cross23_consensus import build
from tools.cross23_place import select
def collect(tag,m,bags):
    original='v' if tag=='mirror' else tag
    posts=cache('post23-'+original)
    if tag=='mirror':
        assert [(k,i) for k,i,p in bags]==[(k,i) for k,i,p in cache('cross23-v')]
    seq={};stats=cache('cond23')
    for name,src in [('natural','plain'),('augmented','all')]:
        aligned=cache('align23-'+name)
        built=[]
        for j,(k,i,p) in enumerate(bags):
            kk=k if tag not in ('c','mirror') else (k+1)%5
            rec=aligned[str((kk,i))]
            built.append(build(m.rows[i]['model_output'],p,posts[src][j],stats[str((kk,i))],rec))
        seq[name]=built
        print(tag,name,len(built),flush=True)
    return seq

def predict(records,cfg):
    return [emit(z,cfg) for z in records[cfg['source']]]
def producer(tag,m,bags):
    records=collect(tag,m,bags)
    return lambda cfg:predict(records,cfg)

if __name__=='__main__':
    if '--final' in sys.argv:measure('consensus',producer)
    else:select('consensus',collect,predict)
