"""Open training registry only. Requires the approved frozen training hashes.
No training script should call a helper that materialises any other split.
"""
import os,sys,json,collections,hashlib
from pathlib import Path
FOLDER=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(os.environ['WORK63'])/'code'))
import continuity63 as c
from tools import training_registry as registry
from common63 import ROOT, role, sha, lock, now
from common62 import data_keys,v7
import numpy as np

def source_train():
    if not __debug__:raise RuntimeError('Python assertions required')
    import sklearn,scipy,joblib,threadpoolctl
    from sklearn.model_selection import GroupKFold
    receipt=c.isolation()
    versions=[sys.version.split()[0],*[m.__version__ for m in (np,scipy,sklearn,joblib,threadpoolctl)]]
    assert versions==receipt['versions'],versions
    assert {k:os.environ.get(k) for k in receipt['env']}==receipt['env']
    freeze,approval=registry.load_approved_freeze(root=ROOT)
    approved=receipt['receipt']
    assert all(approved[k]==v for k,v in approval.items())
    path=Path(os.environ['OLD_DEV'])/'out/data'
    manifest=registry._object(path/'manifest.json')
    assert sha(path/'manifest.json')==approved['registry_manifest_sha256']
    assert manifest['all_pass'] is True and freeze['version']==manifest['version']
    rolefile='train.jsonl'
    file=registry._regular_file(path/rolefile)
    assert sha(file)==approved['training_data_sha256'][rolefile]==manifest['outputs'][rolefile]['sha256']==freeze['outputs'][rolefile]['sha256']
    with file.open(encoding='utf8') as f:
        rows=[json.loads(t,object_pairs_hook=registry._unique_object,parse_constant=registry._invalid_constant) for t in f if t.strip()]
    assert all(isinstance(r,dict) and r['split']=='train' for r in rows)
    assert collections.Counter(r['source_dataset'] for r in rows)==receipt['training_sources']
    g=[r for r in rows if r['source_dataset'] in {'gold_v3','mfava_train_v3'}]
    assert (len(rows),len(g),sum(len(r['spans']) for r in g))==(2584,551,213)
    graph=v7.nested_graph(g,seed=20261203)
    groups=graph['source_component_indices']
    assert len(groups)==533==receipt['components']
    ids=np.zeros(len(g),int)
    alt=ids.copy()
    for idx,inds in enumerate(groups):ids[inds]=idx
    for k,(_,ix) in enumerate(GroupKFold(5).split(ids,groups=ids)):alt[ix]=k
    splits={'v7':[graph['outer_assignment'][r['pair_id']] for r in g],'gkf':alt.tolist()}
    keys=[data_keys(r) for r in g]
    for s,f in splits.items():
        checked=dict(sha256=v7.digest(dict(zip([r['pair_id'] for r in g],f))),
                     sizes=[f.count(i) for i in range(5)],fold_intersections=0)
        assert checked==receipt['schemes'][s]
        assert all(len({f[i] for i in cluster})==1 for cluster in groups)
        for k in range(5):
            aa,cc,tt=[set().union(*(keys[i] for i in idx)) for idx in role(f,k)]
            assert not (aa&cc or aa&tt or cc&tt)
    return g,[],rows,splits,groups,receipt

def register():
    g,none,t,f,groups,receipt=source_train()
    assert none==[]
    log=dict(utc=now(),version='64.1',base='735172a0af234c1379d8635ccd96041cb58d3e12',
        base_plan=sha(FOLDER/'plan.md'),loader=sha(Path(__file__)),registry=receipt['receipt']['training_data_sha256']['train.jsonl'],
        predecessor_receipt=c.CHECKPOINT,read_splits=['train'],trainer=receipt['versions'],
        rows=len(t),core=len(g),components=len(groups),positive=sum(bool(r['spans']) for r in g),
        gold=sum(len(r['spans']) for r in g),schemes=receipt['schemes'],checked_pairs_of_partitions=30,
        thresholds={'answer':4096,'document':65536},
        above_threshold=sum(len(r['model_output'])>4096 or len(r['document_text'])>65536 for r in g),
        limits={field:max(len(r[field]) for r in g) for field in ['document_text','model_output']},evaluators={p:sha(ROOT/p) for p in ('tools/rule39.py','tools/rule53.py','spanver/evaluate.py','spanver/protocol_candidates.py','tools/training_registry.py')})
    rec=lock(FOLDER/'registration.json',log)
    print('Validated train only.',json.dumps(rec,ensure_ascii=False))
if __name__=='__main__':register()
