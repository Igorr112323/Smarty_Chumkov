"""Capture development embeddings and attention-free alignment features.

The only corpus loader is tools.extract38.inputs, with a closed list of
development partitions. No text or ids appear in the exported model.
"""
from pathlib import Path
import argparse,json,time,os
import numpy as np
from tools.extract38 import inputs,enable_runtime,key,HOME
from tools.encode38 import load,read_view
from tools.vectors38 import FILES
from tools.scoreboard38 import REPORT,export,sha
from spanver.fact38 import Source,checksum
from spanver.native38 import native
from spanver.alignment38 import enhanced,Alignment,expand,LAYERS,regional
from spanver.lattice38 import regions


def engine(threads=3):
    base=Path(os.environ['SPANVER_NLI_HOME'])
    assert all(checksum(base/k)==v for k,v in FILES.items())
    graph=enhanced(native(base/'embedding8.data',base/'native.layout'))
    digest=sha(graph)
    net=Alignment(base,graph,threads=threads)
    assert len(net.net.get_outputs())==4
    print('ready',digest,flush=True)
    return net,digest


def path(dataset):
    return HOME/('senses-'+dataset+'.npz')


def source():
    return [checksum('spanver/'+x+'38.py')for x in ('alignment','native','fact','lattice')]+[checksum(__file__)]


def get(group,rows,base):
    target=path(group)
    with np.load(target,allow_pickle=False)as z:
        assert list(z['hashes'])==[key(r['model_output'],r['document_text'])for r in rows]
        assert list(z['source'])==source()
        for k in ('I','B','F'):assert np.array_equal(z[k],base[k])
        return {k:z[k]for k in ('X','Xd','U','Ud','Regions','D','K')}


def process(net,digest,group,threads,check):
    start=time.monotonic()
    data=inputs(group)
    mat=load(group,['top-224n'],data)
    old=read_view(data,group,'top-224n')
    target=path(group)
    if target.exists()and not check:
        get(group,data,mat)
        print('already',group,checksum(target),flush=True)
        return
    X=[];Xd=[];U=[];Ud=[];Regions=[];D=[];K=[]
    hashes=[]
    initial=net.calls
    diff=0.;changed=0
    assert np.all(np.diff(mat['I'])>=0)
    for i,r in enumerate(data):
        a,d=r['model_output'],r['document_text']
        hashes.append(key(a,d))
        trace=[]
        log,features,dense=net.features(a,Source(d),details=trace)
        bounds=regions(a)[-1]
        Regions.append(regional(trace,bounds));D.extend(bounds);K.extend([i]*len(bounds))
        assert [(l,h)for l,h,*v in log]==[(l,h)for l,h,*v in old[i]]
        delta=np.max(np.abs(np.array(log)-np.array(old[i])))
        diff=max(diff,float(delta))
        changed+=int(delta>0.)
        signal=np.column_stack([features,np.array(log,dtype='f4')[:,2:]])
        align,vectors=expand(log,signal,dense,dict(F=mat['F'][i:i+1],B=mat['B'][mat['I']==i]))
        X.append(align[0]);Xd.append(vectors[0])
        U.extend(align[1:]);Ud.extend(vectors[1:])
        if i%30==0 or i+1==len(data)or check and i+1==check:
            print(group,i+1,len(data),net.calls-initial,diff,changed,round(time.monotonic()-start,1),flush=True)
        if check and i+1==check:return
    assert np.shape(X)==(len(data),216)and np.shape(Ud)==(len(mat['I']),3,768)
    assert all(np.isfinite(x).all()for x in (X,Xd,U,Ud,np.concatenate(Regions)))
    if check:return
    np.savez_compressed(target,X=np.array(X),Xd=np.array(Xd),U=np.array(U),Ud=np.array(Ud),
        Regions=np.concatenate(Regions),D=D,K=K,
        I=mat['I'],B=mat['B'],F=mat['F'],source=source(),hashes=hashes)
    get(group,data,mat)
    report=dict(id=group,graph=digest,weights=FILES,layers=LAYERS,columns=216,vector=[3,768],
        calls=net.calls-initial,threads=threads,answers=len(X),units=len(U),max_logit_delta=diff,
        changed_answers=changed,source=source(),embeddings=checksum(target),
        elapsed=round(time.monotonic()-start,2))
    print('done',group,export(REPORT/('senses-'+group+'.json'),report),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('groups',nargs='+')
    p.add_argument('--threads',type=int,default=3)
    p.add_argument('--check',type=int,default=0,help='dry run on N development pairs only')
    args=p.parse_args()
    handle=enable_runtime()
    net,version=engine(args.threads)
    for g in args.groups:process(net,version,g,args.threads,args.check)
