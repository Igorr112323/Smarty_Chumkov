"""Reproduce approved open folds on a code-only sparse copy.

A prior integrity receipt proves registry isolation for precisely these bytes.
This replays the two public assignments and checks the previous receipt. No
protected text, labels, fingerprints, or acceptance setup is required here.
"""
from common63 import *
from tools.training_registry import load_registry
from common62 import data_keys, val_components, v7, PLAN as OLD_PLAN, PINS
CHECKPOINT='d2768bcba4c6e1ea8e17606cc1329770dee97b3b8a291049732af38a0c56e7f5'
def isolation():
    p=Path(os.environ.get('ISOLATION63', RUN/'audit/isolation.json'))
    assert sha(p)==CHECKPOINT
    info=read(p)
    assert info['protocol_version']=='1.0.0' and info['plan']==OLD_PLAN==sha(ROOT/'tools/wave62/plan.md')
    assert info['pins']==PINS
    for f in ('data/frozen_manifest.json','spanver/evaluate.py','spanver/protocol_candidates.py',
              'tools/data_quality.py','tools/rule39.py','tools/rule53.py'):
        assert sha(ROOT/f)==info['pins'][f]
    assert info['isolation']==dict(opaque_role_count=2,protected_pair_or_document_or_ancestor_hits=0,
                                  protected_texts_or_labels_opened=False)
    return info

def source():
    if not __debug__:raise RuntimeError('assertions required')
    import sklearn,scipy,joblib,threadpoolctl
    from sklearn.model_selection import GroupKFold
    receipt=isolation()
    versions=[sys.version.split()[0],*[m.__version__ for m in (np,scipy,sklearn,joblib,threadpoolctl)]]
    assert versions==receipt['versions'],versions
    assert {k:os.environ.get(k) for k in receipt['env']}==receipt['env']
    rows,v,prov=load_registry(Path(os.environ['OLD_DEV'])/'out/data',root=ROOT,with_provenance=True)
    assert prov==receipt['receipt']
    g=[r for r in rows if r['source_dataset'] in {'gold_v3','mfava_train_v3'}]
    assert (len(rows),len(g),len(v))==(2584,551,150)
    assert (sum(len(r['spans']) for r in g),sum(len(r['spans']) for r in v))==(213,49)
    assert not set().union(*(data_keys(r) for r in v)) & set().union(*(data_keys(r) for r in rows))
    assert len(val_components(v))==receipt['val_components']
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
    return g,v,rows,splits,groups,receipt

def validate():
    import tempfile
    g,v,t,f,groups,receipt=source()
    for s in 'ABCDEF':
        start=read(RUN/s/'start.json')
        assert start['plan']==plan(s)
        assert all(sha(CODE/key)==value for key,value in start['files'].items())
        sel=read(RUN/s/'lock.json')
        assert sel['training']==sha(RUN/s/'training.json')
        assert sel['start']==sha(RUN/s/'start.json')
        assert read(RUN/s/'results.json')['lock']==sha(RUN/s/'lock.json')
        assert read(RUN/s/'training.json')['schemes']==receipt['schemes']
    tmp=Path(tempfile.gettempdir())
    assert tmp.resolve()==Path(os.environ['TEMP']).resolve()
    with tempfile.TemporaryDirectory(dir=tmp) as folder:
        assert Path(folder).parent==tmp
        print('temporary root',tmp,flush=True)
    print('continuity',ROOT,RUN,len(g),len(v),len(t),receipt['schemes'],flush=True)
    lock(RUN/'continuation.json',dict(utc=now(),protocol_version='1.0.0',verified_plans='ABCDEF',
        isolation=CHECKPOINT,schemes=receipt['schemes'],registry=receipt['receipt'],temporary_root=str(tmp),
        code=sha(Path(__file__)),recomputed=['train-val disjointness','sources','graph','fold disjointness','assignment checksums'],
        inherited='prior opaque isolation receipt bound to exact training hashes'))
if __name__=='__main__':validate()
