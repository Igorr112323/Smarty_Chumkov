"""L47. Exact XGP-196 active fields and invariant sources. No evaluation code is imported."""
from pathlib import Path
import copy,math,json,sys
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
OLD=HOME/'light43'
LEGACY=HOME/'light38'
sys.path[:0]=[str(HERE),str(OLD),str(LEGACY),str(HOME)]
import adapter43 as prior
import adapter38 as parent
from adapter38 import b,exact_json,one,section,EDITS,TEST_SHA
from adapter43 import AUTH,F29,F41,TEST29
PLAN='5cb09adc41e2f77a92916b195f9d706b7a33a0fb5be7fc6ba5a7e3eb8d36ddac'
ACTIVE_PATH=W/'qualification/port47/active/full.json'
NAME={'L47':'XGP-196'}
RECIPE={'L47':[0,0,1,0,1,1,2,0]}
CORE={'L47':W/'xgp/core/spanver'}
MODULE={'L47':'xgp64'}
FULL={'L47':W/'xgp/models/XGP-196.json'}
FULL_SHA={'L47':'c0e65e575ff7c189c1a40578f83b868b425ddad3c0295ee3a3991a4de3797c0e'}
GATE='b01a14e05d9af135fe485bcc261999bdeae28a9b6b2aa41c06cb8144d96d70bd'
ACTIVE_SHA={'L47':'d3f39b345b827c6764d03c4bc85fb918be05a05735506c1da885fe0ab9297b7f'}
NO_LF='97bcf2e4b54cf3cb75cf0ea5d61ae34cb0acdcb12a0d52a6ca1fa7de64c1d0d5'
SRC={'L47':{**parent.SRC['L38'],'xgp64.py':'f0b1d777fd6dfb093f8fbcdb7dccdc9859efeda6f78a43330549854b00b32755'}}
REFERENCE={'L47':('light43','L43','XGJ-799','6bce9a361b6802e91699ed984b602cad910f7239db9522a96cf2189993bc00db','d75a8ea381ace2b84e32f48062c3e0dc4a51aafb3e3278685f8579979cb21576','6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3')}
ANCHORS={
    'plan.md':prior.PLAN,
    'adapter43.py':'817f32312a567298fb625b4e97ced2a86c09bfcfec61cda886efe4bc09497ddf',
    'build43.py':'29f3c7ccb29888c8ee69958694e3b15ea9fb2209ad1556eaf2da602592d7ea12',
    'audit-main/summary.json':'0215f66e1d61ece6bd7a16c37b737c921d2f07a93f1916d962a579811a0638f8',
    'edges/edge.json':'ec35fea7c804343e27dbb889466acf6752ae69f89c64a6c6b2a597b4ba248920',
    'compliance/envelopes.json':'05b7b74bd938878c9b031921c7e777b16e9d7f1b6751f6da2288106aeba01140',
    'decisions/summary.json':'0f3f53d71e73fd6668edb0336f83d59de9e6837f536560937aaeeb4c4bef7658'}
TRANSPORT={'qualification/port47/active/full.json':ACTIVE_SHA['L47'],
    'xgp/xgp64.py':SRC['L47']['xgp64.py']}
def require():
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    prior.require()
    parent.require()
    assert b.shafile(HERE/'plan.md')==PLAN
    assert all(b.shafile(OLD/k)==v for k,v in ANCHORS.items())
    assert all(b.shafile(W/k)==v for k,v in TRANSPORT.items())
    root=CORE['L47']
    assert {p.name:b.shafile(p)for p in root.glob('*.py')}==SRC['L47']
    assert b.shafile(FULL['L47'])==FULL_SHA['L47']
    text=b.read(root/'xgp64.py').decode()
    for line in ('BASE=(1,2,1,1,2,0)','assert BASE==j.menu64()[799]',
        'controls=basic+(j.decide_one(old,BASE),)','old=controls[5-base]',
        'if mode!=0 and eta<-PRICE[v]:return ()','elif mode==2 or eta<=PRICE[v]:return ()',
        'if not possible or len(original)!=1:return controls,None'):
        assert text.count(line)==1
def origin(mode):
    import compactexe64 as exe
    require()
    lab,k,name,pin,h,act=REFERENCE[mode]
    selected=json.loads(b.read(OLD/'first/L43/selected.json'))
    root=OLD/selected['path']
    assert root==OLD/'first'/k/'product'/name/k/'standard'
    assert b.shafile(root/b.PACKED)==pin==selected['sha256']
    assert b.shafile(root/'receipt.json')==h==selected['receipt']
    assert selected['checked'] and selected['deterministic'] and selected['shell']['files_ok']==86
    meta=exe.validate(root,pin)
    assert meta['l43']['edits']==F41 and meta['l41']['edits']==F41
    assert meta['reduction']['active']==act and meta['reduction']['recipe']==parent.RECIPE['L38']
    assert meta['plugin']['spanver/plugin64.py']=='4983a0609428215d580e79a49a69472edd32cd793147eb18245df183aee2b47b'
    assert meta['product']=='ce907b7e36a1e0672392bba80c00a72eb66144fe99185b1c06f752bb3dd47de8'
    return root,meta
def checksum(value):return b.sha(exact_json(value))
def project(mode,source):
    if mode not in NAME or type(source) is not dict or source.get('recipe')!=RECIPE[mode] or exact_json(source['recipe'])!=exact_json(RECIPE[mode]):
        raise ValueError('Expected signed XGP-196 recipe')
    matrix=source.get('bidirectional')
    if not (type(matrix) is list and len(matrix)==3 and all(type(k)is list and len(k)==3 for k in matrix)):
        raise ValueError('Expected three directions and three heads')
    head=matrix[0][1]
    if not (type(head)is list and len(head)==3 and type(head[2])is list and len(head[2])==3):
        raise ValueError('Expected direction head shape')
    gate=[head[0],head[1],head[2][0]]
    if not (all(type(row)is list and len(row)==46 and all(type(v)is float and math.isfinite(v) for v in row)for row in gate)
            and all(v>0 for v in gate[1])):
        raise ValueError('Expected three finite vectors and positive scales')
    base={k:v for k,v in source.items()if k!='bidirectional'}
    base['recipe']=parent.RECIPE['L38']
    old,note=parent.project('L38',base)
    assert 'gate196'not in old
    active=dict(sorted(dict(old,recipe=source['recipe'],gate196=gate).items()))
    note.update(full=checksum(source),active=checksum(active),recipe=RECIPE[mode],head=NAME[mode],xgj_parent=checksum(base))
    note['retained'].update(recipe=checksum(source['recipe']),gate196=checksum(gate))
    rest=copy.deepcopy(matrix)
    root=rest[0][1]
    root[0],root[1],root[2][0]=None,None,None
    note['omitted'].update(bidirectional_except_gate196=checksum(rest))
    root[0],root[1],root[2][0]=active['gate196']
    restored=dict(sorted(dict(base,bidirectional=rest,recipe=source['recipe']).items()))
    assert exact_json(restored)==exact_json(source)
    return active,note
def active(mode):
    require()
    raw=b.read(FULL[mode])
    full=json.loads(raw)
    assert exact_json(full)==raw and b.sha(raw)==FULL_SHA[mode]
    values,note=project(mode,full)
    assert note['xgj_parent']==parent.FULL_SHA['L38']
    assert note['full']==FULL_SHA[mode] and note['active']==ACTIVE_SHA[mode]
    assert exact_json(values)==b.json_bytes(values)==b.read(ACTIVE_PATH)
    assert b.sha(exact_json(values)[:-1])==NO_LF and len(exact_json(values)[:-1])==74439
    assert b.sha(exact_json(values['gate196'])[:-1])==GATE
    j=dict(values,recipe=parent.RECIPE['L38'])
    j.pop('gate196')
    assert exact_json(j)==b.read(W/'transport799/active/full.json')
    return values,note
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    x,info=active('L47')
    print('L47',len(exact_json(x)),info['active'],GATE,usage(),flush=True)
