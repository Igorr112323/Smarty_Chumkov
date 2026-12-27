"""Re-materialize each entire registered calibration grid and verify all retained T columns."""
from common63 import *
import importlib
def tupleify(x):
    if isinstance(x,list):return tuple(tupleify(v) for v in x)
    return x
def rerun(stage,g,splits,blocks):
    mod=importlib.import_module('fit'+stage+'63')
    folder=RUN/stage
    initial=read(folder/'start.json')
    for p,h in initial['files'].items():assert sha(CODE/p)==h,p
    assert initial['plan']==plan(stage)
    assert digest(mod.MENU)==initial['menu']
    trained=read(folder/'training.json')
    sig=unpack(folder/'signals.z')
    assert digest(sig)==trained['signals']
    final=read(folder/'lock.json')
    assert final['start']==sha(folder/'start.json') and final['training']==sha(folder/'training.json')
    # JSON strips tuple types. Restore the interval tuples only.
    if stage=='D':
        sig={s:{side:[tupleify(q) for q in rows] for side,rows in vals.items()} for s,vals in sig.items()}
    previous=read(folder/'results.json')
    assert previous['lock']==sha(folder/'lock.json')
    expected=unpack(folder/'coords.z')
    arrays={}
    proof={}
    for s,f in splits.items():
        counts_matrix=np.zeros((5,len(mod.MENU),25),dtype=np.int32)
        check=0
        for i,r in enumerate(g):
            pred=sig[s]['C'][i]
            args=(blocks[i],pred) if stage in 'AB' else (pred,)
            grid=mod.row_grid(table(r),*args)
            counts_matrix[(f[i]-1)%5]+=grid
            if i in (0,130,333):
                cache={}
                for ix,x in enumerate(mod.MENU):
                    ans=mod.coords(*args,x)
                    if ans not in cache:cache[ans]=contribution(r,ans)
                    assert cache[ans]==tuple(grid[ix]),(i,stage,ix)
                    check+=1
        arrays[s]=counts_matrix
        for side in ('C','T'):
            scope=s+'.'+side
            mat=expected[scope]
            target=previous['metrics'][scope]
            assign=[(k-(side=='C'))%5 for k in f]
            for key,values in mat.items():
                recipe=final['nested'][s] if key=='nested' else [int(key)]*5
                forecasts=[]
                for j,idx in enumerate(assign):
                    p=sig[s][side][j]
                    args=(blocks[j],p) if stage in 'AB' else (p,)
                    forecasts.append(mod.coords(*args,mod.MENU[recipe[idx]]))
                assert jbytes(forecasts)==jbytes(values)
                rebuilt=slim(test_set(g,forecasts,assign))
                assert jbytes(rebuilt)==jbytes(target[key])
            proof[scope]=dict(frozen=len(mat),result=digest(target),spot=check if side=='C' else 0)
        print(stage,s,'all replays',len(mod.MENU),check,now(),flush=True)
    assert grid_sha(arrays)==final['grid_sha']
    again=select(arrays,mod.MENU,mod.DIAG)
    for k,x in again.items():
        if k!='utc':assert jbytes(x)==jbytes(final[k]),(stage,k)
    storegrid(stage,arrays,True)
    report=dict(utc=now(),initial=sha(folder/'start.json'),lock=sha(folder/'lock.json'),results=sha(folder/'results.json'),
                grid=sha(folder/'grid.g63'),export=sha(folder/'coords.z'),sources=sha(Path(__file__)),
                digest=grid_sha(arrays),retained=proof,fast_reselection=True,checked_spots=sum(i['spot'] for i in proof.values()))
    lock(folder/'replay.json',report)
    print(stage,'verified',report['checked_spots'],now(),flush=True)
def main():
    g,v,t,splits,groups,rec=source()
    blocks=[list(importlib.import_module('ground63').prepare(r['model_output'],r['document_text'])) for r in g]
    for stage in sys.argv[1:]:rerun(stage,g,splits,blocks)
if __name__=='__main__':main()

