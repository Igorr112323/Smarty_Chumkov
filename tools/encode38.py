"""Label-blind development design matrices by text. Store no raw sentences."""
import argparse
from collections import Counter
import json,os,time
from pathlib import Path
import numpy as np
from tools.extract38 import inputs,key,HOME
from spanver.fact38 import checksum
from spanver.levels38 import representations


def read_view(rows,group,tag):
    path=HOME/(group+'-'+tag+'.ndjson')
    lines=path.read_bytes().splitlines()
    manifest=json.loads(lines[0])
    assert manifest['source']==checksum('spanver/fact38.py') and manifest["group"]==group
    assert len(lines)-1==len(rows),(tag,len(rows),len(lines)-1)
    result=[]
    for sample,line in zip(rows,lines[1:]):
        h,nums=json.loads(line)
        assert key(sample['model_output'],sample['document_text'])==h
        result.append(nums)
    return result


def destination(group,tags):
    return HOME/('mat-'+group+'-'+('-'.join(tags)or'lex')+'.npz')


def encode(group,views):
    rows=inputs(group)
    at=time.time()
    maps={name.split('-')[0]:read_view(rows,group,name)for name in views}
    heads=[]; units=[]; boxes=[]; owner=[];table=[]
    for i,row in enumerate(rows):
        a,d=row['model_output'],row['document_text']
        view={k:v[i]for k,v in maps.items()}
        b,h,u=representations(a,d,view)
        if i==0:
            hkeys=sorted(h)
            ukeys=sorted(u[0])
        if len(h)!=len(hkeys) or not all(len(rec)==len(ukeys) for rec in u):
            raise ValueError('varying dimensions')
        heads.append([h[k]for k in hkeys])
        units.extend([[rec[k]for k in ukeys]for rec in u])
        owner.extend([i]*len(u))
        boxes.extend([(l,r-1) for l,r in b[1:]])
        table.append([b[0][0],b[0][1]-1])
        if i%200==0:print('encoded',group,i,len(rows),round(time.time()-at,1),flush=True)
    X=np.array(heads,dtype=np.float32)
    U=np.array(units,dtype=np.float32)
    assert np.isfinite(X).all() and np.isfinite(U).all()
    target=destination(group,views)
    np.savez_compressed(target,X=X,U=U,I=np.array(owner),B=np.array(boxes),F=np.array(table),
            names=np.array(hkeys),unit_names=np.array(ukeys),
            source=[checksum('spanver/fact38.py'),checksum('spanver/levels38.py')],
            hashes=[key(r['model_output'],r['document_text'])for r in rows])
    print(target,X.shape,U.shape,round(time.time()-at,2),target.stat().st_size,flush=True)


def load(group,views,rows):
    mat=np.load(destination(group,views),allow_pickle=False)
    assert list(mat['source'])==[checksum('spanver/fact38.py'),checksum('spanver/levels38.py')]
    assert list(mat['hashes'])==[key(r['model_output'],r['document_text'])for r in rows]
    return {k:mat[k]for k in ('X','U','B','F','I','names','unit_names')}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('group')
    p.add_argument('views',nargs='*')
    args=p.parse_args()
    encode(args.group,args.views)
