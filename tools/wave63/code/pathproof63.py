"""Recalculate the tables comparing all earlier control paths with the corresponding full products."""
from pathlib import Path
import sys,re
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import (
    read,ensure,listed,digest,sat,sha,raw,filehash,csvbytes,add,ok,check_totals,long,SCHEMES,WEB,CAL,ORIGIN,PY)
REG='1f45b740aa48f99813b5958c2559e1174b481aa1e6cb36a0f0e5825bf80dc73d'
LABELS={'base':['raw','p0_N'],'D':['D-P-25858'],'Q':['Q-18651'],'E2':['Q-18651']}
GROUPS=tuple(s+str(j) for s in SCHEMES for j in range(5))
OLD=['oldref/'+s+'.fits.json' for s in ['v7','gkf','full']]+['oldrun/D/training_P.json','oldrun/D/training_P_full.json']
def longrows(meta,array):
    for row in long(meta,array):
        alt=row['level'] in ('one','iou')
        row['alt_f1_target']='>=1/2' if alt else None
        row['alt_f1_pass']=2*row['f1_numerator']>=row['f1_denominator'] and row['f1_denominator']>0 if alt else None
        yield row
def anchored(ev,src,path):
    spec=ensure(path/'registration.json',REG)
    assert filehash(path/'plan.md')==spec['plan']
    for name,val in spec['source'].items():assert filehash(listed(src/'code',name))==val
    for name,val in spec['inputs'].items():
        if name in OLD:assert filehash(listed(path,name))==val
        elif name=='audit/isolation.json':assert read(ev/'audit/open.json')['receipt_file']==val
        elif listed(ev,name).is_file():assert filehash(listed(ev,name))==val
    prior=read(ev/'audit/reference.json')
    assert prior['source']==spec['old']['proof.json']
    assert read(ev/'audit/open.json')['approved']['tools/rule53.py']==spec['old']['rule53.py']
    assert spec['archives']['base']==ORIGIN==read(ev/'audit/baseline.json')['sha256']
    assert spec['archives']['D']==read(ev/'audit/replay62.json')['package']
    assert spec['archives']['Q']=='65d73bcebef1cf9aea93c21d5161e291e99d1c301cd5b18b3f0e85dc19a33707'
    assert spec['archives']['E2']=='6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa'
    env=read(ev/'audit/environmentF.json')
    assert spec['python']==[env['python310_exe'],env['python312_exe']]
    for name in SCHEMES+('full',):
        hist=read(path/'oldref'/(name+'.fits.json'))
        assert prior['training'][name]==dict(fits=len(hist['runs']),sha=hist['sha'],twice=True,reproduced=True)
        for fold in hist['runs']: assert len(fold['repeats'])==2 and fold['repeats'][0]==fold['repeats'][1]
    for name in ['training_P','training_P_full']:
        fn='oldrun/D/'+name+'.json'
        assert read(ev/'audit/replica62.json')['hashes'][name]['fresh']==spec['inputs'][fn]
        doc=read(path/fn)
        assert doc['source']==spec['dcode'] and doc['folds']==spec['schemes']
    full=read(path/'full.json')
    origin=full['base']
    archived=read(path/'oldref/full.fits.json')['runs'][0]['repeats'][0]
    assert origin['refit']==archived['model'] and origin['fast']==archived['by_part']['fast']
    assert origin['lengths']==[52,52,52,47]
    assert origin['D1']=='ff6abe1a8b23d808461ba7453464d6ee98771260f6295ae6bbd1c94e2b5c979e'
    assert origin['gate']=='2ad43c11c77a74248e283ccbb12dfdb2e7ab7acce812f0d074ab69beefbeabb9'
    assert full['D']['archive']==spec['archives']['D']
    fullF=next(q for q in read(path/'oldrun/D/training_P_full.json')['fits'] if q['code']=='F')
    assert full['D']['model']==fullF['sha256']==spec['inputs']['oldrun/D/full_P_F.b85']
    assert full['D']['theta']==digest(fullF['language']['theta'])
    assert full['D']['payload']=='0d0dabce48ef1bed63a36b50fb1d6ddbef12ddc4f6d5c2566d256d3ad776dc66'
    assert full['Q']==full['E2'] and full['Q']['payload']=='c4f423bdf6770f60173b84e69f80e45d4490629fa8a34c813f8b377cc5d87513'
    fit=read(path/'fit.json')
    launch=ensure(path/'start.json',fit['start'])
    assert fit['reg']==launch['reg']==REG and launch['program']==filehash(src/'code/pathfit63.py')
    assert launch['versions']==list(PY) and fit['original']==filehash(path/'full.json')
    assert all(fit[n]==0 for n in ['validation_calls','acceptance_calls','semantic_calls','measured_predictions'])
    assert sorted(fit['fits'])==sorted(GROUPS)
    records=read(path/'oldrun/D/training_P.json')['fits']
    assert len(records)==20
    parameters=[]
    for key in GROUPS:
        s,j=key[:-1],int(key[-1])
        item=ensure(path/'fit'/(key+'.json'),fit['fits'][key])
        assert item['key']==key and item['start']==fit['start'] and item['full']==fit['original']
        sizes=spec['schemes'][s]['sizes']
        assert item['sizes']==[551-sizes[j]-sizes[(j+1)%5],sizes[(j+1)%5],sizes[j]]
        assert item['components']==533 and item['assignments']==spec['schemes'][s]['sha256']
        assert item['rejects']==1218 and item['ancestors']==0
        sat([spec['utc'],launch['utc'],item['utc'],fit['utc']])
        archive=read(path/'oldref'/(s+'.fits.json'))['runs'][j]
        assert archive['source']==item['source'] and archive['repeats'][0]==item['all_61']
        assert item['source']['crossings']==0 and item['source']['gold']==item['sizes'][0]
        assert item['source']['k']==j and item['source']['scheme']==s
        assert set(item['all_61']['by_part'])=={'D1','gate','fast','style','answer','local','token'}
        for c in 'EF':
            row=next(f for f in records if (f['scheme'],f['fold'],f['code'])==(s,j,c))
            assert row['sha256']==item['models'][c] and row['index_sha']==item['train']
            assert digest(row['language']['theta'])==item['attention']
        q=read(ev/'Q/training.json')['training'][key]
        a=read(ev/'A/training.json')['training'][key]
        assert item['theta']==q['theta']==digest(a['theta']) and item['train']==a['fit_rows']==q['index']
        assert a['sha']==q['parent'] and q['n_pairs']==item['sizes'][0]
        parameters.append(dict(scheme=s,fold=j,A=item['sizes'][0],C=item['sizes'][1],T=item['sizes'][2],
           groups=533,crossings=item['ancestors'],unproven_donors_excluded=item['rejects'],
           candidates=item['source']['candidates'],positive=item['source']['positive'],
           design=item['source']['design'],complete61=item['all_61']['model'],**item['all_61']['by_part'],
           attention_D=item['attention'],D_E=item['models']['E'],D_F=item['models']['F'],Q_theta=item['theta'],
           repeat61=True,repeat62=True,repeatQ=True,source='fit/'+key+'.json'))
    assert len({m['Q_theta'] for m in parameters})==10
    return spec,fit,parameters
def verify_outputs(ev,src,path,folder):
    spec,fit,params=anchored(ev,src,path)
    final=read(folder/'complete.json')
    entry=ensure(folder/'start.json',final['start'])
    assert entry['reg']==REG and entry['estimates']==LABELS and entry['runtimes']==list(PY)
    assert entry['training']==filehash(path/'fit.json') and entry['program']==filehash(src/'code/pathfull63.py')
    assert entry['worker']==filehash(src/'code/pathchild63.py')
    assert not any(final[n] for n in ('val_calls','semantic_calls','protected_calls','selection'))
    assert final['product_calls']==17632 and final['comparisons']==22040
    assert set(final['reports'])==set(SCHEMES)
    jobs=[]
    metrics=[]
    comparisons=[]
    histogram=[]
    seen=defaultdict(dict)
    for s in SCHEMES:
        doc=ensure(folder/(s+'.json'),final['reports'][s])
        assert doc['scope']==s and doc['start']==final['start'] and len(doc['runs'])==5
        for j in range(5):
            key=s+str(j)
            fitted=read(path/'fit'/(key+'.json'))
            q=folder/key
            log=ensure(q/'complete.json',doc['runs'][key])
            assert log['fold']==key and log['training']==fit['fits'][key] and log['start']==final['start']
            assert set(log['receipts'])=={stage+'-'+ver for stage in LABELS for ver in PY}
            hashes={}
            pairs=sum(fitted['sizes'][1:])
            for stage in LABELS:
                for ver in PY:
                    alias=stage+'-'+ver
                    z=ensure(q/(alias+'.json'),log['receipts'][alias])
                    sat([fit['utc'],entry['utc'],z['utc'],log['utc'],doc['utc'],final['utc']])
                    assert z['training']==fit['fits'][key] and z['start']==final['start']
                    assert z['version']==ver and z['executable']==spec['python'][PY.index(ver)]
                    assert z['count']==pairs==sum(z['paths'].values())
                    layout=z['layout']
                    assert layout['web']==WEB and layout['calibration']==CAL
                    assert layout['archive']==spec['archives'][stage] and layout['manifest']==z['manifest']
                    if stage=='base':
                        assert layout['fast']==fitted['all_61']['by_part']['fast']==layout['changed']['fast.json']
                        assert layout['model']==layout['changed']['spanver/ranker_weights.json']
                        assert 'fast.json' in z['files'] and not any(k.endswith('.py') for k in layout['changed'])
                    else:
                        n='spanver/compact'+('62' if stage=='D' else '63')+'.dat'
                        assert n in z['files'] and layout['model']==layout['changed'][n]
                        assert set(layout['changed'])=={n,('spanver/release62.py' if stage=='D' else 'spanver/product.py')}
                    assert set(z['side'])=={'C','T'}
                    hashes[alias]=z['hash']
                    for side,ix in [('C',1),('T',2)]:
                        assert set(z['side'][side])==set(LABELS[stage])
                        for label,item in z['side'][side].items():
                            assert item['n']==fitted['sizes'][ix] and item['assigned']==fitted[side.lower()]
                            assert (item['different']==0)==(item['coords']==item['ref'])
                            seen[s,side,stage,ver,label][j]=item
                    jobs.append(dict(scheme=s,fold=j,stage=stage,python=ver,calls=pairs,
                         files=' '.join(z['files']),model=layout['model'],fast=layout['fast'],
                         archive=layout['archive'],fold_manifest=layout['manifest'],response_sha=z['hash'],
                         source=key+'/'+alias+'.json'))
                    for route,n in sorted(z['paths'].items()):
                        assert type(n)==int and n>0
                        histogram.append(dict(scheme=s,fold=j,stage=stage,python=ver,path=route,count=n))
            assert set(log['comparisons'])=={*PY,*LABELS}
            for nm,comp in sorted(log['comparisons'].items()):
                who=[part+'-'+nm for part in ('Q','E2')] if nm in PY else [nm+'-'+v for v in PY]
                assert [comp['first'],comp['second']]==[hashes[w] for w in who]
                assert (comp['different']==0)==(comp['first']==comp['second'])
                assert comp['n']==pairs and all(0<=comp[t]<=comp['different']<=pairs for t in ['spans','risk','share'])
                comparisons.append(dict(scheme=s,fold=j,left=who[0],right=who[1],**comp))
        proofs=doc['proofs']
        assert len(proofs)==20 and doc['same']==sum(a['same'] for a in proofs)
        ids=set()
        for x in proofs:
            stage,ver,name,side=(x[z] for z in ['stage','version','name','side'])
            idx=(s,side,stage,ver,name)
            assert idx not in ids
            ids.add(idx)
            scope=s+'.'+side
            ref=(read(ev/'Q/results.json')['metrics'][scope]['18651'] if name=='Q-18651'
                 else read(ev/'certificates/controls.json')['metrics'][scope][name])
            assert x['earlier']==ref and x['same']==(x['measured']==ref)
            data=x['measured']
            assert len(seen[idx])==5 and len(data['folds'])==5 and x['rows']==551
            assert x['different']==sum(a['different'] for a in seen[idx].values())
            assert (data['coords']==ref['coords'])==(x['different']==0)
            assert data['total']==add(data['folds']) and data['passed_folds']==sum(map(ok,data['folds']))
            for j,val in enumerate([*data['folds'],data['total']]):
                part=seen[idx].get(j)
                size=part['n'] if part else 551
                changes=part['different'] if part else x['different']
                assert check_totals(val,size)
                if part:assert part['spans']==val[4]+val[5]==val[8]+val[9]
                earlier=ref['folds'][j] if part else ref['total']
                if changes==0:assert val==earlier
                info=dict(scheme=s,side=side,fold=j if part else 'all',stage=stage,python=ver,name=name,
                           n=size,changed_pairs=changes,counters_identical=earlier==val,
                           current=part['coords'] if part else data['coords'],recorded=part['ref'] if part else ref['coords'],
                           source=s+'.json')
                metrics.extend(longrows(info,val))
    assert len(jobs)==80 and len(comparisons)==60 and len(metrics)==1440
    assert sum(v['calls'] for v in jobs)==sum(v['count'] for v in histogram)==final['product_calls']
    assert sum(v['n'] for v in metrics if v['fold']=='all' and v['level']=='coverage')==final['comparisons']
    return {'paths-training.csv':params,'paths-products.csv':jobs,'paths-comparison.csv':comparisons,
            'paths-metrics.csv':metrics,'paths-routing.csv':histogram}
def pipelines(ev,src):
    path=ev/'reconciliation'
    return verify_outputs(ev,src,path,path/'suite')
def publish(cmd):
    from collect63 import w,k,ev,copy,put,forbidden
    site=w/'publication/reconciliation'
    path=w.parent/'paths63-01'
    folder=path/'suite-01'
    target=ev/'reconciliation'
    def inputs():
        yield site,'plan.md','plan.md'
        yield site,'registration.json','registration.json'
        for src in OLD:yield w,src,src
        for src in ['fit.json','start.json','full.json',*('fit/'+x+'.json' for x in GROUPS)]:
            yield path,src,src
    def output():
        for z in ['start','complete','v7','gkf']:
            yield folder,z+'.json','suite/'+z+'.json'
        for group in GROUPS:
            for name in ['complete',*(stage+'-'+ver for stage in LABELS for ver in PY)]:
                src=group+'/'+name+'.json'
                yield folder,src,'suite/'+src
    def emit(records):
        for root,old,new in records:
            p=listed(root,old)
            assert p.suffix in ('.json','.md')
            data=p.read_bytes()
            assert not any(t in data for t in forbidden) and b'Users' not in data
            copy(p,listed(target,new))
    assert sha((site/'registration.json').read_bytes())==REG
    emit(inputs())
    if cmd=='anchors':
        print('Checked refit receipts',len(anchored(ev,w,target)[2]))
        return
    for label in GROUPS:
        record=read(path/'fit'/(label+'.json'))
        assert record['parameters']==filehash(path/'params'/(label+'.z'))
        for stage in LABELS:
            material=folder/label/stage
            for ver in PY:
                item=stage+'-'+ver
                log=read(folder/label/(item+'.json'))
                z=folder/label/(item+'.z')
                assert filehash(z)==log['response']
                from zlib import decompress
                import json
                assert digest(json.loads(decompress(z.read_bytes()))['outputs'])==log['hash']
                assert filehash(material/'OOF-SHA256.txt')==log['manifest']
                for rule in (material/'OOF-SHA256.txt').read_text('ascii').splitlines():
                    h,p=rule.split('  ',1)
                    assert filehash(listed(material,p))==h
    out=verify_outputs(ev,w,target,folder)
    for n,rows in out.items():print(n,len(rows))
    metrics=[r for r in out['paths-metrics.csv'] if r['fold']=='all' and r['level']=='coverage']
    changes=sum(r['changed_pairs'] for r in metrics)
    pp=sum(r['different'] for r in out['paths-comparison.csv'])
    print('Pairs with changed coordinates',changes,'field comparisons with differences',pp)
    if cmd=='install':
        emit(output())
        assert pipelines(ev,w)==out
        for name,records in out.items():put(k/'tables'/name,csvbytes(records))
        copy(Path(__file__),k/'tools'/Path(__file__).name)
        print('Product comparison verified',filehash(folder/'complete.json'))
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['anchors'],['audit'],['install'])
    publish(sys.argv[1])
