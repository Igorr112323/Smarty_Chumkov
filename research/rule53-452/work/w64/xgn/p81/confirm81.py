"""Two independent CPython checks with recoverable per-version receipts."""
import sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope81 import *

def main():
    assert sys.version_info[:3]==(3,12,14) and sys.argv[1:] in (['test'],['check'])
    start=identity();mode=sys.argv[1]
    assert read('recovered.json')==dict(projections=sha('projections.json'),start=start,recovered=11,all_equal=True)
    assert sha('projection-XGN-81.json')==read('projections.json')['rows']['full']['active']
    if mode=='test':
        assert sys.flags.isolated and sys.flags.no_site
    else:
        tested=read('tested.json')
        assert tested['start']==start and tested['projections']==sha('projections.json')
        for key,stamp in tested['proofs'].items():assert sha('test-'+key+'.json')==stamp
    payload=None
    results={};receipts={}
    for key,path in zip(RUNTIME,(os.environ['PY10'],sys.executable),strict=True):
        name=mode+'-'+key+'.json'
        if not (D/name).exists():
            if mode=='check' and payload is None:
                sys.path.insert(0,str(W))
                from data64 import source_train
                g,none,_,splits,groups,_=source_train()
                assert len(g)==551 and len(groups)==533 and none==[] and all(row['split']=='train' for row in g)
                assert splits==read(N/'local/fold-indices.json')['splits']
                payload=enc(dict(pairs=[[row['document_text'],row['model_output']] for row in g],splits=splits))
            process=subprocess.run([path,'-I','-B','-S','-X','utf8',str(D/'check81.py'),mode],
                    cwd=D,input=payload or b'',stdout=subprocess.PIPE,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            proof=json.loads(process.stdout)
            assert proof['python']==key and proof['mode']==mode
            save(name,proof)
        proof=read(name)
        assert proof['python']==key and proof['mode']==mode
        assert proof['start']==start and proof['projections']==sha('projections.json')
        if mode=='test':
            assert set(proof['models'])==set(TAGS)
            assert proof['thresholds']==56 and proof['long_signals']==4 and proof['ties']>=1
            assert all(t['cases']==22 and t['checks']['vectors']>0 for t in proof['models'].values())
        else:
            assert proof['equal']==proof['old_equal']==2204 and proof['numbers']==416720
            assert set(proof['folds'])==set(TAGS)-{'full'}
            assert set(proof['panels'])=={'v7.C','v7.T','gkf.C','gkf.T'}
            for scope,row in proof['panels'].items():
                metric=read(N/'results.json')['metrics'][scope]
                assert row['coordinates']==metric['81']['coords'] and row['previous']==metric['5']['coords']
                assert row['equal']==row['parent_equal']==551 and row['tokens']==20836
        receipts[key]=sha(name);results[key]={k:v for k,v in proof.items() if k!='python'}
        print('Confirmed',mode,key,receipts[key],flush=True)
    a,b=results.values()
    assert a==b
    common=dict(start=start,projections=sha('projections.json'),proofs=receipts,weights=sha('projection-XGN-81.json'),
                cross_version=True,trained=False,source=sha(Path(__file__)))
    if mode=='test':
        h=save('tested.json',dict(common,synthetic_only=True,models=len(a['models']),thresholds=a['thresholds'],
                cases=sum(t['cases'] for t in a['models'].values()),signals=a['long_signals']))
    else:
        h=save('complete.json',dict(common,open_train_only=True,recovered=sha('recovered.json'),
            tested=sha('tested.json'),fit_complete=sha(N/'complete.json'),original=sha(N/'results.json'),
            matched_per_python=a['equal'],matched_parent_per_python=a['old_equal'],numbers_per_python=a['numbers'],
            same_coordinates=True,same_features=True,admission=False))
    print('XGN-81',mode,h,flush=True)
if __name__=='__main__':main()
