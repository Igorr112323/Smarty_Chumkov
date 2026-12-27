"""Match the approved documented open ancestry in the original wave-61 receipt."""
from common63 import *
from continuity63 import source
from common62 import v7,data_keys
from collections import Counter
import importlib.util
GENERATOR='10402e675043fe09ea52a62137c4ad51785ce4d2f44adbcd4b0448755934ff90'
PROOF=Path(os.environ['W61_CODE'])/'proof.json'
def load_generator():
    p=Path(os.environ.get('GENERATOR63',Path(os.environ['OLD_DEV'])/'tools/detector_augmentation.py'))
    assert sha(p)==GENERATOR
    spec=importlib.util.spec_from_file_location('approved_microclaims',p)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj.generate

def keys(r):
    u=data_keys(r)
    if r.get('doc_id') is not None:u.add('id:'+str(r['doc_id']))
    return u

def admission(g,v,t,ix,scheme,k):
    assert sha(PROOF)==read(RUN/'audit/reference.json')['source']
    previous=read(PROOF)[scheme+'.fits']['runs'][k]['source']
    assert previous['scheme']==scheme and previous['k']==k
    ids={g[i]['pair_id'] for i in ix}
    docs={hashlib.sha256(g[i]['document_text'].encode()).hexdigest() for i in ix}
    ban=set().union(*(keys(row) for row in g+v if row['pair_id'] not in ids))
    assert not ban&set().union(*(keys(g[i]) for i in ix))
    keep=[]
    unknown=0
    for r in t:
        source=r['source_dataset']
        if source=='ru_clause_gen_v19':
            if r.get('donor_corpora') or r['spans'] or not r['clean']:
                unknown+=1
                continue
        elif source=='rushallu_style_v26_regenerated':
            if r['source_pair'] not in ids or r['donor_document_sha256'] not in docs:continue
        elif r['pair_id'] not in ids:continue
        if keys(r)&ban:continue
        keep.append(r)
    assert unknown==1218
    lineage=v7.lineage_index(keep)
    assert ids<=lineage.keys() and not ban & set().union(*lineage.values())
    assert v7.digest([r['pair_id'] for r in keep])==previous['ordered']
    aug,info=load_generator()(keep,limit=1400)
    assert all(r['derived_from_pair_id'] in lineage for r in aug)
    safe=[r for r in aug if not ban&keys(r)]
    assert not ban&set().union(*(keys(r) for r in safe))
    meta=dict(scheme=scheme,k=k,gold=len(ix),sources=Counter(r['source_dataset'] for r in keep),
              ordered=v7.digest([r['pair_id'] for r in keep]),generated=info['pairs'],generated_sha=info['sha256'],
              retained=len(safe),used_sha=v7.digest(safe),crossings=0)
    assert all(previous[name]==value for name,value in meta.items()),[name for name,value in meta.items() if previous[name]!=value]
    meta.update(rejected_v19=unknown,proof=sha(PROOF),rules=info['rules'],sources_verified=True)
    return keep+safe,meta

