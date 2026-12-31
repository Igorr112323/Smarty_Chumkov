"""Static identities for the R45 controller. Does not package a ZIP or launch a model."""
from pathlib import Path
import sys,ast,os,base64,importlib.util,json,subprocess,re,zipfile,io,zlib
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
W=HOME.parent
LEAN=HOME/'light28'
sys.path[:0]=[str(ROOT),str(HOME),str(LEAN)]
import bundle64 as b,pe64 as pe,compactexe64 as exe,release_inputs64 as previous,native45 as native
import p6pack64 as xp,m6pack64 as xm,p3adapter64 as xp_adapter,lossless
from codec64 import exact_json
from budget128 import local_env
from bundle64 import shafile,sha,read,receipt,json_bytes
PLAN=native.PLAN
import math,importlib
FORM={"XGP-196":["L47","light47","retry","da6ca4edafdcfb65a63e3aa4e7e582a2000851978a3dd2565b2eb0bceff8fd1e","30909309d3675746b25f067ce65a4d36d590de9677602270c83bb545b3e5db61","c0e65e575ff7c189c1a40578f83b868b425ddad3c0295ee3a3991a4de3797c0e","d3f39b345b827c6764d03c4bc85fb918be05a05735506c1da885fe0ab9297b7f"],"XGO-5":["L46","light46","first","116c6540c3dfb1a55f9543920d2394a59612cb7fb366af43390216a38e76a5f3","5852565e235d775a927c5231d0dc4fce7b60bd38a36d380091c519376f428fb0","b5082d03c3aa0a96ced359348b5c521c2528309fdbd376a6bbccf7291592b683","deb4b90dac6c54c4b71ce17d18c21483e0156082a2a517138e82e255f08e425f"]}
RECIPE={"XGP-196":[0,0,1,0,1,1,2,0],"XGO-5":[-1,5,0,0,0,0]}
VERIFY={"L47":"7e510edee330ed096c23b3b29bb3f48ecfb796b3bf540f40e4504c22d401cf33","L46":"d5b9c59a92ec22561a045bcbd245ffd4efe4f19a87ca17b8c5989c33204f1687"}
FILES={
  "L47": {
    "plan.md": "5cb09adc41e2f77a92916b195f9d706b7a33a0fb5be7fc6ba5a7e3eb8d36ddac",
    "adapter47b.py": "4b4ecaca9c8a83dbe62cbe327657f76b955a350f227feacb943769b9fa55f261",
    "build47b.py": "da6484cec855ff39253587a49f6faa8ebe9be479ad465041a4eddc71a2ccca90",
    "project47b.py": "c3e0c0a22793aa94bf89e046df40896cf08dfe5a88cafdaf45305d78dc1f52fd",
    "spaces47.py": "6d55c48e6a2b33c4247a54944bbad5901856a511ed0a951790d1a90deac60168",
    "retry/L47/selected.json": "264227a61a82c69b46ffcf24ba11bb9006b0462985a1803876068e398ddc7a5a",
    "retry/L47/resource.json": "eee3cb996b2c072fd61d36e9b7fce2668635de88f8486afe9d0a0affdd1fabb1",
    "qstatic47.py": "0c72d33d6ae9ff20cbbe5d4acd2f4d6a1d291413062406d241c300628606a7f6",
    "test47.py": "320128be953c83bbfa908959aa25b0b25af2756c7c9fe2c7c2fcf8c8e649f7a1",
    "edge47.py": "7ea8837737fbb82571edca6d9501f57536f5eb4a8284196702db42d1a099494f",
    "probe47.py": "5014eb48fcce64143d055dd3d3c54309b4d70a6f2748f58bbf54a3589a87562c",
    "compliance/envelopes.json": "9724fbb77e1f6313f4557493474c35e946a2d6bd31395302fcff3dafc41edd64",
    "mask32.md": "a19eb0914b15a3130f776ea8303a87cd5a8a99359beeaaa0c1c172b3357c501d",
    "limit32.py": "6bebcb7ebfc1fdcd31ce8b3e245fff2d555c77a532d617a7a75c656ccd428644",
    "first32.py": "7be6535c25993f1d1e61f4b1d74d5f116c0d4e457a25fa85fc60e04f7b26203c",
    "retry32.py": "4cdf80d7219aa6d86a24e4a426505cd4c8b8d2ad87770053121ee24dfe48fe47",
    "incident-first.md": "cbd33903c743cc1555fbe78a7d4092147fbf0717f1a5f5c837a6230f6433346b",
    "first-L47-failure.txt": "4c1e4a060d670b53f153bd868476158dfb212b4d62a413033b7ec46b81e3b731",
    "adapter47.py": "222b8d9af086281a34854b7f72da7feb7d46b625a2295faace244c8a10a0fb5a",
    "project47.py": "f915532db54571f5ff0a263166ff1dad7ce1b93ed05dcdfe707b1cf37afbb6b1",
    "build47.py": "9595f9f403b6ffb0229ec02923727da33cb5c9fc08e1fb6387e004a18d06cb17",
    "audit-main/summary.json": "7e510edee330ed096c23b3b29bb3f48ecfb796b3bf540f40e4504c22d401cf33",
    "edges/edge.json": "f39560fe58d2a7388c9c3b95952bcfebd53886ccf8858db1842d12896cfbf201"
  },
  "L46": {
    "plan.md": "49d05e2c58c31f56a19435ec52ac4931cacfadc7be69ff5607b781a725f73226",
    "adapter46.py": "bad288094fbef4a086868cf762b72c603d3943c72588ca5722ec05c9cc517271",
    "build46.py": "e9c80060fbe555f5d295109e6e33c6145e1ab12ca1f8a0a53c945038e57a958a",
    "project46.py": "9a85b74272a05056637c8f244a816b83027ba5b61ebcf9106e558ef36c48c01c",
    "first/L46/selected.json": "8e2dffadcff405aac90e7fb6009fca1ca7fecb992c58bc61ec601b2addd80af2",
    "probe46.py": "1fed2ac763058c357676a47ec254d1bf0223808da2dcc940be15caf5b9f2a9a3",
    "test46.py": "102c520ee041ef56e279c8474dbd1f7c51b79567320d87daa1dbc8b7a662623c",
    "qstatic46.py": "831f7076c1e6a4c7b8bc2f29c7ece66315d3ffb191cf61d56ded2911a9e2c500",
    "edge46.py": "4cbaeada5dee4f553f1052fec095d83947a7363863e7be7da3a787f84d4c6fcd",
    "probe46b.py": "a6626d787a9a14058b64503b57e401b057cf5fbb0b3c0a455778c9f24cf613d9",
    "test46b.py": "f09567b5cb0ac210f334cbff49695e3f409ac8487e525b0d09b695196584a9ea",
    "incident-main.md": "800faf4251505794fe80abbc75c09d30c831c27a0a49e52b2771cbd4f58552e1",
    "audit-main-failure.txt": "23f60f50376c49c526cccc493493158b1f4278fab609af7dbcd07f7f128ad10a",
    "audit-repeat/summary.json": "d5b9c59a92ec22561a045bcbd245ffd4efe4f19a87ca17b8c5989c33204f1687",
    "edges/edge.json": "08c66ab7416350955495cffb84cb1fe654aeed555196ce38cd21d351dc205e93",
    "compliance/envelopes.json": "5ea65cdf8ab6d678dc0f02c86af62000d51e49a8f155f31be9c3313b022ac59e"
  }
}
HISTORY={
  "plan.md": "9f5ee7347b274fd7eebf28d914c6e25a4227d109f66a8d4875b1b83ff4f4534d",
  "release40.py": "aceb62a2bd6efb4f9fe07d72593c42279f2dea292f0332c654e8ee95b8554269",
  "bind40.py": "a274539cd3a04b8340aa34e220eef325e230d7cf55de5b59dfefe2052a595a63",
  "container40.py": "f9cce3216170d60e7805106e82feb0471c8bdb52092316144287648f96431691",
  "native40.py": "39f8565f5a34a3b437385eaae428714192909cc4d41766c43fb814c46fff01f5",
  "control-a/summary.json": "1d4cc50ab03da9f3ce1cdf93dc18c99cd53828fc860bb72ab390e33c1f51c2fe",
  "control-a/inputs/XGJ-799.json": "49690ea5931d33165c300b7d61e62c50b9ad9ab8f170776e201222be15b5e12a"
}
BASELINE={
  "plan.md": "76b66bea829012fcf9163426b41367b1de41074615a93a648bd345af4487144b",
  "adapter43.py": "817f32312a567298fb625b4e97ced2a86c09bfcfec61cda886efe4bc09497ddf",
  "build43.py": "29f3c7ccb29888c8ee69958694e3b15ea9fb2209ad1556eaf2da602592d7ea12",
  "test43.py": "549357f6faef9912a9493feac02b4e761f45c14fa24942daebcc14cde3b9bbf9",
  "probe43.py": "3b6d5812a0404bed8d69230a1361545d1dc6fd1cf3c71fa8e9cf3f917f4b99bc",
  "exact43.py": "7fa47db915fea571649892fd14747dcf00db31edc8933375e042e608d00ef171",
  "edge43.py": "82c3d1d348f32a04a5bff1d17bc62acf57cc7c129aeb7c56892b88162cb591e1",
  "qstatic43.py": "7fbf86e38f7165787bcb1ddf99accf9baede5f5ebcf805c6bbf13c58f34817a5",
  "first/L43/product/XGJ-799/L43/standard/spanver-0.4.1.zip": "6bce9a361b6802e91699ed984b602cad910f7239db9522a96cf2189993bc00db",
  "first/L43/product/XGJ-799/L43/standard/receipt.json": "d75a8ea381ace2b84e32f48062c3e0dc4a51aafb3e3278685f8579979cb21576",
  "compliance/envelopes.json": "05b7b74bd938878c9b031921c7e777b16e9d7f1b6751f6da2288106aeba01140",
  "decisions/summary.json": "0f3f53d71e73fd6668edb0336f83d59de9e6837f536560937aaeeb4c4bef7658",
  "audit-main/summary.json": "0215f66e1d61ece6bd7a16c37b737c921d2f07a93f1916d962a579811a0638f8",
  "edges/edge.json": "ec35fea7c804343e27dbb889466acf6752ae69f89c64a6c6b2a597b4ba248920"
}
PLACEMENT={'L47':'plugin','L46':'product'}
SYS=['release45b.py','bind45b.py','container45b.py','native45.py']
VERSIONS=list(b.CPYTHONS)
FLAGS=previous.FLAGS
identity=previous.identity
table=previous.table
REF='XGJ-799'
R40=HOME/'release40'
L43=HOME/'light43'
def pinned(place,rows):
    for name,value in rows.items():
        file=place/name
        assert file.resolve(strict=True)==file and shafile(file)==value,name
def control_history():
    pinned(R40,HISTORY)
    pinned(L43,BASELINE)
    path=R40/'control-a/inputs/XGJ-799.json'
    snapshot=json.loads(read(path))
    assert snapshot['method']==REF and snapshot['generation']=='R40' and snapshot['procedure']==HISTORY['plan.md']
    current=json.loads(read(R40/'control-a/summary.json'))
    assert current['methods'][REF]['input']==identity(path) and not current['release_built']
    for records in [*snapshot['sources'].values(),snapshot['engineering']['controls']]:
        for row in records:
            assert set(row)=={'bytes','path','sha256'} and row==identity(Path(row['path'])),row['path']
    sys.path[:0]=[str(R40),str(L43)]
    import bind40 as baseline,adapter43 as pre
    assert Path(baseline.__file__)==R40/'bind40.py' and Path(pre.__file__)==L43/'adapter43.py'
    return baseline,pre,snapshot
def anchors(method):
    mode,family,run,good,rec,full,active=FORM[method]
    lab=HOME/family
    pointer=lab/run/mode/'selected.json'
    data=json.loads(read(pointer))
    root=lab/data['path']
    tests=lab/('audit-repeat'if mode=='L46'else'audit-main')/'summary.json'
    pinned(lab,FILES[mode])
    location=PLACEMENT[mode]
    assert root==lab/run/mode/location/method/mode/'standard'
    assert data['sha256']==good and data['receipt']==rec and data['count']==data['shell']['files_ok']==86
    assert data['deterministic'] and data['checked'] and data['exe_preflight'] and data['shell']['success']
    assert shafile(root/b.PACKED)==good and shafile(root/'receipt.json')==rec and shafile(tests)==VERIFY[mode]
    meta=json.loads(read(root/'receipt.json'))
    seen=json.loads(read(tests))
    assert not any(seen[k] for k in ('release','official','speed','exe_launch','full_training'))
    info=seen['report'][mode]
    assert info['archive']==good and info['receipt']==rec and info['fingerprints']
    samples=info['reports']
    assert len(samples)==4 and len({x['sha'] for x in samples.values()})==1
    assert {(v['python'],v['kind']) for v in samples.values()}=={(v,k) for v in VERSIONS for k in ('standard','portable')}
    for key,x in samples.items():
        assert read(tests.parent/mode/(key+'.json'))==receipt(x)
        totals=(142,32840,17 if mode=='L46' else 26)
        assert tuple(x['checks'][q]for q in ('original','channels','bad_models'))==totals
        assert x['checks']['artificial']==36 and x['checks']['native_programs']==86
        assert x['reference']==x['mode']==mode
        if mode=='L47':
            assert [x['checks'][k]for k in ('left_ratio','features196','phase196','eligible196','removed196')]==[693,4002,4158,44,2]
        assert x['extended']['total']==345 and x['extended']['added']==198
        assert x['extended']['legacy']==x['edits'] and x['extended']['sha']=='128f4a60b4e91182ca980ca9364738065051b8a1004bdeda8cfce252b4f5a611'
        assert x['checks']['public_units']==2 and x['checks']['length_cases']==4
        assert x['edits']['total']==35 and x['cli']['commands']==5
    ledger=info['numerical']
    assert all(ledger[n] for n in ('public_equal','common_equal','cache_equal','exact_by_abi'))
    assert len({v['common_sha'] for v in samples.values()})==1
    assert ledger['intermediate_equal']==(len({v['full_sha'] for v in samples.values()})==1)
    assert bool(ledger['differences'])!=ledger['intermediate_equal']
    for version in VERSIONS:
        assert len({v['full_sha']for v in samples.values()if v['python']==version})==1
    assert meta['zip']==good and meta['name']=='TECH-'+method and meta['demo']
    assert meta['web']==xp.RESULT and meta['bytecode']==VERSIONS and meta['identical_rebuild'] and meta['zip_pass']
    assert meta['reduction']['full']==full and meta['reduction']['active']==active
    assert meta['reduction']['recipe']==RECIPE[method] and meta['link']['mode']==mode
    return root,tests,meta
def note(meta):return meta[meta['link']['mode'].lower()]
def numerical(method):
    mode,family,run,good,rec,fullsha,actsha=FORM[method]
    file=W/method.split('-')[0].lower()/'models'/(method+'.json')
    raw=read(file)
    assert sha(raw)==fullsha
    actual=json.loads(raw)
    assert exact_json(actual)==raw and actual['recipe']==RECIPE[method]
    pinned(R40,HISTORY)
    sys.path.insert(0,str(R40))
    import bind40 as source
    _,base,active,_=source.numerical(REF)
    extra='bidirectional' if mode=='L47' else 'conv'
    assert set(actual)==set(base)|{extra}
    assert exact_json(dict(sorted(dict(base,recipe=actual['recipe'],**{extra:actual[extra]}).items())))==raw
    current=dict(active,recipe=RECIPE[method])
    if mode=='L47':
        mean,scale,weights=actual[extra][0][1]
        gate=[mean,scale,weights[0]]
        assert all(type(t)is list and len(t)==46 and all(type(v)is float and math.isfinite(v)for v in t)for t in gate)
        assert min(scale)>0 and sha(exact_json(gate)[:-1])=='b01a14e05d9af135fe485bcc261999bdeae28a9b6b2aa41c06cb8144d96d70bd'
        current['gate196']=gate
    active=dict(sorted(current.items()))
    expected=read(W/'qualification'/('port'+mode[1:])/'active/full.json')
    assert exact_json(active)==json_bytes(active)==expected and sha(expected)==actsha
    cfg=b.wrapper.configuration64(active,actual['theta'],method)
    return file,actual,active,cfg

def inspect_paths(method,output,meta,record,l43):
    mode,family,run,*_=FORM[method]
    lab=HOME/family
    controls=[]
    def capture(base,rel):
        p=base/rel
        controls.append(p)
        return json.loads(read(p))
    begin=capture(output.parent,'start.json')
    edge=capture(lab,'edges/edge.json')
    envelope=capture(lab,'compliance/envelopes.json')
    controls.extend([output,lab/run/mode/'selected.json'])
    snapshot=capture(lab/run/mode,'attempts.json')
    prospect=snapshot[-1]
    assert prospect['sha256']==meta['zip'] and prospect['reserve_pass'] and prospect['bytes']==meta['zip_bytes']
    assert prospect['placement']==PLACEMENT[mode]
    if mode=='L46':
        assert len(snapshot)==1
        p0=read(lab/'probe46.py')
        p1=read(lab/'probe46b.py')
        t0=read(lab/'test46.py')
        assert p0.replace(b"elif i==4:m['recipe'][0]=-1",b"elif i==4:m['recipe'][0]=-2")==p1
        assert t0.replace(b"'probe46'",b"'probe46b'").replace(sha(p0).encode(),sha(p1).encode())==read(lab/'test46b.py')
        controls.append(lab/'audit-main/start.json')
        assert begin['plans']==[record['plan'],l43['l43']['plan']]
        test,probe='test46b.py','probe46b.py'
        prior=json.loads(read(L43/'audit-main/summary.json'))['report']['L43']
        prior_edge=json.loads(read(L43/'edges/edge.json'))['jobs']['L43']
    else:
        assert len(snapshot)==2 and snapshot[0]['bytes']==601782 and snapshot[0]['headroom']==-1782
        rejected=lab/snapshot[0]['path']
        assert shafile(rejected/b.PACKED)==snapshot[0]['sha256'] and shafile(rejected/'receipt.json')==snapshot[0]['receipt']
        controls.extend([rejected/b.PACKED,rejected/'receipt.json'])
        assert begin['plans']==[record['plan']]
        fn=read(lab/'project47.py')
        assert fn.replace(b'len(exact_json(values))==74439',b'len(exact_json(values)[:-1])==74439')==read(lab/'project47b.py')
        for role,caller in [('project','adapter'),('adapter','build')]:
            source=read(lab/(caller+'47.py'))
            old=(role+'47').encode()
            refreshed=source.replace(old,old+b'b').replace(shafile(lab/(role+'47.py')).encode(),shafile(lab/(role+'47b.py')).encode())
            assert refreshed==read(lab/(caller+'47b.py'))
        q=capture(lab/run/mode,'resource.json')
        pinned(lab,q['files'])
        assert q['used']['cpu_mask']==32 and q['used']['job_limit']==3221225472
        assert read(lab/'limit32.py')==read(HOME/'budget128.py').replace(b'128',b'32').replace(b'Processor 7',b'Processor 5')
        test,probe='test47.py','probe47.py'
    assert begin['program']==shafile(lab/test) and begin['probe']==shafile(lab/probe) and begin['variants']==[mode]
    assert edge['program']==shafile(lab/('edge'+mode[1:]+'.py'))
    assert edge['probe']==shafile(lab/('probe'+mode[1:]+'.py'))
    assert envelope['plan']==record['plan'] and envelope['sha']==shafile(lab/('qstatic'+mode[1:]+'.py'))
    trial=envelope['outputs'][mode]
    assert trial['name']==meta['name'] and trial['zip_sha256']==meta['zip']
    assert trial['recipe']==RECIPE[method] and trial['entries']==86 and trial['model_decoded']==meta['model_json']
    assert trial['exact_model']==meta['plugin_model'] and trial['product']==meta['product'] and trial['short']==[4096,65536]
    references=json.loads(read(output))['report'][mode]
    for key,sample in references['reports'].items():
        controls.append(output.parent/mode/(key+'.json'))
        if mode=='L46':assert receipt(sample)==receipt(dict(prior['reports'][key],mode=mode,reference=mode))
    transitions=edge['jobs'][mode]
    assert len(transitions)==4 and len({t['sha']for t in transitions.values()})==1
    for version in VERSIONS:
        for kind in ('portable','standard'):
            key=version+'-'+kind
            report=capture(lab/'edges',mode+'-'+key+'.json')
            assert report==transitions[key] and report['cases']==16
            st=report['results']
            assert st['comparisons']==576 and st['bad_resources']==3 and st['lexical']==st['stdlib_regular_expressions']==5
            assert st['low']==st['high']==st['boundary']==192 and st['different_recovery']==10
            if mode=='L46':assert receipt(report)==receipt(dict(prior_edge[key],mode=mode,reference=mode))
            else:
                testcases=report['additional']['checks']
                assert [testcases[k]for k in ('total','below','equal','above','forced','unused','invariant')]==[15552,24,24,24,48,1082,5]
                assert st['removed']==96
    return controls
def bindings(method,area,tests,meta):
    from release_archive64 import files_from,CACHES
    mode,family,run,*_=FORM[method]
    lab=HOME/family
    pinned(L43,BASELINE)
    history,pre,snapshot=control_history()
    mid,_,m41=history.anchors(REF)
    historical,wrapper=history.binding(REF,m41)
    assert history.FORM[REF][3]==snapshot['engineering']['zip']==m41['zip']
    assert pre.parent('L43')==(mid,m41)
    ref=note(meta)
    assert ref['mode']==mode and ref['placement']==PLACEMENT[mode]
    assert ref['source']=='light43' and ref['source_mode']=='L43'
    r43=L43/'first/L43/product/XGJ-799/L43/standard'
    m43=exe.validate(r43,ref['reference'])
    assert ref['receipt']==shafile(r43/'receipt.json')
    assert meta['l43']==m43['l43'] and meta['l41']==m43['l41']==m41['l41'] and meta['l38']==m43['l38']==m41['l38']
    assert m43['l43']['reference']==m41['zip'] and m43['l43']['receipt']==shafile(mid/'receipt.json')
    def archive(p):
        return files_from(read(p/b.PACKED))[0]
    before,template,technical=map(archive,(mid,r43,area))
    assert len(before)==86 and before.keys()==template.keys()==technical.keys()
    code,plugin,model='spanver/product.py','spanver/plugin64.py','spanver/model64.json.z'
    change={k for k in before if before[k]!=template[k]}
    assert change=={code,plugin,'SHA256SUMS.txt',*CACHES}==set(m43['l43']['changed'])
    assert pre.transform(before[code],before[plugin],m43['l43']['native'],'product')==(template[code],template[plugin])
    assert {k for k in template if template[k]!=technical[k]}==change|{model,'README.txt'}==set(ref['changed'])
    for tag in ('model_json','model_packed','reduction','assembly_inputs'):
        assert m41[tag]==m43[tag]
    for tag in ('theta','entry63','web','calibration','source_listing','asset','limits','long'):
        assert m41[tag]==m43[tag]==meta[tag],tag
    assert meta['assembly_inputs']=={**m43['assembly_inputs'],**{'spanver/'+k:v for k,v in ref['scripts'].items()}}
    for tag,name,origin in (('l43','light43',m43),(mode.lower(),family,meta)):
        section=origin[tag]
        assert section['edits']==native.F41 and section['prior_edits']==native.F29
        assert section['native']==m41['l41']['native'] and section['table']==native.NATIVE
        assert section['approvals']==m41['l41']['approvals']
        pinned(HOME/name,section['implementation'])
        assert section['plan']==shafile(HOME/name/'plan.md')
        original=m41 if tag=='l43'else m43
        assert origin['link_programs']=={**original['link_programs'],**{name+'/'+k:v for k,v in section['implementation'].items()}}
    assert ref['prior_product']==m43['product'] and ref['prior_plugin']==m43['plugin'][plugin]
    assert ref['table']==sha(technical['spanver/runtime64.z'])
    pinned(L43,ref['references'])
    pinned(W,ref['transport'])
    core=W/method.split('-')[0].lower()/'core/spanver'
    assert {p.name:shafile(p)for p in core.glob('*.py')}==ref['scripts']
    assert all(ref['scripts'][k]==v for k,v in m43['l43']['scripts'].items())
    assert len(ref['scripts'])==len(m43['l43']['scripts'])+1
    sys.path.insert(0,str(lab))
    adapter=importlib.import_module('adapter47b'if mode=='L47'else'adapter46')
    assert Path(adapter.__file__).parent==lab
    assert adapter.origin(mode)==(r43,m43)
    reduced,notes=adapter.active(mode)
    assert exact_json(reduced)==exact_json(numerical(method)[2]) and notes==meta['reduction']
    assert notes['xgj_parent']==m43['reduction']['full']
    plain=adapter.sources(template[code],template[plugin],m43,meta,PLACEMENT[mode])
    assert set(plain)=={code,plugin}
    if mode=='L46':
        assert all(technical[k]==v for k,v in plain.items())
        adapter.restore(template[model],technical[model])
    else:
        lex=ref['lexical']
        assert lex[plugin]['applied'] and lex[plugin]['removed']==3396 and not lex[code]['applied']
        for path,raw in plain.items():
            assert adapter.spaces47.recover(technical[path],lex[path])==raw
            assert ast.dump(ast.parse(technical[path]))==ast.dump(ast.parse(raw))
            assert adapter.spaces47.identity(technical[path].decode())==adapter.spaces47.identity(raw.decode())
        assert list(sorted(lex[plugin]['compiled']))==list(sorted(VERSIONS))
        assert all(a==z for a,z in lex[plugin]['compiled'].values())
    controls=inspect_paths(method,tests,meta,ref,m43)
    controls.extend([area/b.PACKED,area/'receipt.json',L43/'first/L43/selected.json'])
    models=[*historical,*(core/x for x in ref['scripts']),*(W/k for k in ref['transport'])]
    return models,wrapper,snapshot,controls
def environments():
    pe.require()
    from importlib.metadata import distribution
    dist=[]
    for name,version in pe.VERSIONS.items():
        provider=distribution(name)
        folders=[Path(provider.locate_file(q)) for q in provider.files if q.name in ('METADATA','RECORD') and
                 q.parent.name.endswith('.dist-info') and len(q.parts)==2]
        assert len(folders)==2 and all(pe.SITE in p.parents for p in folders),(name,folders)
        dist.append(dict(name=name,version=version,records=table(folders)))
    interpreters=[]
    code=('import sys,importlib.util,json,zlib,unicodedata,_sre;'
          'print(json.dumps(dict(version=sys.version.split()[0],abi=sys.implementation.cache_tag,platform=sys.platform,'
          'bits=sys.maxsize.bit_length()+1,magic=importlib.util.MAGIC_NUMBER.hex(),unicode=unicodedata.unidata_version,'
          'sre=[_sre.MAGIC,_sre.CODESIZE],zlib=zlib.ZLIB_RUNTIME_VERSION)))')
    for version,py in b.CPYTHONS.items():
        out=subprocess.run([str(py),'-I','-B','-S','-X','utf8','-c',code],cwd=ROOT,env=local_env(ROOT/'scratch'),capture_output=True,timeout=120,check=True)
        report=json.loads(out.stdout)
        assert report['version']==version and report['bits']==64 and report['platform']=='win32'
        dll=py.parent/('python'+''.join(version.split('.')[:2])+'.dll')
        interpreters.append(dict(**report,binaries=table([py,dll,py.parent/'python3.dll'])))
    assert shafile(exe.BUILDER)==exe.BUILDER_HASH and shafile(exe.ENTRY)==exe.ENTRY_HASH
    assert shafile(pe.CP310)=='3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'
    tools=[exe.BUILDER,exe.ENTRY,pe.READER,pe.PYZ,pe.SITE/'PyInstaller/bootloader/Windows-64bit-intel/run.exe']
    tools.extend([lossless.NODE,pe.SITE/'PyInstaller/archive/writers.py',pe.SITE/'PyInstaller/building/utils.py'])
    return dict(system=list(sys.getwindowsversion()),interpreters=interpreters,distributions=dist,tools=table(tools),
        zip_stamp=list(b.STAMP),native_epoch=1798243200,native_flags=FLAGS,zip_limit=b.CAP,exe_limit=exe.CAP,
        hashseed='0',cpu_mask=128,job_bytes=3221225472)
def prepare(method):
    if method not in FORM:raise ValueError('Unexpected method')
    mode,family,run,*_=FORM[method]
    native.require()
    xp.check_plan()
    xm.check_plan()
    area,tests,meta=anchors(method)
    path,full,active,cfg=numerical(method)
    model,virtual,snapshot,controls=bindings(method,area,tests,meta)
    assert meta['theta']==sha(json_bytes(full['theta']))
    assert meta['plugin_model']==sha(json_bytes(active))
    assert meta['model_json']==sha(exact_json(dict(cfg,name='TECH-'+method)))
    assert meta['source_listing']==sha(b.listing(b.initial(b.SOURCE)))
    def paths(items):return [Path(v['path'])for v in items]
    sources=snapshot['sources']
    models=paths(sources['plugin'])+model+[path]
    programs=paths(sources['programs'])+[ROOT/k for k in SYS]
    plans=paths(sources['plans'])+[ROOT/'plan.md']
    controls+=paths(snapshot['engineering']['controls'])
    for place,group in ((R40,HISTORY),(L43,BASELINE),(HOME/family,FILES[mode])):
        for name in group:
            target=programs if name.endswith('.py') else plans if name.endswith('.md') else controls
            target.append(place/name)
    if mode=='L46':controls.append(HOME/family/'audit-main/start.json')
    pinned(ROOT,{"plan.md":"c937c47e56dbc7fcc79b22d0dbe924f5f147e372b5e26397929debda5877d4eb","native45.py":"01114f2cf867ca00223e379b254f64a46d3dedc4720c27bd82a2dcf56899d45b","container45.py":"484e82cac410f6a78072f2364177398bc5ecca49dc80410ebfd11e9e8dd3a783","bind45.py":"6c1fd68efd5a3a4818991b139e858c8d71b73faa9005e1325b462dcd9d378763","release45.py":"f5ec803f933a3e6a1c670721b05372fb3d18e89f86345a359bb860b86ee41350","control-a/failure.json":"b6cfd3902d968e44c02378ce42af53147a90a905dc419b25f4e8a8fdfcb79777"})
    plans.append(ROOT/'repair45.md')
    programs.extend(ROOT/n for n in ('bind45.py','container45.py','release45.py'))
    controls.append(ROOT/'control-a/failure.json')
    env=environments()
    assert json.loads(receipt(env))==snapshot['environment']
    candidate=dict(schema=cfg['schema'],method=method,mode=mode,recipe=full['recipe'],version=b.VERSION,
        model_json=sha(exact_json(cfg)),theta=sha(json_bytes(full['theta'])),plugin_model=sha(json_bytes(active)),
        full=meta['reduction']['full'],active=meta['reduction']['active'],reduction=meta['reduction'],
        long=cfg['long'],limits=list(b.wrapper.LIMITS),calibration=b.wrapper.CI,entry63=b.wrapper.E2_SOURCE,
        web=xp.RESULT,linked_source=meta['assembly_inputs'],template_wrapper=virtual,edits=native.F41,legacy_edits=native.F29,
        plugin=meta['plugin']['spanver/plugin64.py'],placement=note(meta)['placement'])
    ref=dict(template29=snapshot['engineering']['template29'],template41=snapshot['engineering']['zip'],template43=note(meta)['reference'],zip=meta['zip'],product=meta['product'],model_json=meta['model_json'],model_packed=meta['model_packed'],
        resource=meta['asset']['payload'],graph=meta['training_graph']['graph_sha'],controls=table(controls))
    assert candidate['model_json']!=ref['model_json']
    value=dict(schema='release-input.2',generation='R45',procedure=PLAN,root=str(ROOT),method=method,configuration=candidate,
        sources=dict(original=sources['original'],plugin=table(models),browser=sources['browser'],programs=table(programs),plans=table(plans)),
        environment=env,engineering=ref,acceptance=False,approved_build=False)
    return json.loads(receipt(value))
def verify(data,expected,method,current=None):
    if not re.fullmatch('[0-9a-f]{64}',expected) or sha(data)!=expected:raise ValueError('Untrusted input SHA-256')
    fresh=prepare(method) if current is None else current
    if method not in FORM or fresh['method']!=method or receipt(fresh)!=data:raise ValueError('Input changed or wrong method')
    return fresh
