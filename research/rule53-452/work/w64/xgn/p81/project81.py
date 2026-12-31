"""One-to-one partition of XGN parameters into an active JSON and an omitted archive."""
import sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope81 import *
assert sys.flags.no_site and sys.flags.isolated and sys.version_info[:3]==(3,12,14)
DIRECT=('theta','conditional','hist','whole','tables')
def partition(source):
    rest=copy.deepcopy(source)
    recipe=rest.pop('recipe',None)
    assert recipe in (None,RECIPE)
    active={k:rest.pop(k) for k in DIRECT}
    active['heads']={k:rest['heads'].pop(k) for k in ('E','H','R')}
    active['forest']={'W':rest['forest'].pop('W')}
    rank,heads=rest['locator'][1]
    assert len(rest['locator'])==2 and len(heads)==2
    active['locator']=[None,[rank,[None,heads[1]]]]
    rest['locator'][1][0]=None;heads[1]=None
    assert len(rest['xz'])==5
    active['xz']=[None,rest['xz'][1],None,None,None];rest['xz'][1]=None
    mu,inv,rows=rest['letters'][2]
    assert len(rows)==3 and len(mu)==len(inv)==32 and len(rest['letters'])==3
    active['letters']=[mu,inv,rows[:2]]
    rest['letters'][2]=[None,None,[None,None,rows[2]]]
    assert len(rest['witness'])==3 and all(len(m)==2 and all(len(p)==2 for p in m) for m in rest['witness'])
    gate=rest['witness'][0][0][0]
    assert len(gate)==3 and all(len(seq)==44 and all(type(v) is float and math.isfinite(v) for v in seq) for seq in gate)
    assert all(v>0 for v in gate[1])
    rest['witness'][0][0][0]=None
    active.update(gate81=gate,recipe=RECIPE)
    return active,dict(contains_recipe=bool(recipe),residual=rest)
def restore(active,omitted):
    """Restore all original typed JSON values. No other copy of the weights is needed."""
    remain=copy.deepcopy(active)
    assert remain.pop('recipe')==RECIPE
    out=copy.deepcopy(omitted['residual'])
    if omitted['contains_recipe']:out['recipe']=RECIPE
    for key in DIRECT:
        assert key not in out
        out[key]=remain.pop(key)
    for key in ('heads','forest'):
        assert not set(out[key])&set(remain[key])
        out[key].update(remain.pop(key))
    loc=remain.pop('locator')
    assert loc[0] is None and loc[1][1][0] is None
    assert out['locator'][1][0] is out['locator'][1][1][1] is None
    out['locator'][1][0]=loc[1][0]
    out['locator'][1][1][1]=loc[1][1][1]
    xz=remain.pop('xz')
    assert all(v is None for j,v in enumerate(xz) if j!=1) and out['xz'][1] is None
    out['xz'][1]=xz[1]
    mu,inv,et=remain.pop('letters')
    assert out['letters'][2][:2]==[None,None] and out['letters'][2][2][:2]==[None,None]
    out['letters'][2]=[mu,inv,et+[out['letters'][2][2][2]]]
    assert out['witness'][0][0][0] is None
    out['witness'][0][0][0]=remain.pop('gate81')
    assert not remain
    return out
def recover(tag):
    assert tag in TAGS
    row=read('projections.json')['rows'][tag]
    f=D/'active'/(tag+'.json');q=D/'inactive'/(tag+'.json.z')
    assert sha(f)==row['active'] and sha(q)==row['residual']
    raw=zlib.decompress(q.read_bytes())
    assert blob(raw)==row['residual_raw']
    restored=restore(read(f),json.loads(raw))
    assert filehash(restored)==row['original']
    return restored
def main():
    assert sys.argv[1:]==['project']
    start=identity()
    source=read(N/'training.json')['folds'];source['full']=read(N/'full.json')['complete_train']
    assert set(source)==set(TAGS)
    previous=read(W/'transport799/projections.json')['rows']
    rows={}
    for tag in TAGS:
        full=tag=='full'
        path=N/'models'/(tag+'.json')
        record=source[tag];jrecord=previous[tag]
        assert record==read(N/'progress'/(tag+'.json')) and record['twice']
        assert sha(path)==record['sha256']
        raw=read(path)
        assert filehash(raw)==sha(path)
        old=dict(raw);old.pop('witness')
        assert filehash(old)==record['details']['sha_xgj']==sha(W/'xgj/models'/(tag+'.json'))
        assert filehash(dict(old,recipe=OLD))==jrecord['full']
        data=read(N/'models/XGN-81.json') if full else raw
        if full:assert filehash(dict(raw,recipe=RECIPE))==sha(N/'models/XGN-81.json')
        active,omitted=partition(data)
        assert filehash(restore(active,omitted))==filehash(data)
        prev=dict(active,recipe=OLD);prev.pop('gate81')
        parent=W/'transport799/active'/(tag+'.json')
        assert prev==read(parent) and filehash(prev)==jrecord['active']==sha(parent)
        gate=active['gate81']
        assert digest(gate)==record['details']['conditional']['training'][0][0]['gate']['coeff']
        raw_omit=enc(omitted)+b'\n'
        q=save_bytes('inactive/'+tag+'.json.z',zlib.compress(raw_omit,9))
        dest='active/'+tag+'.json';h=save(dest,active)
        if full:assert save('projection-XGN-81.json',active)==h
        body=(D/dest).read_bytes()
        rows[tag]=dict(original=filehash(data),raw=sha(path),parent=jrecord['active'],active=h,
                       without_lf=digest(active),bytes=len(body),deflate9=len(zlib.compress(body,9)),
                       gate81=digest(gate),nonzero=sum(x!=0. for x in gate[2]),
                       residual=q,residual_raw=blob(raw_omit),has_recipe=full)
    assert len({r['active'] for r in rows.values()})==len({r['gate81'] for r in rows.values()})==11
    script=sha(Path(__file__))
    manifest=save('projections.json',dict(start=start,script=script,source='XGN-81',recipe=RECIPE,
                 parent='XGJ-799',rows=rows,training=False,reversible=True,active_keys=sorted(active)))
    for tag in TAGS:
        v=recover(tag)
        if tag=='full':assert filehash(v)==sha(N/'models/XGN-81.json')
        v.pop('recipe',None)
        assert filehash(v)==sha(N/'models'/(tag+'.json'))
    checksum=save('recovered.json',dict(projections=manifest,start=start,recovered=11,all_equal=True))
    print('XGN-81 projected',manifest,checksum,rows['full'])
if __name__=='__main__':main()
