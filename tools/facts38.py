"""Text-only features for development folds and the probe examples.
The on-disk cache contains numeric values and digests, not raw text.
"""
import argparse,time
from pathlib import Path
import numpy as np
from spanver.fact38 import Source,checksum
from spanver.meaning38 import features,augment
from tools.extract38 import key,HOME,inputs

def sample(group):
    if group=='original':
        from tools.naturalcheck38 import inputs as natural
        return natural()
    return inputs(group)

def stamp():
    return [checksum(p)for p in ('spanver/meaning38.py','spanver/discourse38.py','spanver/slots38.py',
        'spanver/fact38.py','spanver/levels38.py')]

def path(group):
    return HOME/('facts-'+group+'.npz')

def load(group,rows):
    with np.load(path(group),allow_pickle=False)as z:
        assert list(z['sources'])==stamp()
        assert list(z['keys'])==[key(x['model_output'],x['document_text'])for x in rows]
        return list(map(str,z['names'])),z['X'],z['U'],z['I']

def compute(group):
    start=time.monotonic()
    rows=sample(group)
    if path(group).is_file():
        load(group,rows)
        return
    xs=[]
    us=[]
    owner=[]
    proofs=[]
    for i,x in enumerate(rows):
        a=x['model_output']
        d=x['document_text']
        names,t=features(a,d,Source(d))
        if not i:cols=names
        assert cols==names and np.isfinite(t).all()and len(t)>=2
        xs.append(t[0]);us.append(t[1:]);owner.extend([i]*(len(t)-1))
        proofs.append(key(a,d))
        if i%250==0:print(group,i,len(rows),round(time.monotonic()-start,2),flush=True)
    np.savez_compressed(path(group),names=cols,X=np.stack(xs),U=np.concatenate(us),I=owner,keys=proofs,sources=stamp())
    print(group,len(rows),len(owner),path(group).stat().st_size,round(time.monotonic()-start,1),flush=True)

def expand(group,rows,mat,z):
    cols,x,u,i=load(group,rows)
    assert np.array_equal(i,mat['I'])
    return augment(mat,z,cols,x,u)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('group',nargs='+')
    for g in p.parse_args().group:compute(g)
