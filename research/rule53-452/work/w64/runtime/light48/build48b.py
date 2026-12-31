"""Authorized technical double ZIP only. XGP-196, 0.4.1. No timing and no EXE."""
import sys,json,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fit48 as fit,validate48b as validate,integrate48,v26,packed48
from fit48 import b,e,s
from limits48 import audit,HOME,CODE,BRIDGE,MODEL,SUMS,TABLE
import auditlt64
MODE='L48'
DIAGNOSE='d384afcc47242e525de75b6991fbe6d327bfe76a665205eeca644902ad2f047c'
BODY={'spanver/__pycache__/product.cpython-310.pyc':'97c17459894bc3eac021e60a6b1acc31c039c2f76ba6bf2aa431b4e0cf03dd9c',
      'spanver/__pycache__/product.cpython-312.pyc':'1ca928f51e7e90c02f9cbfe4e847836329ad63280c6c6f615da6da2a84dc7b1f'}
PLAN='612c1801bfad50c7d5636bb223c60980b9c8c02d3c3a20502aa03fdcd3e79744'
PREFIX='full/XGP-196/L48/standard'
PRIOR={
'light48/plan-e.md':'c4f36add241a77a4efe3e0054e39537c60c86957557e40f1cf63284346cc557a',
'light48/first-build-failure.txt':'7c734e421cf3ac9e2373437c453722839bc32965cb5c77430fc250568ab0c035',
'light48/first/L48/start.json':'e2859c70683435cf8b3033bed980b2153229d381d33ae1656a757dbfe5d34b59',
'light48/build48.py':'2e71df68a4e8af2a062750ce01c3559db8c67a0b51a5cd9c27c9e829462dbd29',
'light48/diagnose/one/complete.json':DIAGNOSE,
'light48/diagnose48.py':'d45e5af5de6b9eb532093371c259b20b0b38f73e24c261b7e609033ab28221d7',
'light48/plan.md':e.FROZEN,
'light48/plan-a.md':integrate48.PLAN_A,
'light48/plan-b.md':v26.PLAN,
'light48/plan-c.md':fit.PLAN,
'light48/plan-d.md':PLAN,
'light48/validation-note.md':'54f64e595e1c53aa638ab6527c7d708ce330d63a04a79f6e9dfdc49b883e75d7',
'light48/v26-results/first/complete.json':packed48.CHECK,
'light48/preflight/third/result.json':'b0b3c203b64bfbfc9a3b56a4b07f4346015ed44a0081a51de7a421fa0f3aabdf',
'light48/estimates/combined/summary.json':'e9a326d665ee5bd62b15f96f53274ce68e3f377191359671b6616da2b4303701',
'light48/estimates/combined/spaces.json':validate.SIZE,
'hotplug49/test310.json':'cae79d1a2baea5985d97c7c6c4175f103a9c47ed44214393deba0e44a5d81d4a',
'hotplug49/test312.json':'73bd6d9436aeb1178f050e7e404db358bdd3b3d13092d0df83e4a01b950e0c6c',
'hotplug49/cross-summary.json':'9285806313812f8307c73e31898e157b9965c7a578e963a221c3bde4958e6671',
'share51/check01/complete.json':'bd0759d0f677c5424298d602d15b1ae702067349de719b8cba062f1e42f21502',
'share51/registration.json':'62a63f5f09ac32a82f56da87d2378b8c191abe4afd28835018df7bfeeae370d7',
**integrate48.CHANGES}
PROGRAMS={
'share51/share51.py':fit.TRANSFORM,
'light48/change48.py':'234ecdb64b3c3d7a702c2ac5513773a82055240715173e0bbb2e0ed4bc0795d4',
'light48/limits48.py':'f622b3838819266891f4b87917e1d848797e91816430694960f169301afc0c26',
'light48/export48.py':'67ecf7c61f96ac627d2fb902c5c7fd35d4a7049f566148dd0904f9443b7f05fa',
'light48/integrate48.py':'d1ea609c65aa37a0ba9408fceff23ad7e3776e0ffd29580007e9c821c6356a3a',
'light48/packed48.py':'9f896f39dbb89107471e940057b3864d5b0b9e3cdc075b101388dfa52086d6e1',
'light48/v26.py':'88c6b6b418225f38b871f3db51aa5b6abaf686caba857f59f7d92208fa99564f',
'light48/fit48.py':'a52145a20770784f564e1f1965a77b7963bef555c866aee904409e5450a16618',
'light48/spaces48.py':'6d4fe1b820d293b53536abad6f1a371ea3608e858fc1b6be3011116edfcecf28',
'light48/validate48b.py':'04de271c7641729c3282ae6faab55a92e94c925b734982eb0d3a275441037568',
'light47/build47b.py':'da6484cec855ff39253587a49f6faa8ebe9be479ad465041a4eddc71a2ccca90',
'light47/adapter47b.py':'4b4ecaca9c8a83dbe62cbe327657f76b955a350f227feacb943769b9fa55f261',
'light47/project47b.py':'c3e0c0a22793aa94bf89e046df40896cf08dfe5a88cafdaf45305d78dc1f52fd',
'light47/spaces47.py':'6d55c48e6a2b33c4247a54944bbad5901856a511ed0a951790d1a90deac60168',
'compactexe64.py':'522139befa7c502c24f74f29d123bacdafd792d38a73ae6a4cb38260d8af080b',
'auditlt64.py':'5e73c7ec2490fd21d20ce0ffd2a3adf8ad412969af3c0d96e9e97359bbea9eb7',
'release_archive64.py':'493417f26b289be44a31a82717d8b858f6f8d83b497859e4eaa489ee5fb11c9f',
'p4pack64.py':'638073547bffe9b38eed23229260be37ec8fbbb84fbfb752cd01c48f1be831b8',
'budget128.py':'8b0c1d4206edc21b89931bf7188f882e8060b1e40248a59336d61920ec51514c',
'byte64.py':'6f7fc32acf96e2937649c53ff4d1ab64f308e7d843c5b34523a0209e7bd6bbb0',
'light28/lossless.py':'693babbbf99d2f632f88ba756f23854468dff9ff355a5a597277d5cf03f4b805',
'light28/encode.cjs':'018b70fccaa878d7dd19bec3560a062519ef92b0dd6da511c604e6711985a1f6',
'bundle64.py':'1000c315530fc0e9be4273cb303bece8e6709caf523fecbaf15c0392408ee07b',
**{k:v for k,v in integrate48.CHANGES.items()if k.endswith('.py')}}
def check():
    assert __debug__
    b.check()
    for rel,h in {**PRIOR,**PROGRAMS}.items():e.pin(HOME/rel,h)
    spec=json.loads(e.pin(HERE/'estimates/combined/summary.json',PRIOR['light48/estimates/combined/summary.json']))
    assert spec['chosen']=='spaces'and spec['versions']=={'spaces':594584,'raw':596103}
    assert spec['receipts']['spaces']==validate.SIZE
    return json.loads(e.pin(HERE/'estimates/combined/spaces.json',validate.SIZE))
def current(left,right):
    assert set(left['compiled'])==set(right['compiled'])==set(b.CPYTHONS)
    for snapshot in (left,right):
        for pair in snapshot['compiled'].values():
            assert len(pair)==2 and pair[0]==pair[1]and len(pair[0])==64 and bytes.fromhex(pair[0]).hex()==pair[0]
    assert dict(left,compiled=right['compiled'])==right
def once():
    expected=check()
    base=s.baseline()
    restored,before,payload,prior=base
    original=integrate48.linked(base)
    hot,actual=fit.adapt(original,'spaces')
    current(actual,expected['lexical'])
    assert actual['applied'] and actual['removed']==24282
    lex=expected['lexical']
    assert set(BODY)==audit.CACHES
    for key,pinned in BODY.items():
        assert original[key][16:]==hot[key][16:] and b.sha(hot[key][16:])==pinned
        assert original[key][:8]==hot[key][:8] and b.sha(hot[key])==expected['files'][key]['source']
        assert (HERE/'preflight/third/cache'/key).read_bytes()==original[key]
    cold,control=v26.repack(before,s.encode)
    assert cold==packed48.physical()
    assert control==json.loads(e.pin(HERE/'v26-results/first/complete.json',packed48.CHECK))['control']
    entry=fit.full_entry(before[fit.ENTRY])
    contents,streams,details=fit.streams(base,{**hot,**cold,fit.ENTRY:entry})
    assert dict(details,lexical=lex)==expected
    cache={b.sha(v):streams[k]for k,v in contents.items()}
    final,raw,choices=s.standard_zip({k:v for k,v in contents.items()if k!=SUMS},cache)
    assert raw==contents and len(final)==details['total']==594584
    expanded,index=audit.files_from(final)
    assert expanded==contents and len(index)==86
    graph=auditlt64.audit({**contents,**{k:b.read(b.SOURCE/k) for k in auditlt64.LT}})
    assert graph['isolated'] and graph['removed']==prior['training_graph']['removed']
    changed=sorted(k for k,v in contents.items()if v!=before[k])
    assert len(changed)==8 and set(changed)==fit.MUTABLE
    compression={n:choices[n]if n in changed else prior['compression'][n]for n in sorted(contents)}
    assert all(row[:2]==[index[k]['method'],index[k]['packed']]for k,row in compression.items())
    signature={k:b.sha(v)for k,v in contents.items()if k.endswith('.py')}
    scripts={**PROGRAMS,'light48/'+Path(__file__).name:b.shafile(Path(__file__))}
    note=dict(schema='technical48.1',mode=MODE,placement='full',plan=PLAN,proof=PRIOR,implementation=scripts,
        source_mode='L47',reference=e.ZIP,receipt=e.META,changed=changed,reused=86-len(changed),
        prior_product=prior['product'],prior_plugin=prior['plugin'][BRIDGE],edits=prior['l47']['edits'],
        prior_edits=prior['l47']['prior_edits'],native=prior['l47']['native'],prior_entry=prior['entry63'],
        lexical={CODE:lex},lexical_origin='estimates/combined/spaces.json',body_sha256=BODY,
        compiled_check='isolated marshal pair equality; across processes use exact bytes of checked PEP 552',
        table=b.sha(before[TABLE]),table_bytes=len(before[TABLE]),threshold=595904,
        e2=fit.SHARE,share='full',sv26=control,linked_plugin=True,deflate=s.l.setup(),
        compressed={n:details['files'][n]for n in changed},precompression=expected['total'])
    meta=dict(prior)
    meta.pop('identical_rebuild')
    meta.update(entry63=fit.SHARE,product=b.sha(contents[CODE]),code=b.sha(b.json_bytes(signature)),
        plugin={BRIDGE:b.sha(contents[BRIDGE])},link_programs={**prior['link_programs'],**scripts},
        link=dict(prior['link'],mode=MODE),attempts=[dict(prior['attempts'][-1],bytes=len(final))],
        zip=b.sha(final),zip_bytes=len(final),zip_pass=len(final)<=b.CAP,manifest=b.sha(contents[SUMS]),
        expanded=sum(map(len,contents.values())),training_graph=graph,compression=compression,l48=note,
        projection=dict(prior['projection'],source=fit.RAW_PRODUCT))
    for key in ('asset','theta','web','limits','model_json','model_packed','calibration','long',
                'plugin_model','source_listing','reduction','assembly_inputs','name','version','plans'):
        assert meta[key]==prior[key],key
    return final,meta,actual['compiled']
def build(tag):
    assert __debug__ and tag.isalnum()
    out=HERE/tag/MODE
    assert not out.exists() and out.resolve()==out
    expected=check()
    b.write(out/'start.json',b.receipt(dict(plan=PLAN,implementation=b.shafile(Path(__file__)),size=expected['total'],anchors=PRIOR)))
    signature=[]
    for run in (1,2):
        data,record,local=once()
        b.write(out/('diagnostic-'+str(run)+'.json'),b.receipt(dict(pair=local,body=BODY,plan=PRIOR['light48/plan-e.md'])))
        stamp=dict(sha256=b.sha(data),size=len(data),normalized_receipt=b.sha(b.receipt(record)))
        signature.append(stamp)
        b.write(out/('rebuild-'+str(run)+'.json'),b.receipt(stamp))
        print('L48',run,stamp,flush=True)
        if run==1:first,first_record=data,record
        else:assert first==data and first_record==record and b.receipt(first_record)==b.receipt(record)
    assert signature[0]==signature[1]
    meta=dict(first_record,identical_rebuild=True)
    target=out/PREFIX
    b.emit(target,first,meta)
    assert validate.validate(target,meta['zip'])==meta
    files,index=audit.files_from(first)
    for name,raw in files.items():
        assert b.read(target/'app'/name)==raw
        if name not in audit.CACHES|{SUMS}:b.write(target.parent/'portable/app'/name,raw)
    info=dict(path=target.relative_to(HERE).as_posix(),sha256=meta['zip'],bytes=len(first),headroom=b.CAP-len(first),
        overrun=0,mode=MODE,placement='full',placement_origin='plan-d.md',product=meta['product'],
        plugin=meta['plugin'][BRIDGE],model=meta['model_json'],packed=meta['model_packed'],theta=meta['theta'],
        count=len(index),changed=meta['l48']['changed'],manifest=meta['manifest'],entry63=meta['entry63'],
        receipt=b.shafile(target/'receipt.json'),checked=True,deterministic=True,exe_preflight=False,
        static_check='validate48b.py',reserve_pass=len(first)<=595904)
    b.write(out/'full/size.json',b.receipt(info))
    b.write(out/'attempts.json',b.receipt([info]))
    outcome=audit.windows(target,meta['zip'],out/'full',MODE)
    assert outcome['success'] and outcome['files_ok']==len(files)==86
    chosen=dict(info,shell=outcome)
    b.write(out/'selected.json',b.receipt(chosen))
    return chosen
if __name__=='__main__':
    usage=s.task_limits()
    tag=sys.argv[1]
    assert __debug__ and tag.isalnum()
    try:
        if tag=='check':print('Pinned',check()['total'])
        else:
            result=build(tag)
            print('Technical',result['sha256'],result['receipt'],result['bytes'],result['shell']['files_ok'],usage())
    except Exception:
        import traceback
        b.write(HERE/(tag+'-build-failure.txt'),traceback.format_exc().encode('utf8'))
        raise
