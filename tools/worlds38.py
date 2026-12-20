"""Construct label-blind matrices on explicitly permitted development groups."""
import json,numpy as np
from tools.scoreboard38 import ROOT,REPORT,data,export
from tools.corpus38 import get
from tools.encode38 import load
from tools.channels38 import subset
from tools.blend38 import partition
from tools.guardvec38 import read as guard_read
from tools.facts38 import sample,expand
from spanver.readout38 import matrix
from spanver.fact38 import Source
from spanver.grounds38 import scores
from spanver.support38 import attach
from tools.extract38 import key

def original(rows):
    views=[json.loads((ROOT/('original-'+label+'.json')).read_bytes())for label in ('nli','guard')]
    matrices=[]
    for j,r in enumerate(rows):
        a,d=r['model_output'],r['document_text']
        assert all(v[j][0]==key(a,d) for v in views)
        matrices.append(matrix(a,d,Source(d),dict(top=views[0][j][1])))
    assert all(np.array_equal(m[t],matrices[0][t]) for t in ('names','unit_names') for m in matrices)
    m={k:np.concatenate([s[k]for s in matrices])for k in ('X','F','U','B')}
    m.update(names=matrices[0]['names'],unit_names=matrices[0]['unit_names'],
             I=np.repeat(np.arange(len(rows)),[len(p['B'])for p in matrices]))
    return m,[x[1]for x in views[1]]


def raw(group,rows,context=None):
    if group=='original':
        if context:raise ValueError('not available yet')
        m,y=original(rows)
    else:
        views=['top-224n']
        if context:views.append('context-224n'+str(context))
        m=load(group,views,rows)
        y=guard_read(group,rows=rows)
    z=scores(m)
    attach(z,m,y)
    evidence=expand(group,rows,m,z)
    for ch,e in zip(z,evidence):
        e['raw_nli']=e.pop('nli')
        for k in set(ch)&set(e):assert np.array_equal(ch[k],e[k]),k
        ch.update(e)
    return m,z


def groups(extra=(),context=None):
    r,v,f,h=data()
    rows=r+v
    result={}
    for name in ('gold',*extra):
        if name!='gold':rows=sample(name)
        m,z=raw(name,rows,context)
        if name=='gold':
            for domain,ids in [('val',np.arange(len(r),len(rows))),('train',np.arange(len(r)))]:
                mat=subset(m,ids)
                signs=[{k:x[sel]for k,x in ch.items()}for sel,ch in zip((ids,np.isin(m['I'],ids)),z)]
                result[domain]=(v if domain=='val'else r,mat,signs,h if domain=='val'else None)
        elif name=='workshop':
            from tools.casebook38 import split
            result[name]=(rows,m,z,split(rows))
        else:result[name]=(rows,m,z,partition(rows))
    return result,f

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('extra',nargs='*')
    dist,f=groups(p.parse_args().extra)
    for tag,(rows,mat,(p,u),h)in dist.items():
        print(tag,len(rows),len(mat['B']),len(p),len(u),[len(x)for x in h]if h else None)
