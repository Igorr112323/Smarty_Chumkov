"""Calibrate risk and localization independently. Every arm is fixed before OOF checking."""
import argparse,time
import numpy as np
from tools.blend38 import get_groups,SOURCES,tune
from tools import layout38
from tools.portable38 import FEATURES
from tools.scoreboard38 import *
from tools.channels38 import Sweep
from spanver.regions38 import WEIGHTS,confidence,proposals
from spanver.fact38 import checksum


def options():
    yield dict(kind='one')
    for fraction in (.50,.68,.83):
        for absolute in (.10,.22,.36):
            yield dict(kind='schedule',lower=absolute,retention=fraction,limit=5)


def fetch(names,groups,weights=None):
    dev,validation,*_=data()
    groups=dict(groups)
    cache={}
    result={}
    for domain,(rows,mat,channels,_)in groups.items():
        is_primary=domain in ('train','domain','val')
        group='gold' if is_primary else domain
        if group not in cache:
            base=layout38.load(group,dev+validation if is_primary else rows)
            cache[group]=base['D'],base['K']
        bounds,owner=cache[group]
        predictions=[]
        for name in names:
            path=FEATURES/('region-'+name+'.npz')
            record=json.loads((REPORT/('region-'+name+'-fit.json')).read_bytes())
            assert checksum(path)==record['predictions']
            with np.load(path)as values:
                if domain=='domain'and 'domain' not in values and record['mass']!=1.:raise ValueError('missing domain holdout')
                k='domain'if domain=='domain'and 'domain'in values else ('standard'if is_primary else domain)
                if k in values:
                    predictions.append(values[k])
                else:
                    # Apply an existing immutable head to an additional, non-fit
                    # corpus. Never fall back on in-fit rows for train or domain.
                    assert not is_primary and domain in ('authored','challenge','contrast','manualval','workshop')
                    assert domain not in record['extra']
                    import zlib
                    from tools.regionfit38 import block
                    from spanver.readout38 import predict
                    params=FEATURES/('region-'+name+'.z')
                    assert checksum(params)==record['model']
                    model=json.loads(zlib.decompress(params.read_bytes()))
                    if record.get('method')=='edge':
                        from tools.edgefit38 import block as edge_features
                        m=edge_features(group,rows,record['variant'],record['hidden'])
                    else:m=block(group,rows,record['view'],record['guard'],record['restricted'])
                    assert m['names']==model['names']and np.array_equal(m['I'],owner)
                    predictions.append(predict(model['model'],m['X']))
        if weights is None:
            pred=np.mean(predictions,axis=0)
        else:
            pred=np.average(predictions,axis=0,weights=weights)
        if is_primary:
            selected=owner>=len(dev)if domain=='val' else owner<len(dev)
            bounds=bounds[selected]
            pred=pred[selected]
            owner=owner[selected]-(len(dev)if domain=='val'else 0)
        assert len(pred)==len(bounds)and np.isfinite(pred).all()and len(rows)==owner[-1]+1
        result[domain]=bounds,owner,pred
    return result


def trial(tag,names,view='top-224',guard=False,extras=('authored','challenge'),weights=None):
    start=time.monotonic()
    groups,f=get_groups(view,list(extras),[],guard,True)
    sub=fetch(names,groups,weights)
    cache={k:Sweep(rows,h)for k,(rows,mat,ch,h)in groups.items()}
    choices=list(options())
    grid=np.arange(.025,.811,.0125).round(5)
    sources={k:v for k,v in SOURCES.items()if k in groups}
    if 'contrast' in groups:sources['contrast']=.30
    sources={k:v/sum(sources.values()) for k,v in sources.items()}
    gates=['self','evidence']+(['hybrid','binary'] if guard else [])
    results={}
    for utility in WEIGHTS:
        cubes={}
        for k in sources:
            sw=cache[k]
            rows,m,z,_=groups[k]
            base=[proposals(*sub[k],utility,opt)for opt in choices]
            delta=np.stack([sw.at(regions)-sw.clean for _,regions in base],axis=1)
            activ=np.stack([(confidence(base[0][0],z,m,name)[None,:]>=grid[:,None]).astype('f8')for name in gates])
            totals_by_part=[]
            for h in sw.halves:
                counts=activ[:,:,h]@delta[h].reshape(len(h),-1).astype('f8')
                counts=counts.reshape(len(gates),len(grid),len(choices),17)+sw.clean[h].sum(0)
                totals_by_part.append(counts)
            cubes[k]=np.stack(totals_by_part).transpose(0,1,3,2,4).astype('i4')
        pool={'balanced':sources,'primary':{'val':1.}}
        if len(sources)==1:pool.pop('balanced')
        for role,w in pool.items():
            fitness,g,j,cuts,summary=tune({k:cubes[k]for k in w},w,grid)
            reg=dict(gate=gates[g],utility=utility,policy=choices[j],threshold=cuts[2])
            results[role+'-'+utility]=dict(score=fitness,selection=summary,cuts=cuts,params=reg)
    chosen={role:max((k for k in results if k.startswith(role)),key=lambda k:results[k]['score'])for role in pool}
    policy=dict(tag=tag,fits=names,view=view,guard=guard,weights=weights,axes=choices,gates=gates,cuts=grid.tolist(),
                selected=chosen,arms=results,script=checksum(__file__),decoder=checksum('spanver/regions38.py'))
    lock=export(REPORT/('geometry-'+tag+'-selection.json'),policy)
    print('lock',lock,chosen,flush=True)
    measured={}
    for arm,record in results.items():
        rule=record['params']
        measurements={}
        for k,(rows,m,z,h) in groups.items():
            raw,regions=proposals(*sub[k],rule['utility'],rule['policy'])
            strength=confidence(raw,z,m,rule['gate'])
            current={}
            for label,t in zip(('T','C','M'),record['cuts']):
                if k!='train'and label!='M':continue
                b=[x if s>=t else []for x,s in zip(regions,strength)]
                cnt=cache[k].at(b)
                overall=totals(cnt.sum(0))
                if k in record['selection']:
                    assert record['selection'][k][label]==overall
                if (arm in chosen.values())or k=='train' and label=='M':
                    if overall!=native(rows,b):raise ValueError('protocol mismatch')
                item=dict(total=overall)
                if k=='train':item['folds']=[totals(cnt[f==ix].sum(0)) for ix in range(5)]
                if k in ('train','domain'):
                    dom=np.array([r['domain']for r in rows])
                    item['domains']={d:totals(cnt[dom==d].sum(0))for d in sorted(set(dom))}
                current[label]=item
            measurements[k]=current
        measured[arm]=measurements
        print(arm,rule['gate'],rule['policy']['kind'],record['cuts'],concise(measurements['train']['M']['total']),
          [round(measurements[q]['M']['total']['span']['f1'],3)for q in ['domain','val',*extras]],flush=True)
    export(REPORT/('geometry-'+tag+'.json'),dict(lock=lock,chosen=chosen,results=measured))
    print('done',tag,round(time.monotonic()-start,2),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('tag')
    ap.add_argument('names',nargs='+')
    ap.add_argument('--extras',nargs='*',default=['authored','challenge'])
    ap.add_argument('--view',default='top-224')
    ap.add_argument('--weights',type=float,nargs='+')
    ap.add_argument('--guard',action='store_true')
    trial(**vars(ap.parse_args()))
