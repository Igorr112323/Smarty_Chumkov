"""Independent artifact-to-training provenance ledger from preexisting aggregate receipts."""
from evidence65 import *
import zipfile
PROVEN='ab0a139ff83d8f1065a444727b708540586496062efdb3e06224ecef7b4db925'
TRAIN=O/'training'
ABI={'3.10.11':'3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','3.12.14':'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'}
WEB='8d7047fcecc16031d78cb6dfb12e517ed0390e9c8ca1bd9dc75a685a037ca1a2'
FORMER='c438f81691a315b6d4b566551167ad4233018070415a33bfaf120241438ae7bd'
NAME='spanver-0.2.3+rule53.zip'
def ledger():
    a=read(TRAIN/'verified.json',PROVEN)
    for n,h in a['files'].items():check(TRAIN/n,h)
    rows=list(csv.DictReader((TRAIN/'weights.csv').read_text(encoding='utf-8-sig').splitlines()))
    assert len(rows)==11 and rows[-1]==a['canonical_full']
    check(F/'work/repo/spanver/web.py',WEB)
    return {r['label']:r for r in rows}
def archive(box,pin,trained,label,mode,signature):
    info=read(box/'receipt.json',pin)
    recipe=info['recipe']
    assert digest(recipe)==info['config'] and info['web']==WEB and recipe['fold']==label
    members=read(box/'members.json',info['members'])
    check(box/'approval.json',info['approved'])
    check(box/NAME,info['zip'])
    assert len(members)==info['files'] and info['bytes']==(box/NAME).stat().st_size
    assert info['code']==members['spanver/product.py'] and WEB==members['spanver/web.py']
    assert members['spanver/rule53.py']==info['active_config'] and info['manifest']==members['SHA256SUMS.txt']
    assert members['spanver/context65.zlib']==recipe['scales']['context65']
    assert members['spanver/ranker_weights.json']==recipe['ranker']
    assert members['spanver/share_calibration.json']=='865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9'
    assert recipe['history']==signature
    expected=dict(fast='fast',gate='gate',D1='D1',model='seven_parts_canonical',active_weights='gfit_active',
                  credit_weights='credit_weights',ridge_weights='ridge_weights')
    steps=['context_fit','credit_fit','ridge_fit']
    family=recipe['family']
    assert family in ('review','vessel')
    includes_ridge='ridge/borders65.py' in read(U/family/'portable.json')['modules']
    assert includes_ridge==(family=='vessel')
    if family=='review':
        assert all(k not in recipe for k in ('ridge_fit','ridge_active','ridge_weights'))
        del expected['ridge_weights'];steps.remove('ridge_fit')
    else:assert 'ridge_active' in recipe
    for field,stored in expected.items():assert recipe[field]==trained[label][stored],(label,field)
    for step in steps:
        directory={'context_fit':'gfit','ridge_fit':'ridge','credit_fit':'credit'}[step]
        check(U/directory/'a1/complete.json',recipe[step])
    with zipfile.ZipFile(box/NAME)as z:
        assert len(z.namelist())==len(members) and set(z.namelist())==set(members)
        for name,h in members.items():
            assert not any(k in name.lower()for k in ('/dataset/','/artifacts/','/fixtures/','held','splits.json','.jsonl','.parquet','/train.','/val.','.pyc'))
            assert name in ('README.txt','SHA256SUMS.txt')or re.fullmatch(r'spanver/[A-Za-z0-9_/.-]+\.(?:py|zlib|json)',name)
            assert '..' not in name and hash_bytes(z.read(name))==h
        cfg=json.loads(z.read('spanver/ranker_weights.json'))
        assert digest(cfg['candidate'])==trained[label]['D1'] and digest(cfg['pair'])==trained[label]['gate']
        hashes=z.read('SHA256SUMS.txt').decode('ascii').splitlines()
        assert len(hashes)==len(members)-1
        assert {n:h for h,n in [line.split('  ',1)for line in hashes]}=={n:h for n,h in members.items()if n!='SHA256SUMS.txt'}
    if recipe['family']=='vessel':
        assert recipe['semantic'] and recipe['scales']['decoded']==recipe['raw_context'] and recipe['storage']=='L65a'
        assert recipe['core_choice']==sha(U/'extend/a1/choice.json')
        assert recipe['schedule']==sha(U/'vessel/a1/schedule.json')
        assert recipe['settings'][0]==1 and recipe['settings'][1]==recipe['core_index']
    return dict(label=label,mode=mode,method=recipe['method'],choice=signature,receipt=pin,
        zip_sha=info['zip'],byte_count=info['bytes'],config=info['config'],active_config=info['active_config'],
        source=info['code'],web=WEB,manifest=info['manifest'],members=info['members'],approved=info['approved'],
        ranker=recipe['ranker'],context=members['spanver/context65.zlib'],context_decoded=recipe['raw_context'],
        calibration=members['spanver/share_calibration.json'],fast=recipe['fast'],D1=recipe['D1'],gate=recipe['gate'],
        gfit=recipe['active_weights'],credit=recipe['credit_weights'],ridge=recipe.get('ridge_weights',''),history=recipe['model'])
def inspect_transfer(parent,tag,stamp,key,trained):
    assert re.fullmatch('[a-z0-9]+',tag)
    package=U/'package/proof'/tag
    proof=read(package/'complete.json',stamp)
    started=read(package/'start.json',proof['source'])
    assert proof['family']==parent and started['params']['family']==parent
    assert set(proof['folds'])==set(trained)-{'full'}
    closed=read(U/parent/'a1/complete.json',key)
    assert closed['selection']==sha(U/parent/'a1/choice.json')
    choice=read(U/parent/'a1/choice.json')
    assert started['choices']==choice['nested'] and choice['fixed']==started['common']
    artifacts=[];calls=[];byrole=[];paths=collections.Counter();resources=collections.Counter()
    for label,h in proof['folds'].items():
        scheme,k=label[:-1],int(label[-1])
        sub=package/label;end=read(sub/'complete.json',h);begin=read(sub/'start.json',end['start'])
        assert begin['launch']==proof['source'] and begin['model']==trained[label]['seven_parts_canonical']
        assert begin['indices']==dict(fixed=choice['fixed'],nested=choice['nested'][scheme][k])
        cfg={}
        for mode in ('fixed','nested'):
            folder=sub/mode
            cfg[mode]=archive(folder,sha(folder/'receipt.json'),trained,label,mode,closed['selection'])
            artifacts.append(cfg[mode])
            assert cfg[mode]['method']=='rule53-'+parent+'-'+str(begin['indices'][mode])
        assert set(end['reports'])==set(ABI)
        for version,signature in end['reports'].items():
            session=read(sub/(version+'.json'),signature)
            raw=session['raw']
            assert raw['executable']==ABI[version] and raw['version']==version
            assert session['source']==end['start'] and raw['count']==sum(begin['counts'][1:])
            assert set(session['modes'])=={'fixed','nested'}
            for mode,x in session['modes'].items():
                a=cfg[mode];ops=x['product'];r=end['compare'][mode]
                assert x['artifact']==a['receipt'] and x['zip']==a['zip_sha']
                assert x['manifest']==ops['manifest']==a['manifest']
                assert ops['executable']==ABI[version] and ops['version']==version and ops['fast']==a['fast']
                assert ops['calls']==x['checks']['calls']==r['comparisons']==raw['count']==sum(ops['paths'].values())
                assert x['checks']['different']==r['different']==0 and r['token_mean_max']<=1.e-10
                assert ops['scalar_features']%5==0
                name=a['method']if mode=='fixed'else 'rule53-'+parent+'-nested'
                assert set(x['counts'])=={'C','T'}
                for part,total in x['counts'].items():
                    mark=scheme+'.'+part
                    assert total==closed['methods'][name][mark]['details'][k]
                    assert proof['totals']['/'.join((name,mark,version))]==closed['methods'][name][mark]['total']
                    byrole.append(dict(label=label,mode=mode,python=version,part=part,pairs=total['pairs'],
                        summary=digest(total),aggregate=total['observations'],zip_sha=x['zip'],certificate=signature))
                paths.update(ops['paths']);resources.update(ops['files'])
                calls.append(dict(label=label,mode=mode,python=version,calls=ops['calls'],scalar_features=ops['scalar_features'],
                    different=x['checks']['different'],abi_different=r['different'],mean_diff=r['token_mean_max'],
                    zip_sha=x['zip'],proof=signature,results_sha=x['digest']))
    assert len(artifacts)==20 and len(calls)==40 and len(byrole)==proof['comparisons']==80
    assert sum(r['calls']for r in calls)==sum(z['pairs']for z in byrole)==proof['integrated']==8816==proof['raw']*2
    assert sum(r['scalar_features']for r in calls)==proof['scalar_count']==1666880
    return dict(models=artifacts,sessions=calls,comparisons=byrole),dict(component_max=proof['mean_max'],calls=proof['integrated'],
           raw=proof['raw'],scalars=proof['scalar_count'],paths=paths,opened_resources=resources,comparisons=len(byrole))
def main(parent,tag,stamp,key,frozen=''):
    validate();weights=ledger()
    if parent=='review':assert tag=='r580' and stamp==FORMER and frozen==''
    else:assert parent=='vessel' and frozen
    data,meta=inspect_transfer(parent,tag,stamp,key,weights)
    if frozen:
        cert=read(U/'qualification/release.json',frozen)
        assert cert['closed']==key and cert['transfer']==stamp
        p=U/cert['folder']
        assert p.parent.parent==U/'package/integrated' and p.name=='copy-1'
        a,b=[archive(p.parent/n,cert['receipt_sha256'],weights,'full','fixed',cert['decision'])for n in ['copy-1','copy-2']]
        assert a==b and a['zip_sha']==cert['zip_sha256'] and a['method']=='rule53-vessel-2'
        data['models'].append(a)
        v=cert['deployed'];exe=U/v['path']
        assert U/'native' in exe.parents and check(exe,v['exe']).stat().st_size==v['bytes']
        obj=read(exe.parent/'complete.json',v['registered'])
        assert obj['exe']==v['exe']==obj['second'] and obj['zip']==a['zip_sha']
        for n in ('build-1','build-2'):check(exe.parent/n/'dist/spanver.exe',v['exe'])
        meta.update(active=a,deployed=v,release=frozen)
    out=O/'transfer'/tag
    files={n+'.csv':save(out/(n+'.csv'),table(rows)) for n,rows in data.items()}
    record=dict(registration=REG,host=sha(Path(__file__)),tools=sha(D/'evidence65.py'),
          training=PROVEN,files=files,run=key,transfer=stamp,review=meta)
    print('Transfer',tag,meta['paths'],meta['scalars'],save(out/'proof.json',encoded(record)+b'\n'))
if __name__=='__main__':main(*sys.argv[1:])
