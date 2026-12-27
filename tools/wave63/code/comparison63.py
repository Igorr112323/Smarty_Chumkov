"""Read-only attribution of the training difference. No fit, no threshold selection."""
from common63 import *
import subprocess, importlib.util
from spanver.claims import candidate_spans
from spanver.evaluate import iou
from collections import Counter
from functools import lru_cache

def masses(rows):
    # Same weights as train_detector_ranker.train_rows, without extracting
    # features, fitting a model or importing any legacy data loader.
    pos=[]
    neg=[]
    for p in rows:
        pool=candidate_spans(p['model_output'])
        w=(.35 if p['source_dataset']=='approved-train-derived-microclaims' else 1.)/math.sqrt(max(1,len(pool)))
        for start,end,_ in pool:
            hit=any(iou(start,end,s['start'],s['end'])>=.5 for s in p['spans'])
            (pos if hit else neg).append(w*4 if hit else w)
    pm=math.fsum(pos)
    nm=math.fsum(neg)
    return dict(positive=len(pos),negative=len(neg),positive_weight=pm,negative_weight=nm,log_ratio=math.log(pm/nm))

def compare():
    g,v,t,folds,_,iso=source()
    prev=Path(os.environ['W61_CODE'])
    tmp=Path(os.environ['W60_TMP'])
    orig=read(prev/'proof.json')
    train=read(RUN/'audit/reference.json')
    assert sha(tmp/'freeze.json')==sha(prev/'freeze.json')
    paths=['audit','full.fits','v7.fits','gkf.fits','tests','train.features','v7.C.score','gkf.C.score','val.features','val.score']
    for key in paths:assert read(tmp/(key+'.json'))==orig[key],key
    full=read(tmp/'full.fits.json')
    assert full['sha']==sha(tmp/'model.json.z')==sha(prev/'model.json.z')
    for s in ('v7','gkf','full'):
        q=read(tmp/(s+'.fits.json'))
        assert all(x['repeats'][0]==x['repeats'][1] and not x['source']['crossings'] for x in q['runs'])
        assert q['sha']==train['training'][s]['sha']
        if s!='full':assert sha(tmp/(s+'.pred.z'))==q['sha']
    for key in ['isolation','reference','baseline']:
        a=read(RUN/f'audit/{key}.json');b=read(Path(os.environ['BASE62'])/f'evidence/{key}.json')
        assert set(a)==set(b)
        assert all(a[k]==b[k] for k in a if k!='utc')
    with np.load(tmp/'val.npz',allow_pickle=False) as z:
        arrays=[z[k] for k in ('idx','diff','table')]
    report=read(tmp/'val.score.json')
    assert [hashlib.sha256(x.tobytes()).hexdigest() for x in arrays]==report['values']
    codes=read(tmp/'freeze.json')['selection']['validation']
    assert digest(codes)==report['config_sha']
    ref=read(prev/'counters.json')['summary']['val']
    val={}
    for k,row in zip(codes,arrays[2][arrays[0]].sum(1),strict=True):
        assert tuple(row[:24])==tuple(n or 0 for n in ref[k]['counts'][:24])
        val[k]=list(map(int,row[:25]))
    fullmodel=unpack(tmp/'model.json.z')
    z=read(ROOT/'spanver/ranker_weights.json')
    before=z['candidate']
    after=fullmodel['D1']
    a=z['pair']
    b=fullmodel['gate']
    dif=dict(historical_model=sha(ROOT/'spanver/ranker_weights.json'),refit_export=full['sha'],
             historical_D1=digest(before),historical_gate=digest(a),fresh_D1=digest(after),fresh_gate=digest(b),
             refit=full['runs'][0],initial=[before['baseline'],after['baseline']],
             trees_equal=sum(t==u for t,u in zip(before['trees'],after['trees'],strict=True)),
             tree_count=len(before['trees']),n=len(a['w']),
             gate_equal={k:sum(x==y for x,y in zip(a[k],b[k],strict=True)) for k in ('w','mu','sd')})
    # Read one pinned, stateless augmentation module from the earlier source
    # if absent from the sparse checkout. No application of trained models.
    gen=ROOT/'tools/detector_augmentation.py'
    if not gen.is_file():gen=Path(os.environ['OLD_DEV'])/'tools/detector_augmentation.py'
    raw=gen.read_bytes().replace(b'\r\n',b'\n')
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='786d83543a61232e2ff5490991543d7b72087206'
    spec=importlib.util.spec_from_file_location('augment_audit',gen)
    aug=importlib.util.module_from_spec(spec);spec.loader.exec_module(aug)
    old_aug,historical=aug.generate(t)
    assert historical['sha256']==z['training']['augmentation_sha256']
    keep=[p for p in t if p['source_dataset']!='ru_clause_gen_v19' or
          (not p.get('donor_corpora') and not p['spans'] and p['clean'])]
    proposed,newer=aug.generate(keep)
    assert newer['sha256']==dif['refit']['source']['generated_sha']
    pairs=[t+old_aug,keep+proposed]
    for j,pop in enumerate(pairs):
        block=masses(pop)
        assert abs(block['log_ratio']-dif['initial'][j])<1.e-12,(block,dif['initial'])
        dif[['old_mass','new_mass'][j]]=block
    dif['available']=dict(registry=len(t),retained=len(keep),excluded=len(t)-len(keep),
                          source=Counter(p['source_dataset'] for p in t),old=historical,new=newer,
                          historical_registry=z['training']['training_data_sha256'])
    rec=dict(utc=now(),protocol_version='1.0.0',differences=dif,freeze=sha(tmp/'freeze.json'),
             fits=train['training'],proof=sha(prev/'proof.json'),matched=paths,
             val61=val,proof61=report,scripts=sha(Path(__file__)))
    lock(RUN/'audit/comparison.json',rec)
    print(dif['trees_equal'],dif['gate_equal'],dif['old_mass'],dif['new_mass'])
    print('validation refit',val['p0_N'],now())
if __name__=='__main__':compare()

