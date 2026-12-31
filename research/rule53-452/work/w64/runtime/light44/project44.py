"""L44. Exact XGN-81 active fields and invariant sources. No evaluation code is imported."""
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
PLAN='e05115d0425376d550d420796132758073c2ae42d6f1f4c96b281ec214177303'
P81=W/'xgn/p81'
EDITS_SHA=F41
NAME={'L44':'XGN-81'}
RECIPE={'L44':[0,0,0,1,2,0,0]}
CORE={'L44':W/'xgn/core/spanver'}
MODULE={'L44':'xgn64'}
FULL={'L44':W/'xgn/models/XGN-81.json'}
FULL_SHA={'L44':'742520203bc8352afc708950733f0c3527ff7e20476f9be6a3a89f9b0a216147'}
ACTIVE_SHA={'L44':'724c23034fce68a9cfe607acd1b3defdbd55315b95b1884a33b2db91defb10ce'}
NO_LF='4076c2d9072a72ab05b6c8980afc67fa9a125eb852aee0ac59d12209d359a1ae'
GATE='d931ff4ebf7d85d3409cd349c2a387cb5018bcb1c3fdc45e6f612c2d44fbf15b'
SRC={'L44':{**parent.SRC['L38'],'xgn64.py':'b0f84b03ccc72c959fa09bc2ae94ff491de9338088e7dbd929b0ecfb0610700f','slot64.py':'1acd64f552d9b274cfb38cba835bdb4a3e0870eff2c91514c96a978d8cfaa6ea'}}
REFERENCE={'L44':('light43','L43','XGJ-799','6bce9a361b6802e91699ed984b602cad910f7239db9522a96cf2189993bc00db','d75a8ea381ace2b84e32f48062c3e0dc4a51aafb3e3278685f8579979cb21576','6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3')}
ANCHORS={
    'plan.md':prior.PLAN,
    'adapter43.py':'817f32312a567298fb625b4e97ced2a86c09bfcfec61cda886efe4bc09497ddf',
    'build43.py':'29f3c7ccb29888c8ee69958694e3b15ea9fb2209ad1556eaf2da602592d7ea12',
    'audit-main/summary.json':'0215f66e1d61ece6bd7a16c37b737c921d2f07a93f1916d962a579811a0638f8',
    'edges/edge.json':'ec35fea7c804343e27dbb889466acf6752ae69f89c64a6c6b2a597b4ba248920',
    'compliance/envelopes.json':'05b7b74bd938878c9b031921c7e777b16e9d7f1b6751f6da2288106aeba01140',
    'decisions/summary.json':'0f3f53d71e73fd6668edb0336f83d59de9e6837f536560937aaeeb4c4bef7658'}
TRANSPORT={'plan.md':'52d9910977bb37718af3062fca3c86a876ef1568c8479305682cb7cb849bf2a6',
    'xgn81.py':'c84367f43bd331e473bc087144c716e0d0f1ff2e121ec3ab0d17ed6d20c64dac',
    'project81.py':'654e87174732d919780b783844e2b97550dba1a4f55c1671742adfa8e699fd2c',
    'projections.json':'7255ad24a9b0b3633e227ba2f1def416843a15f477b29cdc2377b9f4c5b0d614',
    'tested.json':'22d24f3996955b4f58c7610bcd77a24d19425affe22a76ea5c17886a19bd5fb4',
    'active/full.json':ACTIVE_SHA['L44'],'projection-XGN-81.json':ACTIVE_SHA['L44']}
def require():
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    prior.require()
    parent.require()
    assert b.shafile(HERE/'plan.md')==PLAN
    assert all(b.shafile(OLD/k)==v for k,v in ANCHORS.items())
    assert all(b.shafile(P81/k)==v for k,v in TRANSPORT.items())
    root=CORE['L44']
    assert {p.name:b.shafile(p)for p in root.glob('*.py')}==SRC['L44']
    for key in ('xgn64.py','slot64.py'):assert b.shafile(W/'xgn'/key)==SRC['L44'][key]
    assert b.shafile(FULL['L44'])==FULL_SHA['L44']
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
    if mode not in NAME or type(source)!=dict or source.get('recipe')!=RECIPE[mode] or exact_json(source['recipe'])!=exact_json(RECIPE[mode]):
        raise ValueError('Expected signed XGN-81 recipe')
    prior_data={k:v for k,v in source.items()if k!='witness'}
    prior_data['recipe']=parent.RECIPE['L38']
    before,note=parent.project('L38',prior_data)
    w=source.get('witness')
    if not (type(w)is list and len(w)==3 and all(type(m)is list and len(m)==2 and all(type(x)is list and len(x)==2 for x in m)for m in w)):
        raise ValueError('Expected witness dimensions 3 x 2 x 2')
    gate=w[0][0][0]
    if not (type(gate)is list and len(gate)==3 and all(type(row)is list and len(row)==44 and all(type(v)is float and math.isfinite(v)for v in row)for row in gate)
            and all(v>0 for v in gate[1])):
        raise ValueError('Expected three finite XGN-81 vectors with positive scale')
    if set(before)&{'gate81'}:raise ValueError('Unexpected duplicate gate')
    current=dict(sorted(dict(before,recipe=RECIPE[mode],gate81=gate).items()))
    rest=copy.deepcopy(w)
    rest[0][0][0]=None
    oldsha=checksum(prior_data)
    note.update(full=checksum(source),active=checksum(current),recipe=RECIPE[mode],head=NAME[mode],xgj_parent=oldsha)
    note['retained'].update(gate81=checksum(gate),recipe=checksum(RECIPE[mode]))
    note['omitted'].update(witness_except_gate81=checksum(rest))
    rest[0][0][0]=current['gate81']
    restored=dict(sorted(dict(prior_data,witness=rest,recipe=current['recipe']).items()))
    assert exact_json(restored)==exact_json(source)
    return current,note
def active(mode):
    require()
    data=b.read(FULL[mode])
    raw=json.loads(data)
    assert exact_json(raw)==data
    result,note=project(mode,raw)
    assert note['full']==FULL_SHA[mode] and note['active']==ACTIVE_SHA[mode]
    assert note['xgj_parent']==parent.FULL_SHA['L38']
    assert exact_json(result)==b.json_bytes(result)==b.read(P81/'active/full.json')==b.read(P81/'projection-XGN-81.json')
    assert b.sha(exact_json(result)[:-1])==NO_LF and b.sha(exact_json(result['gate81'])[:-1])==GATE
    xgj=dict(result,recipe=parent.RECIPE['L38'])
    xgj.pop('gate81')
    assert exact_json(xgj)==b.read(W/'transport799/active/full.json')
    return result,note
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    active_data,info=active('L44')
    print('L44',len(exact_json(active_data)),info['active'],GATE,usage(),flush=True)
