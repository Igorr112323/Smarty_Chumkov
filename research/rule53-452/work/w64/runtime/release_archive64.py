"""Independent checks on a trusted 0.4.1 XP or XM archive. Never imports the product."""
from pathlib import Path
import sys,io,json,zipfile,zlib,ctypes as ct,ast
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import bundle64 as b,shell64 as win,standard64
from bundle64 import read,shafile,receipt,sha,write,listing,json_bytes
from release_inputs64 import anchors,identity,FORM,VERSIONS
from codec64 import exact_json
from pe64 import safe
MARKERS=('NAME','NUMERIC_SHA','MODEL_SHA')
CODE='spanver/product.py'
ASSET='spanver/runtime64.z'
MODEL='spanver/model64.json.z'
CACHES={'spanver/__pycache__/product.cpython-'+v+'.pyc' for v in ('310','312')}
def files_from(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        keys=z.namelist()
        assert len(keys)==len({k.casefold() for k in keys}) and keys==sorted(keys)
        for row in z.infolist():
            key=row.filename
            assert key.isascii() and safe(key)==key and not row.is_dir()
            assert key in ('README.txt','SHA256SUMS.txt') or key.startswith('spanver/')
            assert key not in ('spanver/splits.json','spanver/compact63.dat')
            assert row.compress_type in (0,8) and row.date_time==b.STAMP and row.external_attr>>16==0o100644
        assert z.testzip() is None
        files={k:z.read(k) for k in keys}
        rows={n:dict(bytes=len(raw),sha256=sha(raw),method=z.getinfo(n).compress_type,
            packed=z.getinfo(n).compress_size,crc32='%08x'%z.getinfo(n).CRC) for n,raw in files.items()}
    expected=listing({n:raw for n,raw in files.items() if n!='SHA256SUMS.txt'})
    assert files['SHA256SUMS.txt']==expected
    assert {n for n in files if n.endswith('.pyc')}==CACHES
    return files,rows
def canonical_source(source,meta):
    # Only the two model hashes and the method identifier can differ from TECH.
    mapping={'NAME':meta['name'],'NUMERIC_SHA':meta['model_json'],'MODEL_SHA':meta['model_packed']}
    lines=source.splitlines(keepends=True)
    for name,value in mapping.items():
        expected=(name+' = '+repr(value)+'\n').encode('utf8')
        assert lines.count(expected)==1
        lines[lines.index(expected)]=(name+' = ...\n').encode('utf8')
    return b''.join(lines)
def asset_details(raw,meta):
    assert sha(raw)==meta['asset']['payload']
    decoded=zlib.decompress(raw)
    end=4+int.from_bytes(decoded[:4],'little')
    values,keys,binds=json.loads(decoded[4:end])
    words=decoded[end:]
    assert len(keys)==75 and len(binds)==43 and all(type(j) is int and 0<=j<len(keys) for j in binds)
    assert len(values)==meta['asset']['unique'] and binds==meta['asset']['bound']
    assert sha(decoded[4:end])==meta['asset']['table']
    assert sha(words)==meta['asset']['word_sha']=='7b9445627c582befcbd9a191226e479773736b409d25988b9d3b82d5949fdddd'
    cursor=0
    for slot,flags,final,groups,names,idx,start,n,m in keys:
        assert cursor==start and 0<=slot<len(values) and type(values[slot]) is str and n>0 and m>0
        assert n%4==m%4==0
        cursor+=n+m
    assert cursor==len(words)==4*43826
    return dict(patterns=len(keys),aliases=len(binds),unsigned_words=cursor//4,sha256=sha(raw))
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
    assert sha(files['spanver/entry63.py'])==b.wrapper.E2_SOURCE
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
    rebuilt={**b.bytecode({CODE:files[CODE]},VERSIONS[0]),**standard64.smaller(files[CODE])}
    assert set(rebuilt)==CACHES and all(files[n]==v and v[4:8]==b'\3\0\0\0' for n,v in rebuilt.items())
    summary=dict(zip=identity(area/b.PACKED),receipt=identity(area/'receipt.json'),manifest=current['manifest'],
        expanded=current['expanded'],members=index,resource=assets,pep552={k:v[:16].hex() for k,v in rebuilt.items()},
        count=len(index),model_json=current['model_json'],model_packed=current['model_packed'],product=current['product'],
        changed_from_technical=changed,checked_hash=True,crc=True,exact_rebuilt_caches=True)
    return summary,files
def windows(area,expected,out,key):
    assert shafile(HOME/'shell64.py')=='59fdad96dc81ee08508e0db60a70cce5c61e7a2238569d3f3769b627e6e53088'
    path=area/b.PACKED
    details=dict(path=str(path),sha256=expected,rows=win.manifest(read(path),True))
    shell=ct.WinDLL('shell32')
    ole=ct.WinDLL('ole32')
    shell.SHCreateItemFromParsingName.restype=win.HRESULT
    shell.SHCreateItemFromParsingName.argtypes=(win.wt.LPCWSTR,win.VOID,win.VOID,win.OUT)
    ole.CoInitializeEx.argtypes=(win.VOID,win.wt.DWORD)
    ole.CoInitializeEx.restype=win.HRESULT
    ole.CoUninitialize.argtypes=()
    ole.CoUninitialize.restype=None
    old=win.ROOT
    win.ok(ole.CoInitializeEx(None,2),'CoInitializeEx')
    try:
        win.ROOT=out
        outcome=win.verify(shell,key,details)
    finally:
        win.ROOT=old
        ole.CoUninitialize()
    assert outcome['success'] and outcome['files_ok']==len(details['rows'])
    return outcome
