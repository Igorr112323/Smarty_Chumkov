"""Test a transfer policy that requires a separately supported proposition to localize."""
import argparse,time
from tools.blend38 import get_groups,tune,SOURCES
from tools.scoreboard38 import *
from tools.channels38 import Sweep
from spanver.anchors38 import stack,risk,stage,decode,infer
from spanver.fact38 import checksum

def variants():
    yield dict(style='whole',anchor=1.,margin=.0,minimum=.5)
    for style in ('single','multi','strong','together','open'):
        for anchor in (.44,.63,.77,.90,.96):
            for margin,cut in ((.12,.49),(.24,.44),(.40,.52)):
                yield dict(style=style,anchor=anchor,margin=margin,minimum=cut)


def grid_score(m,z,sw,heuristic,shapes,gates,grid):
    series=stack(m,z)
    act=np.stack([(risk(m,z,series,g)[None,:]>=grid[:,None]).astype('f8')for g in gates])
    loc=stage(m,z,series,heuristic)
    delta=np.stack([sw.at(decode(m,z,series,loc,**spec))-sw.clean for spec in shapes],axis=1)
    folds=[]
    for h in sw.halves:
        counts=act[:,:,h]@delta[h].reshape(len(h),-1).astype('f8')
        counts=counts.reshape(len(gates),len(grid),len(shapes),17)+sw.clean[h].sum(0)
        folds.append(counts)
    return np.stack(folds).transpose(0,1,3,2,4).astype('i4')


def run(tag,extras,linguistic):
    start=time.monotonic()
    heads=['origin','edit'] if linguistic else []
    groups,f=get_groups('top-224n',extras,heads,True,linguistic)
    cache={k:Sweep(rows,h)for k,(rows,mat,ch,h)in groups.items()}
    sources={k:v for k,v in SOURCES.items()if k in groups}
    weighted={k:v/sum(sources.values())for k,v in sources.items()}
    grid=np.arange(.29,.76,.01).round(5)
    gates=['document','half','strict','corroborated','union','verify']+(['linguistic']if heads else [])
    shapes=list(variants())
    choices={}
    for method in ('hybrid','evidence','sensitive','facts'):
        cub={k:grid_score(groups[k][1],groups[k][2],cache[k],method,shapes,gates,grid)for k in sources}
        for label,w in [('primary',{'val':1.}),('balanced',weighted)]:
            fitness,g,j,cuts,known=tune({k:cub[k]for k in w},w,grid)
            policy=dict(heuristic=method,gate=gates[g],shape=shapes[j],threshold=cuts[2])
            choices[label+'-'+method]=dict(fitness=fitness,cuts=cuts,selection=known,policy=policy)
    chosen={role:max((k for k in choices if k.startswith(role)),key=lambda k:choices[k]['fitness'])for role in ['primary','balanced']}
    lock=export(REPORT/(tag+'-selection.json'),dict(tag=tag,selected=chosen,arms=choices,gates=gates,shapes=shapes,
        experts=heads,extras=extras,grid=grid.tolist(),code=checksum(__file__),decoder=checksum('spanver/anchors38.py')))
    print('locked',chosen,lock,flush=True)
    measured={}
    for label,current in choices.items():
        record={}
        for k,(rows,m,z,h)in groups.items():
            entry={}
            for cut,t in zip('TCM',current['cuts']):
                if k!='train' and cut!='M':continue
                policy={**current['policy'],'threshold':t}
                strength,boxes=infer(m,z,policy)
                stats=report(rows,boxes,f if k=='train'else None,domains=k in ('domain','train'),check=k=='train'or label in chosen.values())
                if k in current['selection']:assert stats['total']==current['selection'][k][cut]
                entry[cut]=stats
            record[k]=entry
        measured[label]=record
        print(label,current['policy'],concise(record['train']['M']['total']),
            [round(record[k]['M']['total']['span']['f1'],4)for k in ['val',*extras]],flush=True)
    export(REPORT/(tag+'.json'),dict(tag=tag,lock=lock,chosen=chosen,results=measured))
    print('done',round(time.monotonic()-start,2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--extras',nargs='*',default=['authored'])
    p.add_argument('--linguistic',action='store_true')
    run(**vars(p.parse_args()))
