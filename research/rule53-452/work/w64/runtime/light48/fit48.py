"""Deterministic member-by-member preparation, without any file launches or product timing."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from integrate48 import b,e,s,linked
import packed48,v26,spaces48
PLAN='cde666cfe7a4cd06075fc8fb50a792deddf812893539092948bb23436ac2835f'
ENTRY='spanver/entry63.py'
E2='df8664e0a535644f78a84ef103f3b9bc32e7fbe43d77676cd0d84d50a1159f10'
TRANSFORM='bd0681acb176d167ae2dafd06ac3c804004d1e8ec3402b52c5ad0dcee577dae0'
SHARE='0d7592e8587bf032b47f17b1ce4da6df03067d9269f3daa6ba0c8214482d0bca'
RAW_PRODUCT='0667525a2b941d28a723c8301698656da1e9bb1e112df4e60025ca651827baf6'
PLUGIN='01e84a9c4d82622ee5301c3370786421b6533d3477624d3f7640aa3d849a2e3c'
MUTABLE={s.CODE,s.BRIDGE,v26.FILE,v26.DECODER,ENTRY,s.SUMS,*s.audit.CACHES}
def full_entry(data):
    e.pin(HERE/'plan-c.md',PLAN)
    root=e.HOME/'share51'
    e.pin(root/'share51.py',TRANSFORM)
    assert b.sha(data)==E2==b.wrapper.E2_SOURCE
    sys.path.insert(0,str(root))
    import share51
    assert Path(share51.__file__).resolve()==root/'share51.py'
    fresh=share51.transform(data,'full')
    assert b.sha(fresh)==SHARE and len(fresh)==41385
    return fresh
def adapt(hot,style):
    assert style in ('raw','spaces')
    source=hot[s.CODE]
    assert b.sha(source)==RAW_PRODUCT and b.sha(hot[s.BRIDGE])==PLUGIN
    if style=='raw':
        return hot,dict(source=RAW_PRODUCT,result=RAW_PRODUCT,applied=False,removed=0,gaps=0,reason='original spaces')
    reduced,info=spaces48.compact(source,s.CODE)
    assert spaces48.recover(reduced,info)==source
    if not info['applied']:return hot,info
    caches=s.caches(reduced)
    for k in caches:
        assert caches[k][:8]==hot[k][:8]and caches[k][16:]==hot[k][16:]
    return dict(hot,**{s.CODE:reduced,**caches}),info
def streams(base,changes,previous=None):
    _,old,prior,meta=base
    assert set(changes)==MUTABLE-{s.SUMS}
    start={k:q for k,q in prior.items()if k not in MUTABLE}
    content={**{k:old[k]for k in start},**changes}
    content[s.SUMS]=b.listing(content)
    assert content.keys()==old.keys()and all(old[k]!=content[k]for k in MUTABLE)
    reuse={}if previous is None else previous
    from p4pack64 import stream
    choices={}
    for k in sorted(MUTABLE):
        fingerprint=b.sha(content[k])
        if fingerprint not in reuse:choices[k]=stream(content[k])
    fresh=[k for k in choices if choices[k][1]==8 and len(content[k])>=1500]
    packed=s.encode([content[k]for k in fresh])if fresh else []
    for k,deflated in zip(fresh,packed,strict=True):
        oldbest=choices[k]
        if len(deflated)<oldbest[0]:choices[k]=(len(deflated),8,-1,-1,-1,deflated)
    for k in choices:reuse[b.sha(content[k])]=choices[k]
    bound=len(e.pin(e.ROOT/b.PACKED,e.ZIP))
    for k in sorted(MUTABLE):
        selected=reuse[b.sha(content[k])]
        assert (s.zlib.decompress(selected[-1],-15)if selected[1]==8 else selected[-1])==content[k]
        start[k]=selected
        bound+=selected[0]-prior[k][0]
    report={k:dict(source=b.sha(content[k]),bytes=len(content[k]),packed=start[k][0],method=start[k][1],
                   encoded=b.sha(start[k][-1]))for k in sorted(MUTABLE)}
    return content,start,dict(total=bound,files=report,headroom=600000-bound,reserve=bound<=595904,cap=bound<=600000)
def estimate(tag):
    usage=s.task_limits()
    assert tag.isalnum() and __debug__
    folder='estimates/'+tag+'/'
    assert not (HERE/folder).exists()
    try:
        base=s.baseline()
        prior=base[1]
        hot=linked(base)
        rest={**packed48.physical(),ENTRY:full_entry(prior[ENTRY])}
        shared={}
        options={}
        for style in ('raw','spaces'):
            new,record=adapt(hot,style)
            content,packed,r=streams(base,{**new,**rest},shared)
            r['lexical']=record
            options[style]=r
            e.write(folder+style+'.json',b.receipt(r))
            print(style,r['total'],r['headroom'],record.get('reason'),record['removed'],r['files'][s.CODE],flush=True)
            if r['reserve']:break
        eligible=[n for n,f in options.items()if f['reserve']]
        if not eligible:eligible=[n for n,f in options.items()if f['cap']]
        status=dict(versions={k:v['total']for k,v in options.items()},chosen=eligible[0] if eligible else None,
            plans=[PLAN],estimator=b.shafile(Path(__file__)),spaces=b.shafile(HERE/'spaces48.py'),limits=usage(),
            receipts={k:b.shafile(HERE/folder/(k+'.json')) for k in options})
        e.write(folder+'summary.json',b.receipt(status))
        print(status,flush=True)
    except Exception:
        import traceback
        e.write(folder+'failure.txt',traceback.format_exc().encode('utf8'))
        raise
if __name__=='__main__':estimate(sys.argv[1])
