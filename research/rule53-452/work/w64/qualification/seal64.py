"""Offline local research release gate. No network access, inference or label loading."""
from qpaths64 import *
import sealinputs64 as base
import quality_refs64 as quality
import guard45 as guard
import release_evidence45 as evidence
from sealinputs64 import add,recheck
HERE=D/'freeze'
LOCK=D/'release-lock.json'
REF={'qualification/guard45.py':'34928e127c42671e958cfe1574f4fe08c77ce9a2c1c45e3cdb1adb217d4987d7',
     'qualification/freeze/static45.json':'6a52e0d2bf4be91454febb75244086b59d5e890d5f3f3efc77be8e8fc7bdca2a'}
def fixed(pins):
    for path,h in REF.items():add(pins,W/path,h)
    f=read(HERE/'static45.json')
    assert f['technical'] and f['preflight_only'] and len(f['inputs'])==1098
    for path,h in f['inputs'].items():add(pins,BASE/path,h)
    check=guard.validate(pins)
    assert f['summary']==check
    add(pins,Path(__file__).resolve())
    return check
def ordering(cfg,chains):
    pins=cfg['pinned']
    name=cfg['review']
    report=quality.collect(pins,name,chains)
    q=report['quality_selection']
    assert q['examined']==report['family_count']*24 and q['discrepancies']==0
    assert report['edits41']['total']['changed']==report['edits41']['total']['signals']==0
    assert not cfg['held_authorized'] and not cfg['allow_ci'] and cfg['state']=='preview'
    assert cfg['base_commit']=='735172a0af234c1379d8635ccd96041cb58d3e12'
    assert cfg['recommendation']==dict(primary='XGP-196',comparison='XGO-5')
    print(name,report['family_count'],q['alternatives'],q['examined'],q['exact_ties'],report['per_abi'],flush=True)
    cfg.update(training=report,integrity=fixed(pins))
def soundness(pins,n,prod,spec):
    """Compare fold-specific numbers in each actual archive with the original TECH proof."""
    ref,mode=evidence.REFS[n]
    a=D/'portable'/ref;b=D/'portable'/spec['portable']
    initial=read(a/'complete.json')
    actual=read(b/'complete.json')
    assert prod['portable']==spec['fold_summary']==sha(b/'complete.json')
    assert initial['model']['name']=='TECH-'+n and actual['model']['name']==prod['name']==n
    assert initial['source_sha']==actual['source_sha']==prod['weights']
    assert actual['model']['plugin_model']==initial['model']['plugin_model']==prod['active']
    assert initial['model']['theta']==actual['model']['theta']==prod['theta']
    assert initial['model']['calibration']==prod['calibration']==actual['model']['calibration']
    assert initial['configs'].keys()==actual['configs'].keys()
    for fold,v in actual['configs'].items():
        before=initial['configs'][fold]
        assert before['envelope']!=v['envelope']
        assert dict(before,envelope=v['envelope'])==v
    assert sorted(actual['reports'])==sorted(initial['reports'])==sorted(base.VERSIONS)
    for version in sorted(actual['reports']):
        old=evidence.record(pins,a/(version+'.json'),initial['reports'][version])
        new=evidence.record(pins,b/(version+'.json'),actual['reports'][version])
        assert old.keys()==new.keys()=={'v7.C','v7.T','gkf.C','gkf.T'}
        for scope,row in new.items():
            tech=old[scope]
            assert tech['method']=='TECH-'+n and row['method']==n and tech['output']!=row['output']
            assert dict(tech,method=n,output=row['output'])==row
            assert len(row['folds'])==5 and row['pairs']==551 and row['tokens']==20836
            assert sum(row['total'][16:20])==551 and row['total'][8]+row['total'][10]==213
            assert list(map(sum,zip(*row['folds'],strict=True)))==row['total']
    assert mode==prod['mode'] and prod['release_technical']==initial['model']['zip_sha256']
    prod['calls_per_runtime']=actual['n_calls_per_runtime']
    prod['token_features_per_runtime']=actual['features_per_runtime']
    prod['fold_reports']=actual['reports']
    prod['technical_folds']=sha(a/'complete.json')
def preview(tag,out,sets):
    """No authority. Validate technical archives only, before producing any release."""
    assert re.fullmatch('[a-z0-9]+',out)
    cfg=base.gather(tag,[v[0] for v in evidence.REFS.values()],True)
    ordering(cfg,sets)
    p=cfg['pinned']
    for item in cfg['products']:
        n=item['name'].removeprefix('TECH-')
        card,_,_,stats,h=evidence.anchor(p,'R45',n)
        assert stats['zip_sha256']==item['zip_sha256'] and card['configuration']['full']==item['weights']
        item['reference_input']=h
    recheck(p)
    print('Verified preliminary chain',len(p),write_json(HERE/(out+'.json'),cfg))
def supply(location,key):
    guard.fresh()
    assert location.parent==HERE and re.fullmatch('inputs[0-9a-z-]+[.]json',location.name)
    assert sha(safe_file(location))==key
    spec=strict(location.read_bytes());names=list(evidence.REFS)
    assert spec['order']==names and spec['protocol_version']=='1.0.0' and not spec['allow_ci'] and not spec['held_authorized']
    assert set(names)==set(spec['builds'])
    roles=spec['builds']
    assert all(re.fullmatch('[a-z0-9]+',v['portable']) and v['generation']=='R45' for v in roles.values())
    assert spec['round']=='round12' and spec['extensions']==['set43','set44']
    cfg=base.gather(spec['round'],[roles[n]['portable'] for n in names],False)
    ordering(cfg,spec['extensions'])
    assert cfg['training']['family_count']==44
    assert cfg['training']['quality_selection']['alternatives']==222696
    assert cfg['selection']==spec['selection'] and [pr['name'] for pr in cfg['products']]==names
    p=cfg['pinned'];add(p,location,key)
    assert spec['gate']==sha(Path(__file__).resolve())
    for n in names:
        z=roles[n];assert set(z)==({'generation','portable','fold_summary','zip','zip_summary'}|({'exe','exe_summary'} if n==names[0] else set()))
    for i,pr in enumerate(cfg['products']):
        n=pr['name'];z=roles[n]
        folder,summary=evidence.zip_stage(p,pr,z)
        soundness(p,n,pr,z)
        if not i:evidence.exe_stage(p,pr,z,folder,summary)
        print('Provenance',n,pr['zip_bytes'],pr.get('exe_bytes'),pr['weights'],flush=True)
    cfg.update(ledger=key,locked_inputs=location.relative_to(BASE).as_posix(),
        constraints=dict(no_external_transfers=True,prohibit_selection_after_seal=True,public_validation_passes=1,
                 primary_semantic_passes=1,calibration_in_same_process=True,prior_test_reuse=False))
    assert cfg['mode']=='research-release'
    recheck(p)
    guard.fresh()
    print('Checked',len(p),'SHA256 references',flush=True)
    return cfg
def stage(loc,key,dest):
    assert (re.fullmatch('stage[0-9a-z-]+',dest) and not (HERE/(dest+'.json')).exists())
    baseobj=supply(loc,key)
    assert baseobj['state']=='preview'
    print('Release review only',write_json(HERE/(dest+'.json'),baseobj))
def freeze(stage,expected):
    guard.fresh()
    assert stage.parent==HERE and re.fullmatch('stage[0-9a-z-]+[.]json',stage.name)
    assert sha(safe_file(stage))==expected
    proposed=strict(stage.read_bytes())
    cfg=supply(BASE/proposed['locked_inputs'],proposed['ledger'])
    assert jbytes(proposed)==jbytes(cfg)
    add(cfg['pinned'],stage,expected)
    cfg.update(state='frozen',utc=now(),prior_review=expected)
    material=jbytes(cfg)+b'\n'
    assert len(material)<30_000_000 and strict(material)['mode']=='research-release'
    recheck(cfg['pinned'])
    guard.fresh()
    with LOCK.open('xb') as out:
        out.write(material);out.flush();os.fsync(out.fileno())
    key=H(material)
    print('FROZEN',key,len(material),flush=True)
    assert jbytes(qualified(LOCK,key))==jbytes(cfg)
    print('Confirmed integrity',len(cfg['pinned']),key,flush=True)
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='preview':
        tag,out,*sets=args
        preview(tag,out,sets)
    elif op=='stage':
        name,sig,out=args
        stage(HERE/name,sig,out)
    elif op=='freeze':
        name,sig=args
        freeze(HERE/name,sig)
    elif op=='verify':
        sig,=args
        cfg=qualified(LOCK,sig)
        assert not cfg['held_authorized'] and not cfg['allow_ci'] and cfg['mode']=='research-release'
        print('Verified immutable release',cfg['utc'],len(cfg['pinned']),cfg['recommendation'],sig)
    else:raise ValueError('unknown operation')
