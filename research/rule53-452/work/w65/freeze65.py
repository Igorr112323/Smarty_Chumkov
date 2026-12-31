"""Bind the selected pipeline, both portable builds, full proof and pre-registered checks before testing."""
from verifyrelease65b import *
import verifyrelease65b as verified
from fractions import Fraction as Fr
Q65=U/'qualification'
FILE65=Path(__file__).resolve()
REG65='3dc5446001acda4de11735faeb0945e70a5f43c3f433cacc61eadf85e5312105'
CONTROLLER_SHA='c1efa188eb6e59249cebcccd6f01cadca8d1eb36451c1b2fa9a64a1e51194639'
ABI65={'3.10.11':'3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','3.12.14':'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'}
def examined():
    assert sha(Q65/'registration.json')==REG65
    plan=read(Q65/'registration.json')
    assert plan['plan']==sha(Q65/'plan.md') and plan['base']==PLAN
    for n,h in plan['inputs'].items():assert sha(U/n)==h,n
    assert sha(U/'functional/controller.json')==CONTROLLER_SHA
    for n,p in [('3.10.11',Path(os.environ['PY10'])),('3.12.14',Path(sys.executable)),('3.12.14',U/'cp312/tools/python.exe')]:
        assert sha(p)==ABI65[n]
    assert sha(U/'cp312/members.json')==read(U/'cp312/complete.json')['manifest']
    return plan
def digest_files(keys):
    out={}
    for n in keys:
        p=U/n
        assert p.resolve()==p and U in p.parents and p.is_file()
        out[n]=sha(p)
    return out
def portable(tag,pin):
    assert re.fullmatch(r'i[a-z0-9]+',tag)
    outer=U/'package/integrated'/tag
    assert sha(outer/'complete.json')==pin
    system=read(outer/'complete.json');r=system['receipt']
    assert sha(outer/'start.json')==system['start']
    for k in (2,1):
        box=outer/('copy-'+str(k))
        assert read(box/'receipt.json')==r
        for name,key in [('spanver-0.2.3+rule53.zip','zip'),('members.json','members'),('approval.json','approved')]:
            assert sha(box/name)==r[key]
        files=read(box/'members.json')
        same={p.relative_to(box/'expanded').as_posix():sha(p)for p in (box/'expanded').rglob('*')if p.is_file()}
        assert files==same
    assert sha(outer/'copy-2/receipt.json')==sha(box/'receipt.json')
    source=r['recipe']
    assert source['method']=='rule53-vessel-2' and source['semantic'] and source['fold']=='full'
    choice,proof=pinned('vessel')
    assert choice['params']==source['settings'] and source['route']==r['mode']
    assert source['extension']==sha(U/'release65.py') and sha(box/'expanded/SHA256SUMS.txt')==r['manifest']
    assert source['settings'][1]==source['core_fixed']==source['core_index']
    mod,info=get_weights('full',{})
    verified.inputs(box,source,mod,info)
    return box,r,proof
def native(box,tag,sign,r):
    assert re.fullmatch('[a-z0-9-]+',tag)
    location=U/'native'/('run-'+tag)
    assert sha(location/'complete.json')==sign
    e=read(location/'complete.json')
    assert e['name']==r['recipe']['method'] and e['zip']==r['zip']
    assert sha(box/'receipt.json')==e['zip_receipt'] and e['manifest']==r['manifest']
    assert e['identical_rebuild'] and e['inspected_both'] and e['code_identity'] and e['resource_identity']
    assert e['exe_pass'] and e['zip_pass']
    assert e['file']=='spanver-0.2.3.exe' and e['exe']==e['second']==sha(location/e['file'])
    assert e['exe_bytes']==(location/e['file']).stat().st_size<=9000000
    for k in (1,2):assert sha(location/('build-'+str(k))/'dist/spanver.exe')==e['exe']
    return dict(registered=sign,name=e['file'],exe=e['exe'],bytes=e['exe_bytes'],tag=tag,
                path=(location/e['file']).relative_to(U).as_posix(),admission=e['admission'])
def grade(items):
    records={}
    for name in ('rule53-vessel-2','rule53-vessel-nested'):
        for s in SCHEMES:
            series=items[name][s+'.T']
            assert len(series['folds'])==5 and series['pairs']==551
            raw=series['total']
            assert raw==list(map(sum,zip(*series['folds'],strict=True)))
            x=Fr(2*raw[8],2*raw[8]+raw[9]+raw[10]);f=Fr(raw[13],raw[13]+raw[15])
            records[name+'/'+s]=dict(iou=str(x),fpr=str(f),meets=x>Fr(93,250) and f<=Fr(2,5))
    return records
def evidence(folder,digestin,archive,synthetic,core):
    assert re.fullmatch('[a-z0-9]+',folder)
    root=U/'package/proof'/folder
    assert sha(root/'complete.json')==digestin
    result=read(root/'complete.json')
    assert result['family']=='vessel' and len(result['folds'])==10 and result['raw']==4408 and result['integrated']==8816
    assert result['comparisons']==80 and result['mean_max']<=1.e-10
    assert sha(root/'start.json')==result['source']
    assert read(root/'start.json')['params']==core
    assert sha(U/'authored/a1/complete.json')==synthetic
    smoke=read(U/'authored/a1/complete.json')
    assert smoke['comparison']['different']==0 and smoke['count']==763 and smoke['authored_only']
    assert read(U/'authored/entry.json')['boxes'][-1]==archive
    for label,hashcode in result['folds'].items():
        assert sha(root/label/'complete.json')==hashcode
    return result
def lock(tag,build,exe,exeh,transfer,transferhash,synthetic,complete,ind):
    plan=examined()
    folder,r,proof=portable(tag,build)
    transfer_record=evidence(transfer,transferhash,build,synthetic,proof)
    deployed=native(folder,exe,exeh,r) if exe!='none' else None
    sub=U/'vessel/a1'
    assert sha(sub/'complete.json')==complete
    data=read(sub/'complete.json')
    assert data['selection']==sha(sub/'choice.json')==r['recipe']['history']
    path='deliveryaudit/vessel-a1-'+complete[:12]+'-pinned.json'
    assert sha(U/path)==ind
    review=read(U/path)
    assert review['result']=='verified_aggregates' and review['chain']['complete']==complete
    assert review['chain']['lock']==sha(sub.parent/'lock.json') and review['chain']['schedule']==sha(sub/'schedule.json')
    for scheme in ('v7','gkf'):assert data['bootstrap'][scheme]==sha(sub/('intervals-'+scheme+'.json'))
    for n,h in data['files'].items():assert sha(O/'vessel/a1'/n)==h
    spec=read(Q65/'entry.json')
    assert spec['program']==sha(FILE65) and spec['registration']==REG65
    assert spec['programs']==digest_files(spec['programs']) and spec['zip']==r['zip']
    assert spec['args']==[tag,build,exe,exeh,transfer,transferhash,synthetic,complete,ind]
    gate=grade(data['methods'])
    body=dict(schema='release65-v1',utc=now(),registration=REG65,entry=sha(Q65/'entry.json'),program=sha(FILE65),
        cohort=read(sub.parent/'lock.json'),lock=sha(sub.parent/'lock.json'),decision=data['selection'],closed=complete,independent=ind,
        intervals=data['bootstrap'],tables=data['files'],method=r['recipe']['method'],folder=folder.relative_to(U).as_posix(),
        schedule=sha(sub/'schedule.json'),zip_sha256=r['zip'],zip_bytes=r['bytes'],approval=r['approved'],
        artifact=build,receipt_sha256=sha(folder/'receipt.json'),members=r['members'],manifest=r['manifest'],deployed=deployed,
        recipe=r['recipe'],technical_comparisons=transfer_record['comparisons'],transfer=transferhash,synthetic=synthetic,
        python_sha256=ABI65,training_cutoffs=gate,training_criterion_met=all(x['meets']for x in gate.values()),
        external_permission=False,official_val=False,official_m7=False,held=False,ci=False,acceptance=False)
    seal=once(Q65/'release.json',body)
    print('Locked',seal,gate,now(),flush=True)
    d=dict(schema='D65-frozen-v1',utc=now(),decision_sha256=seal,method=body['method'],box=body['folder'],
          zip_sha256=r['zip'],receipt_sha256=body['receipt_sha256'],controller_sha256=CONTROLLER_SHA,python_sha256=ABI65)
    print('Functional',once(U/'functional/frozen.json',d),now(),flush=True)
if __name__=='__main__':lock(*sys.argv[1:])
