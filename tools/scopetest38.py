"""Calibrate child/parent comparisons on development data only.

For document and source exclusion, base and boundary models both use
out-of-fold outputs. Shortening a boundary cannot change the answer label.
"""
from __future__ import annotations
import argparse,json,zlib,time,importlib,re
import numpy as np
from tools.scoreboard38 import data,REPORT,report,concise,export,totals,rates
from tools.channels38 import Sweep
from tools.portable38 import FEATURES
from tools.worlds38 import groups
from tools.readtest38 import include
from tools.probeworld38 import extend
from tools.narrowfit38 import features
from tools import layout38
from spanver.narrow38 import proposals,best,refine,STRATEGY
from spanver.readout38 import predict
from spanver.fact38 import checksum

PROFILES={
    'single':{'val':1.},
    'general':{'val':.40,'authored':.06,'challenge':.17,'workshop':.19,'contrast':.18},
    'cautious':{'val':.565,'authored':.035,'challenge':.19,'workshop':.12,'contrast':.09},
    'broad':{'val':.28,'authored':.09,'challenge':.12,'workshop':.25,'contrast':.26},
}
MARGINS=[-.25,-.18,-.14,-.10,-.065,-.04,-.02,0.,.02,.04,.065,.10,.14,.18,.25,.35,.55,2.]
SOURCES=['authored','challenge','contrast','workshop']
LEVELS=['span','token','answer','candidate']

def getp(name):
    p=FEATURES/('region-'+name+'.z')
    header=json.loads((REPORT/('region-'+name+'-fit.json')).read_bytes())
    assert header['method']=='nested'and not set(header['sources'])&set(SOURCES)
    assert checksum(p)==header['model']and header['features']==checksum('spanver/narrow38.py')
    return header,json.loads(zlib.decompress(p.read_bytes()))

def estimates(names,worlds):
    # Each item is a list of natural intervals and relative improvements.
    data_groups=worlds['train'][0]+worlds['val'][0]
    dev=layout38.load('gold',data_groups)
    blocks={};n=len(worlds['train'][0])
    for name in names:
        spec,model=getp(name)
        archive=FEATURES/('region-'+name+'.npz')
        assert checksum(archive)==spec['predictions']
        with np.load(archive,allow_pickle=False)as z:
            p,c=z['p'],z['c']
            for key in ('train','domain','val'):
                v=z['domain'if key=='domain'else'standard']
                active=dev['K'][p]>=n if key=='val'else dev['K'][p]<n
                w=v[active]
                assert np.isfinite(w).all()
                own=dev['K']-n if key=='val'else dev['K']
                row=blocks.setdefault(key,[dev['D'],own,p[active],c[active],[]])
                assert np.array_equal(row[2],p[active])and np.array_equal(row[3],c[active])
                row[-1].append(w)
        for key in SOURCES:
            rows=worlds[key][0]
            block=features(key,rows,model['language'])
            y=predict(model['model'],block['x'])
            b=blocks.setdefault(key,[block[s]for s in ['D','K','p','c']]+[[]])
            for j,t in enumerate(('D','K','p','c')):assert np.array_equal(b[j],block[t])
            b[-1].append(y)
    return {k:(*v[:-1],np.mean(v[-1],axis=0))for k,v in blocks.items()}

def quality(matrix):
    s,t,a,u,v,w=rates(matrix).T
    return s+.35*t-.51*np.maximum(0,.53-t)-.98*np.maximum(0,u-.36)-.55*np.maximum(0,w-.35)

def base(worlds,study,arm):
    assert re.fullmatch('(fusion|stage|course|mixed|jury)-[-a-z0-9]+',study)
    p=REPORT/(study+'-selection.json')
    meta=json.loads(p.read_bytes())
    reference=json.loads((REPORT/(study+'.json')).read_bytes())
    assert checksum(p)==reference['selection']
    if arm in meta['selected']:arm=meta['selected'][arm]
    assert arm in reference['results']
    rules=meta['options'][arm]['params']
    schema=meta['readouts'];extend(worlds,schema);include(worlds,schema)
    assert meta['engine']in ('fusion','stage','course','mixed','jury')
    lib=importlib.import_module('spanver.'+meta['engine']+'38')
    assert meta['model']==checksum(lib.__file__)
    output={}
    for k,(rows,m,z,halves)in worlds.items():
        output[k]={}
        for h in ('TCM'if k=='train'else'M'):
            boxes=lib.infer(m,z,rules[h])
            if k in reference['results'][arm]:
                assert report(rows,boxes,domains=False)['total']==reference['results'][arm][k][h]['total']
            output[k][h]=boxes
    return output,arm,checksum(p)

def study(tag,study,arm,models):
    tag='scope-'+tag
    start=time.monotonic()
    out=REPORT/(tag+'.json')
    assert not out.exists()
    worlds,f=groups(SOURCES)
    baseline,arm,lock=base(worlds,study,arm)
    detail=estimates(models,worlds)
    print(tag,'data',round(time.monotonic()-start,1),flush=True)
    calibrate=['val']+SOURCES
    scoring={k:Sweep(worlds[k][0],worlds[k][-1])for k in calibrate}
    criteria={p:[]for p in PROFILES}
    configs=[]
    records=[]
    for scope in ('any','substantial','detail'):
        for kind in STRATEGY:
            buffers={}
            for key in calibrate:
                winners=best(*detail[key],kind,scope)
                rows=baseline[key]['M']
                table=scoring[key]
                trials=np.array([table.at(refine(rows,winners,t)) for t in MARGINS])
                halves=[trials[:,ix].sum(1)for ix in worlds[key][-1]]
                buffers[key]=[halves[0],halves[1],sum(halves)]
            for name,weights in PROFILES.items():
                raw=np.array([sum(weights[k]*quality(c[u])for k,c in buffers.items()if k in weights)for u in range(3)])
                raw[2]=.72*raw[2]+.28*np.minimum(raw[0],raw[1])
                smooth=.54*raw+.23*np.column_stack((raw[:,0],raw[:,:-1]))+.23*np.column_stack((raw[:,1:],raw[:,-1]))
                criteria[name].append(smooth)
            records.append({k:[m.tolist()for m in v[:2]]for k,v in buffers.items()})
            configs.append(dict(scope=scope,kind=kind))
    experiments={};selected={}
    for name,curves in criteria.items():
        q=np.array(curves)
        option,j=np.unravel_index(np.argmax(q[:,2,:]),q[:,2,:].shape)
        spec=configs[option]
        key=name+'-'+spec['scope']+'-'+spec['kind']
        selected[name]=key
        cases={}
        for a,t in enumerate('TCM'):
            index=int(np.argmax(q[option,a]))
            cases[t]=dict(**spec,threshold=MARGINS[index])
        counts={}
        for k,l in records[option].items():
            j=MARGINS.index(cases['M']['threshold'])
            counts[k]={'M':totals(np.array(l)[:,j].sum(0))}
        experiments[key]=dict(settings=cases,counts=counts,value=float(q[option,2,int(np.argmax(q[option,2]))]))
    document=dict(tag=tag,study=study,base_arm=arm,base_selection=lock,detectors=models,
        settings=PROFILES,arms=experiments,options=configs,thresholds=MARGINS,raw_halves=records,
        order='option, corpus, half, margin, [span TP FP FN placeholder, token TP FP FN TN, answer TP FP FN TN, candidate TP FP FN TN, outside]. Placeholder zero is not a TN.',
        source=checksum(__file__))
    saved=export(REPORT/(tag+'-selection.json'),document)
    print('locked',saved,flush=True)
    result={}
    for name,ex in experiments.items():
        bundle=result[name]={}
        for k,values in worlds.items():
            record=bundle[k]={}
            for h,boxes in baseline[k].items():
                params=ex['settings'][h]
                winners=best(*detail[k],params['kind'],params['scope'])
                predictions=refine(boxes,winners,params['threshold'])
                stat=report(values[0],predictions,f if k=='train'else None,domains=k in ('train','domain'))
                if k in ex['counts']:assert stat['total']==ex['counts'][k]['M']
                assert all(len(a)==len(b)for a,b in zip(boxes,predictions,strict=True))
                stat['replaced']=sum(p!=q for a,b in zip(boxes,predictions)for p,q in zip(a,b))
                record[h]=stat
        print(name,concise(bundle['train']['M']['total']),bundle['train']['M']['replaced'],
            [round(bundle[k]['M']['total']['span']['f1'],3)for k in ('val','domain',*SOURCES)],flush=True)
    print('done',tag,export(out,dict(tag=tag,results=result,selected=selected,selection=saved)),round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('study')
    p.add_argument('arm')
    p.add_argument('models',nargs='+')
    study(**vars(p.parse_args()))
