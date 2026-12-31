"""R52. Inputs are reconstructed from R45, old TECH and separately verified L48."""
from pathlib import Path
import sys,ast,json,subprocess,os,re,zlib,copy
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
W=HOME.parent
HISTORY=HOME/'release45'
TECH=HOME/'light48'
sys.path[:0]=[str(ROOT),str(HOME),str(HOME/'light28'),str(HISTORY)]
import bundle64 as b,pe64 as pe,win52 as exe,native52 as native,lossless
from bundle64 import shafile,sha,read,receipt,json_bytes
from release_archive64 import files_from,CACHES,canonical_source,CODE,MODEL
from budget128 import local_env
from codec64 import exact_json
PLAN=native.PLAN
ARCHIVE={
  "plan.md": "c937c47e56dbc7fcc79b22d0dbe924f5f147e372b5e26397929debda5877d4eb",
  "repair45.md": "c882e244addd9364880c5971dc958eb23b839bbc70f81ed201d0cd145c70b195",
  "native45.py": "01114f2cf867ca00223e379b254f64a46d3dedc4720c27bd82a2dcf56899d45b",
  "container45b.py": "c5b0a193ab3676e86397852fb7e949227f6c17ced2ea45571f592e0a255fe362",
  "bind45b.py": "bdaed93ee4b98afa5d1eff0e747cddd6068c2c9e0479dc7f22ac670468c7dff7",
  "release45b.py": "844c19a0c76a054f4f2437acc8faae55dc33479047bec344a5b3ded37d237600",
  "control-b/summary.json": "62eb2b1fbb6de1b8f456a7dd2ae3d90edebf3d1d5cb36db1bd889594e358c698",
  "control-b/inputs/XGP-196.json": "e7cacc11d89a3336b43f2c8c8cb3ba059b5aaee56969daac6d68ed267d70d530",
  "control-b/inputs/XGO-5.json": "3db89f9df09104756988f2b03b08ab92b71015e47777eb60ed6a14b8be0f5c82",
  "trusted-checks.txt": "986ecb4ecd9bb3432920f424082aeff4ad77d53cb924c172c518ebc64d224ba6",
  "README.md": "45890d47426ddbdee14ea4e828790404b8ebf2bbd9394818d39d7229d395216d",
  "TECHNICAL.md": "d8263cea03109b17d2d9700b6802a4f903e6a43312ba2611b890c8ce7b61a50c"
}
VERIFIED={
  "second/L48/selected.json": "4e3e5bc403f63202692b3f8d10f4db94de7c380d5283f00b9dd7377f25a27bb1",
  "audit01/summary.json": "bfccefdd81a9597a9886a3f181f41ae29b8fc53fd0d5d380418cb178db4586d8",
  "audit01/edges/edge.json": "728b47346064cb39d95fad22125be43f1c213b924a897985f8e741a0a360665a",
  "build48b.py": "d850f3eb721d9f0af809da1bd491ed3c1df4250d225051c81bfe11dccc8ecbe3",
  "validate48b.py": "04de271c7641729c3282ae6faab55a92e94c925b734982eb0d3a275441037568",
  "test48.py": "4a2919344a8441b58de24f0b0668bb9c6520939fc073ba104a10bfda1ee62870",
  "stage48.py": "5406493fd10f74d92427a19c91fbd55a716b5493c74602eee97846ca08ba0792",
  "probe48.py": "0dc741af10d13bbe706f0f3233fd6be0916ae05bb8ab9be05ac679a824808fc3",
  "edge48.py": "a9c590c5da184ccf40311fac2b649d8fcbb8a8c662d38ef43450b4b6a726acb6",
  "envelope48.py": "e450e57a388ab5f97a1d4e17d19c03b24d0392906c0923d83db646981efc5a3e",
  "cli48.py": "fcedfb63dd01d0a11f64734ca4a3b8090ff0def018aa2e4017549dc9162d7c6b",
  "testv26.py": "5f80ab5e865b0507a58f2cd930ba3da55a67ad60fa3e6b72467649908bb2674c",
  "trace48a.py": "b5dacfc06b9cfa54036ee4cd7677592cca0d1a5570efc6dbaf1a37e187fb7d70"
}
def pinned(place,rows):
    for name,value in rows.items():
        file=place/name
        assert file.resolve(strict=True)==file and shafile(file)==value,name

pinned(HISTORY,ARCHIVE)
import bind45b as previous
assert Path(previous.__file__)==HISTORY/'bind45b.py'
identity=previous.identity
table=previous.table
VERSIONS=previous.VERSIONS
RECIPE=previous.RECIPE
FLAGS=previous.FLAGS[:10]+['--hidden-import','spanver.plugin64']+previous.FLAGS[10:]
assert previous.FLAGS[8:10]==['--collect-data','spanver']and previous.FLAGS[10]=='--exclude-module'
FORM={'XGP-196':['L48','light48','second','4dd06789826589154026d7dd7d7dcbd44923a54f3eb9f094e2917a8319d165c5','467e18cee5c9009f27b53ece0d44288a6b810ddc8f4adef13202772a2a1a299d',*previous.FORM['XGP-196'][5:]],'XGO-5':previous.FORM['XGO-5']}
SYS=['plan.md','bind52b.py','container52b.py','native52.py','nativebuild52.py','win52.py','release52b.py']
BODY={'spanver/__pycache__/product.cpython-310.pyc':'97c17459894bc3eac021e60a6b1acc31c039c2f76ba6bf2aa431b4e0cf03dd9c',
      'spanver/__pycache__/product.cpython-312.pyc':'1ca928f51e7e90c02f9cbfe4e847836329ad63280c6c6f615da6da2a84dc7b1f'}
def numerical(method):
    # XGP retains the original, independent 46-by-3 projection from port47.
    path,full,reduced,cfg=previous.numerical(method)
    assert sha(exact_json(full))==FORM[method][5]and sha(exact_json(reduced))==FORM[method][6]
    return path,full,reduced,cfg
def anchors(method):
    if method=='XGO-5':return previous.anchors(method)
    mode,family,run,expected,digest,full,active=FORM[method]
    assert mode=='L48'and TECH==HOME/family
    pinned(TECH,VERIFIED)
    area=TECH/run/mode/'full'/method/mode/'standard'
    selected=json.loads(read(TECH/run/mode/'selected.json'))
    assert TECH/selected['path']==area and selected['placement']=='full'
    assert selected['shell']['files_ok']==selected['count']==86 and selected['shell']['success']
    assert selected['checked']and selected['deterministic']and selected['reserve_pass']
    assert selected['static_check']=='validate48b.py'and not selected['exe_preflight']
    assert selected['receipt']==digest==shafile(area/'receipt.json')
    assert selected['sha256']==expected==shafile(area/b.PACKED)
    data=json.loads(read(area/'receipt.json'))
    assert data['zip']==expected and data['zip_bytes']==594584 and data['zip_pass']
    assert data['identical_rebuild']and data['name']=='TECH-'+method and data['demo']is True
    assert data['link']['mode']==mode and data['reduction']['full']==full and data['reduction']['active']==active
    assert data['reduction']['recipe']==RECIPE[method]and data['bytecode']==VERSIONS
    assert data['entry63']==exe.ENTRY63 and data['product']=='74940eb4f00d07f28779085bfc262f5d89d7a644a8f818180d014ef3cbf7bf53'
    assert data['projection']['source']=='0667525a2b941d28a723c8301698656da1e9bb1e112df4e60025ca651827baf6'
    assert data['plugin']['spanver/plugin64.py']==exe.PLUGIN and data['asset']['payload']==native.NATIVE
    assert data['l48']['body_sha256']==BODY and data['l48']['placement']=='full'
    pinned(HOME,data['l48']['proof'])
    pinned(HOME,data['l48']['implementation'])
    return area,TECH/'audit01/summary.json',data
def historical(method):
    pinned(HISTORY,ARCHIVE)
    control=HISTORY/'control-b'
    inp=control/'inputs'/(method+'.json')
    summary=json.loads(read(control/'summary.json'))
    row=summary['methods'][method]
    assert summary['generation']=='R45'and summary['schema']=='release-control.2'
    assert not any(summary[k]for k in ('release_built','executed','measured','accepted'))
    assert identity(inp)==row['input'] and all(row['rejected'].values())and len(row['rejected'])>=14
    old=json.loads(read(inp))
    assert old['procedure']==ARCHIVE['plan.md']and old['generation']=='R45'and old['method']==method
    assert old['schema']=='release-input.2'and not old['approved_build']and not old['acceptance']
    assert row['source_count']=={k:len(v)for k,v in old['sources'].items()}
    for group in (*old['sources'].values(),old['engineering']['controls']):
        for target in group:assert identity(Path(target['path']))==target
    area,tests,meta=previous.anchors(method)
    evidence=Path(row['audit']['path'])
    assert evidence==control/(method+'-existing.json')and identity(evidence)==row['audit']
    values=json.loads(read(evidence))
    assert values['technical']['zip']==row['existing_zip']==identity(area/b.PACKED)
    assert values['technical']['receipt']==identity(area/'receipt.json')
    assert values['shell']['success']and values['shell']['files_ok']==86
    model,wrapper,old40,controls=previous.bindings(method,area,tests,meta)
    assert previous.exe.validate(area,meta['zip'])==meta
    q=old['configuration']
    assert old['engineering']['zip']==meta['zip']and q['template_wrapper']==wrapper
    assert q['full']==meta['reduction']['full']and q['active']==meta['reduction']['active']
    assert old40['generation']=='R40' and q['linked_source']==meta['assembly_inputs']
    return old,area,tests,meta,[evidence,*controls,*model]
def audit48(earlier,oldtests,parent,area,tests,meta):
    tracked=[]
    def record(path):
        tracked.append(path)
        return json.loads(read(path))
    prev,index=files_from(read(earlier/b.PACKED))
    files,rows=files_from(read(area/b.PACKED))
    assert prev.keys()==files.keys()and len(files)==86
    assert exe.validate(area,meta['zip'])==meta
    origin=meta['l48']
    assert origin['reference']==parent['zip'] and origin['receipt']==shafile(earlier/'receipt.json')
    assert origin['source_mode']=='L47'and origin['prior_entry']==parent['entry63']==b.wrapper.E2_SOURCE
    assert origin['prior_product']==parent['product'] and origin['prior_plugin']==parent['plugin']['spanver/plugin64.py']
    assert origin['edits']==native.F41 and origin['prior_edits']==native.F29 and origin['linked_plugin']
    assert origin['native']==parent['l47']['native'] and origin['table']==native.NATIVE
    assert meta['link_programs']=={**parent['link_programs'],**origin['implementation']}
    for key in ('l38','l41','l43','l47','theta','asset','model_json','model_packed','long','limits',
                'reduction','web','calibration','source_listing','assembly_inputs','name','version','plugin_model'):
        assert meta[key]==parent[key],key
    sys.path[:0]=[str(TECH)]
    import fit48,integrate48,stage48
    for module in (fit48,integrate48,stage48):assert Path(module.__file__).parent==TECH
    assert {n for n in files if files[n]!=prev[n]}==set(origin['changed'])==fit48.MUTABLE
    assert len(origin['changed'])==8 and origin['reused']==78
    full=fit48.e.original()
    input_product,input_plugin=full['product.py'],full['plugin64.py']
    program,adapter=integrate48.transform(input_product,input_plugin)
    assert adapter==files[fit48.s.BRIDGE] and sha(program)==fit48.RAW_PRODUCT
    assert files[fit48.ENTRY]==fit48.full_entry(prev[fit48.ENTRY])
    assert origin['share']=='full'and origin['e2']==meta['entry63']
    assert set(origin['lexical'])=={CODE}
    compressed=record(TECH/'estimates/combined/spaces.json')
    lex=origin['lexical'][CODE]
    assert lex==compressed['lexical'] and lex['applied']and lex['removed']==24282
    assert compressed['files']==origin['compressed']and compressed['total']==meta['zip_bytes']
    assert fit48.spaces48.recover(files[CODE],lex)==program
    assert fit48.spaces48.identity(files[CODE].decode())==fit48.spaces48.identity(program.decode())
    assert ast.dump(ast.parse(files[CODE]))==ast.dump(ast.parse(program))
    assert files[CODE].split(fit48.spaces48.PREFIX.encode(),1)[1].startswith(input_product.split(fit48.spaces48.PREFIX.encode(),1)[1])
    assert meta['projection']==dict(parent['projection'],source=sha(program))
    for key,h in BODY.items():
        prior=TECH/'preflight/third/cache'/key
        tracked.append(prior)
        assert files[key][:8]==read(prior)[:8] and files[key][16:]==read(prior)[16:]and sha(files[key][16:])==h
    build=TECH/'second/L48'
    assert record(build/'start.json')['anchors']==origin['proof']
    for n in (1,2):
        signature=record(build/('rebuild-'+str(n)+'.json'))
        draft=meta.copy()
        assert draft.pop('identical_rebuild') is True
        assert signature==dict(sha256=meta['zip'],size=len(read(area/b.PACKED)),normalized_receipt=sha(receipt(draft)))
        evidence=record(build/('diagnostic-'+str(n)+'.json'))
        assert evidence['body']==BODY and set(evidence['pair'])==set(VERSIONS)
        for x,y in evidence['pair'].values():assert len(x)==64 and x==y
    assert origin['sv26']==record(TECH/'v26-results/first/complete.json')['control']
    reports=record(tests)
    assert all(reports[k] is False for k in ('release','official','speed','exe_launch','full_training'))
    assert reports['compatibility']is True and reports['start']==shafile(tests.parent/'start.json')
    proof=record(tests.parent/'start.json')
    for file,body in stage48.support().items():
        assert body==read(TECH/file)and sha(body)==proof['scripts'][file]
    pinned(HOME,proof['sources'])
    assert proof['program']==shafile(TECH/'test48.py')
    assert proof['zip']==meta['zip'] and proof['receipt']==shafile(area/'receipt.json')
    assert proof['selected']==VERIFIED['second/L48/selected.json']
    old=record(oldtests)['report']['L47']
    before_edges=record(oldtests.parent.parent/'edges/edge.json')['jobs']['L47']
    current=reports['report']['L48']
    after_edges=record(tests.parent/'edges/edge.json')['jobs']['L48']
    assert current['numerical']==old['numerical']and current['fingerprints']
    assert current['archive']==meta['zip']and current['receipt']==proof['receipt']
    group=current['reports']
    assert group.keys()==old['reports'].keys()and len(group)==4 and after_edges.keys()==before_edges.keys()
    diagnostics=record(TECH/'preflight/third/result.json')['reports']
    v26=record(TECH/'v26-results/first/complete.json')
    for k,row in group.items():
        assert row['mode']=='L48'and row['reference']=='L47'
        assert receipt(dict(row,mode='L47'))==receipt(old['reports'][k])
        assert row==record(tests.parent/'L48'/(k+'.json'))
        trace=record(tests.parent/'traces'/(k+'.json'))
        assert len(trace.pop('stable'))==18 and trace['digest']==reports['trace'][k]
        assert trace['cases']==18 and trace['long']==5 and trace['resources']==11741 and trace['constants']==6439
        style='cache'if row['kind']=='standard'else'source'
        assert trace==diagnostics[row['python']]['new-'+style]
        assert trace['compiler']==([]if style=='cache'else['product.py'])
        branch=record(tests.parent/'v26'/(k+'.json'))
        assert branch in v26['checks'] and branch['python']==row['python']
        assert branch['compressed_identical'] and branch['vertices']==9536 and branch['trees']==400
        assert branch['damaged_common']==8 and branch['damaged_v2']==15 and branch['predict']==34
        label=row['python']+'-'+row['kind']
        extra=after_edges[label]
        assert extra==record(tests.parent/'edges'/('L48-'+label+'.json'))
        assert extra['mode']=='L48'and receipt(dict(extra,mode='L47'))==receipt(before_edges[label])
    assert len(set(reports['trace'].values()))==1
    return tracked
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
    tools=[exe.BUILDER,exe.PRIOR,exe.ENTRY,pe.READER,pe.PYZ,pe.SITE/'PyInstaller/bootloader/Windows-64bit-intel/run.exe']
    tools.extend([lossless.NODE,pe.SITE/'PyInstaller/archive/writers.py',pe.SITE/'PyInstaller/building/utils.py'])
    return dict(system=list(sys.getwindowsversion()),interpreters=interpreters,distributions=dist,tools=table(tools),
        zip_stamp=list(b.STAMP),native_epoch=1798243200,native_flags=FLAGS,zip_limit=b.CAP,exe_limit=exe.CAP,
        hashseed='0',cpu_mask=128,job_bytes=3221225472)

def prepare(method):
    if method not in FORM:raise ValueError('Unknown method')
    native.require()
    exe.require()
    previous.xp.check_plan()
    previous.xm.check_plan()
    old,carrier,othertests,parent,controls=historical(method)
    area,tests,meta=anchors(method)
    model,full,active,cfg=numerical(method)
    mode=FORM[method][0]
    candidate=copy.deepcopy(old['configuration'])
    assert candidate['full']==shafile(model)==FORM[method][5] and candidate['active']==sha(exact_json(active))
    assert candidate['plugin_model']==meta['plugin_model']==sha(json_bytes(active))
    assert candidate['recipe']==full['recipe']and cfg['schema']==candidate['schema']
    assert candidate['model_json']==sha(exact_json(cfg))and candidate['theta']==sha(json_bytes(full['theta']))
    assert meta['model_json']==sha(exact_json(dict(cfg,name='TECH-'+method)))
    assert candidate['long']==cfg['long']and candidate['linked_source']==meta['assembly_inputs']
    assert meta['source_listing']==sha(b.listing(b.initial(b.SOURCE)))
    assert candidate['edits']==native.F41 and candidate['legacy_edits']==native.F29
    prior=old['engineering']
    programs=[Path(row['path'])for row in old['sources']['programs']]
    plans=[Path(row['path'])for row in old['sources']['plans']]
    controls.extend(Path(row['path']) for row in prior['controls'])
    controls.extend([model,area/b.PACKED,area/'receipt.json',tests])
    dependencies=[HISTORY/k for k in ARCHIVE]+[ROOT/k for k in SYS]
    if method=='XGP-196':
        controls.extend(audit48(carrier,othertests,parent,area,tests,meta))
        dependencies.extend(TECH/k for k in VERIFIED)
        dependencies.extend(HOME/k for k in {**meta['l48']['implementation'],**meta['l48']['proof']})
        candidate.update(mode=mode,placement='full',entry63=exe.ENTRY63,plugin=exe.PLUGIN)
    else:
        assert method=='XGO-5' and area==carrier and parent==meta and candidate['mode']=='L46'
    assert candidate['mode']==mode and candidate['placement']==meta[mode.lower()]['placement']
    for path in dependencies:
        output=programs if path.suffix=='.py'else plans if path.suffix=='.md'else controls
        output.append(path)
    sources=dict(old['sources'],programs=table(programs),plans=table(plans))
    env=environments()
    previous_env=old['environment']
    expected=dict(previous_env,native_flags=FLAGS,tools=table([Path(row['path'])for row in previous_env['tools']]+[exe.BUILDER]))
    assert expected==json.loads(receipt(env))
    reference=dict(prior,zip=meta['zip'],product=meta['product'],model_json=meta['model_json'],model_packed=meta['model_packed'],
                   resource=meta['asset']['payload'],graph=meta['training_graph']['graph_sha'],controls=table(controls))
    assert candidate['model_json']!=reference['model_json']
    value=dict(schema='release-input.2',generation='R52',procedure=PLAN,root=str(ROOT),method=method,
               configuration=candidate,sources=sources,environment=env,engineering=reference,acceptance=False,approved_build=False)
    return json.loads(receipt(value))
def verify(data,expected,method,current=None):
    if not re.fullmatch('[0-9a-f]{64}',expected) or sha(data)!=expected:raise ValueError('Untrusted input SHA-256')
    fresh=prepare(method) if current is None else current
    if method not in FORM or fresh['method']!=method or receipt(fresh)!=data:raise ValueError('Input changed or wrong method')
    return fresh
