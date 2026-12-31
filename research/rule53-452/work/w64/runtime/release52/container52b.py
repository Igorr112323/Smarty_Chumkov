"""Release-source and ZIP identity checks. No archive is created during control or check."""
from pathlib import Path
import sys,io,json,zipfile,zlib,ctypes as ct,ast,base64,struct,subprocess
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
sys.path[:0]=[str(ROOT),str(HOME),str(HOME/'light28')]
import bundle64 as b,win52 as engine,native52
from bundle64 import read,shafile,receipt,sha,write,listing,json_bytes
from bind52b import anchors,identity,FORM,VERSIONS,numerical,PLAN
from codec64 import exact_json
from budget128 import local_env
from release_archive64 import files_from,canonical_source,windows,CODE,ASSET,MODEL,CACHES
from p4pack64 import standard_zip
from native52 import asset_details
import lossless as l
SUMS='SHA256SUMS.txt'
MUTABLE={'README.txt',SUMS,CODE,MODEL,*CACHES}
def worker(argv,raw):
    r=subprocess.run(argv,input=raw,cwd=ROOT,env=local_env(ROOT/'scratch'),capture_output=True,timeout=300)
    if r.returncode or r.stderr:raise ValueError((r.returncode,r.stderr.decode('utf8','replace')[:1400]))
    return r.stdout
def caches(raw):
    result={}
    blob=b.json_bytes({CODE:base64.b64encode(raw).decode('ascii')})
    for version,py in b.CPYTHONS.items():
        more=['-X','no_debug_ranges'] if version=='3.12.14' else []
        p=worker([str(py),'-B','-S','-X','utf8',*more,str(HOME/'byte64.py'),version],blob)
        files={k:base64.b64decode(v,validate=True) for k,v in json.loads(p).items()}
        assert len(files)==1 and not result.keys()&files.keys()
        assert all(v[4:8]==b'\3\0\0\0' for v in files.values())
        result.update(files)
    assert result.keys()==CACHES
    return result
def encode(rows):
    raw=b''.join(struct.pack('<I',len(v))+v for v in rows)
    packed=worker([str(l.NODE),'--single-threaded','--max-old-space-size=512',str(l.ENC)],raw)
    i=0;out=[]
    for v in rows:
        n,=struct.unpack_from('<I',packed,i);i+=4
        stream=packed[i:i+n];i+=n
        l.verify(v,stream)
        out.append(stream)
    assert i==len(packed)
    return out
def exactly_once(source,old,new):
    if source.count(old)!=1:raise ValueError('Expected unique TECH marker')
    return source.replace(old,new)
def guide(value,method):
    text=value.decode('utf8')
    text=exactly_once(text,'TECH-'+method,method)
    text=exactly_once(text,'Демонстрационная сборка для инженерной проверки. Не оценивает качество.',
             'Исследовательская версия. Для приёмки требуется отдельное подтверждение.')
    text=exactly_once(text,'Техническая сборка с F41.','Включена коррекция F41.')
    return text.encode('utf8')
def named(source,old,changes):
    result=source
    for k,v in (('NAME','name'),('NUMERIC_SHA','model_json'),('MODEL_SHA','model_packed')):
        first=(k+' = '+repr(old[v])+'\n').encode('utf8')
        second=(k+' = '+repr(changes[v])+'\n').encode('utf8')
        result=exactly_once(result,first,second)
    assert canonical_source(result,changes)==canonical_source(source,old)
    return result
def zip_attempt(method,pin):
    """Only use in the separately authorized zip phase. Contents and layout come from a checked TECH."""
    root,_,old=anchors(method)
    assert pin['generation']=='R52' and pin['method']==method and pin['procedure']==PLAN and pin['engineering']['zip']==old['zip']
    assert engine.validate(root,old['zip'])==old
    original,streams=l.original(read(root/b.PACKED))
    assert len(original)==86
    # Verify the entire carrier before writing any proposed output.
    verified,trusted=examine(root,old['zip'],method)
    assert original==trusted and verified['count']==86
    _,full,active,cfg=numerical(method)
    assert cfg['name']==method and cfg['theta']==full['theta']
    plain=exact_json(cfg)
    assert exact_json(dict(cfg,name=old['name']))==zlib.decompress(original[MODEL])
    compressed,=encode([plain])
    wrapped=b'\x78\xda'+compressed+struct.pack('>I',zlib.adler32(plain))
    packed=min((zlib.compress(plain,9),wrapped),key=len)
    assert zlib.decompress(wrapped)==plain
    assert zlib.decompress(packed)==plain and sha(plain)==pin['configuration']['model_json']
    delta=dict(name=method,model_json=sha(plain),model_packed=sha(packed),content_sha=sha(plain),model_bytes=len(packed))
    program=named(original[CODE],old,delta)
    files={k:v for k,v in original.items() if k not in MUTABLE}
    files.update({CODE:program,MODEL:packed,'README.txt':guide(original['README.txt'],method),**caches(program)})
    baseline={sha(v):streams[k] for k,v in files.items() if k not in MUTABLE}
    standard,allfiles,choices=standard_zip(files,baseline)
    assert allfiles.keys()==original.keys()
    assert {k for k in allfiles if allfiles[k]!=original[k]}==MUTABLE
    initial,prior=l.original(standard)
    assert initial==allfiles
    which=sorted(k for k in MUTABLE if prior[k][1]==8 and len(initial[k])>=1500)
    result,record=l.optimized(initial,prior,which,pack=encode)
    expanded,index=files_from(result)
    assert expanded==initial and len(standard)-record['gain']==len(result)
    compression={k:old['compression'][k] if k not in MUTABLE else
                 record['choices'][k] if record['choices'][k][2]==-1 else choices[k] for k in sorted(initial)}
    assert all(compression[k][:2]==[v['method'],v['packed']] for k,v in index.items())
    body=dict(old,**delta)
    body.pop('identical_rebuild')
    body['projection']=dict(old['projection'],source=sha(program))
    body.update(zip=sha(result),zip_bytes=len(result),zip_pass=len(result)<=b.CAP,product=sha(program),demo=False,
        code=sha(json_bytes({k:sha(v) for k,v in expanded.items() if k.endswith('.py')})),
        expanded=sum(map(len,expanded.values())),manifest=sha(expanded[SUMS]),compression=compression,
        attempts=[dict(old['attempts'][-1],bytes=len(result))],
        release52=dict(generation='R52',procedure=PLAN,engineering=old['zip'],input=sha(receipt(pin)),delta=sorted(MUTABLE),
             old_product=old['product'],old_manifest=old['manifest'],reused=80,standard_bytes=len(standard),
             encoder=l.setup(),changed_streams=record['records']))
    return result,body
def examine(area,expected,method,pin=None):
    """pin=None is inspection of an existing trusted technical ZIP only."""
    root,_,reference=anchors(method)
    area=Path(area)
    if pin is None:assert area==root and expected==reference['zip']
    data=read(area/b.PACKED)
    assert sha(data)==expected
    current=json.loads(read(area/'receipt.json'))
    assert current['zip']==expected and current['zip_bytes']==len(data)<=b.CAP
    assert current['identical_rebuild'] and current['zip_pass'] and current['version']==b.VERSION
    assert current['name']==('TECH-' if pin is None else '')+method and current['demo']==(pin is None)
    assert current['bytecode']==VERSIONS and current['bytecode_no_debug_ranges']==['3.12.14']
    assert current['link']['mode']==FORM[method][0]
    source='0667525a2b941d28a723c8301698656da1e9bb1e112df4e60025ca651827baf6' if method=='XGP-196' and pin is None else current['product']
    assert current['projection']['source']==source and current['projection']['table']==current['asset']['payload']
    files,index=files_from(data)
    assert len(files)==current['count']==86 and sum(map(len,files.values()))==current['expanded']
    assert sha(files['SHA256SUMS.txt'])==current['manifest']
    assert all(read(area/'app'/n)==v for n,v in files.items())
    assert {p.relative_to(area/'app').as_posix() for p in (area/'app').rglob('*') if p.is_file()}==set(files)
    original=files if pin is None else files_from(read(root/b.PACKED))[0]
    assert files.keys()==original.keys()
    allowed={'README.txt','SHA256SUMS.txt',CODE,MODEL,*CACHES}
    changed=sorted(n for n in files if files[n]!=original[n])
    assert set(changed)==(set() if pin is None else allowed)
    assert canonical_source(files[CODE],current)==canonical_source(original[CODE],reference)
    for key in ('source_listing','entry63','web','calibration','theta','plugin_model','reduction','asset','assembly_inputs','training_graph'):
        assert current[key]==reference[key],key
    assert all('spanver/'+name in files for name in b.RESOURCES)
    assert all(sha(files[k])==v for k,v in current['plugin'].items())
    assert sha(files['spanver/entry63.py'])==(engine.ENTRY63 if method=='XGP-196'else b.wrapper.E2_SOURCE)
    if method=='XGP-196':
        assert current['l48']==reference['l48']
        assert sha(files['spanver/tree_model.py'])==engine.DECODER
        assert sha(files['spanver/ranker_weights_v26.zlib'])==engine.SV26
        assert sha(files['spanver/plugin64.py'])==engine.PLUGIN
        assert current['source_original']==reference['source_original']
        technical=named(files[CODE],current,reference)
        assert technical==original[CODE] and sha(technical)==reference['product']
        sys.path.insert(0,str(HOME/'light47'))
        from spaces47 import recover
        assert sha(recover(technical,reference['l48']['lexical'][CODE]))=='0667525a2b941d28a723c8301698656da1e9bb1e112df4e60025ca651827baf6'
    assert sha(files['spanver/web.py'])==current['web']
    assert sha(files['spanver/share_calibration.json'])==b.wrapper.CI
    assert sha(files[CODE])==current['product']
    assert sha(json_bytes({n:sha(v) for n,v in files.items() if n.endswith('.py')}))==current['code']
    assert all([d['method'],d['packed']]==current['compression'][n][:2] for n,d in index.items())
    assert sha(files[MODEL])==current['model_packed'] and len(files[MODEL])==current['model_bytes']
    raw=zlib.decompress(files[MODEL])
    cfg=json.loads(raw)
    assert exact_json(cfg)==raw and sha(raw)==current['model_json']==current['content_sha']
    assert cfg['name']==current['name'] and cfg['theta']==cfg['model']['theta']
    assert sha(json_bytes(cfg['theta']))==current['theta'] and sha(json_bytes(cfg['model']))==current['plugin_model']
    assert sha(exact_json(cfg['model']))==current['reduction']['active']
    assert cfg['long']==b.wrapper.LONG and cfg['schema']==b.wrapper.SCHEMA
    tech=json.loads(zlib.decompress(original[MODEL]))
    assert exact_json(dict(cfg,name=tech['name']))==exact_json(tech)
    if pin is not None:
        q=pin['configuration']
        assert pin['method']==method and q['method']==method
        assert all(current[k]==q[k] for k in ('model_json','theta','plugin_model','reduction','web','calibration','entry63','long','limits'))
        assert q['linked_source']==current['assembly_inputs'] and q['recipe']==cfg['model']['recipe']
        assert q['full']==current['reduction']['full'] and q['active']==current['reduction']['active']
        assert pin['engineering']['resource']==sha(files[ASSET])
    assets=asset_details(files[ASSET],current)
    rebuilt=caches(files[CODE])
    # Short responses identify the same active method and detector. E2 retains its own detector name.
    tree=ast.parse(files[CODE])
    def labels(key):
        owner,=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==key]
        result={}
        for q in ast.walk(owner):
            if isinstance(q,ast.keyword) and q.arg in ('method','detector'):
                assert q.arg not in result
                result[q.arg]=ast.dump(q.value)
        return result
    active_name=ast.dump(ast.parse("cfg['name']",mode='eval').body)
    long_name=ast.dump(ast.parse("LONG['name']",mode='eval').body)
    assert labels('_run_plugin64')==dict(method=active_name,detector=active_name)
    assert labels('_long')==dict(method=active_name,detector=long_name)
    expected_native=native52.predicted(files,method)
    if pin is not None:
        assert current['release52']['generation']=='R52' and current['release52']['procedure']==PLAN
        assert current['release52']['engineering']==reference['zip']
        assert current['release52']['input']==sha(receipt(pin))
        assert current['release52']['delta']==sorted(MUTABLE)
        assert files['README.txt']==guide(original['README.txt'],method)
        assert files[CODE]==named(original[CODE],reference,current)
        assert sha(files['spanver/plugin64.py'])==pin['configuration']['plugin']
        assert expected_native['edits_sha']==pin['configuration']['edits']
        assert raw==exact_json(numerical(method)[3])
    else:
        assert exact_json(dict(numerical(method)[3],name='TECH-'+method))==raw
    if method=='XGP-196'and pin is None:
        assert {k:sha(v[16:])for k,v in rebuilt.items()}==current['l48']['body_sha256']
    assert set(rebuilt)==CACHES and all(files[n]==v and v[4:8]==b'\3\0\0\0' for n,v in rebuilt.items())
    summary=dict(zip=identity(area/b.PACKED),receipt=identity(area/'receipt.json'),manifest=current['manifest'],
        expanded=current['expanded'],members=index,resource=assets,pep552={k:v[:16].hex() for k,v in rebuilt.items()},
        predicted_native=expected_native,count=len(index),model_json=current['model_json'],model_packed=current['model_packed'],product=current['product'],
        changed_from_technical=changed,checked_hash=True,crc=True,exact_rebuilt_caches=True)
    return summary,files
