"""Read-only N65.2 controls. Synthetic metadata and PYZ bytes in memory, no product or builder execution."""
import sys,hashlib
from pathlib import Path
ROOT65=Path(__file__).resolve().parent
if ROOT65!=Path('F:/Smarty_Chumkov_work/work/w65/native') or hashlib.sha256((ROOT65/'double65b.py').read_bytes()).hexdigest()!='e273110c6b3c240a9c08c231cc7d712d2ba9cec3739cac5ab557ffc54dfbac73':
    raise RuntimeError('controller')
sys.path.insert(0,str(ROOT65))
from double65b import *
from types import SimpleNamespace
def mockdata():
    # A miniature, unrelated package. Nothing in it is executed.
    files={'spanver/__init__.py':b'VERSION="dummy"\n',
           'spanver/toy.py':b"def icon(n):\n    return n in {2,3,8,10}\n",
           'spanver/numbers.json':b'{"fixture":1}'}
    entry=b'from spanver import toy\n'
    code={}
    linked={}
    toc=[]
    buf=bytearray(b'PYZ\0'+importlib.util.MAGIC_NUMBER+b'\0'*9)
    for path,v in files.items():
        if not path.endswith('.py'):continue
        name=module_name(path)
        co=compile_bytes(v,'artificial/'+path)
        linked[name]=fingerprint(co)
        code[name]=path
        packed=zlib.compress(marshal.dumps(co))
        toc.append((name,(int(path.endswith('/__init__.py')),len(buf),len(packed))))
        buf.extend(packed)
    struct.pack_into('!i',buf,8,len(buf))
    buf.extend(marshal.dumps(toc))
    class MockPYZ:
        def __init__(self,buf,toc):self.data=bytes(buf);self.toc=dict(toc)
        def extract(self,key,raw):
            need(raw,'raw only')
            typ,start,size=self.toc[key]
            return zlib.decompress(self.data[start:start+size])
    embedded=MockPYZ(buf,toc)
    graph=dict(sources=code,required=sorted(code),linked=linked,
               wire={'spanver/numbers.json':'x'},resources={'spanver/numbers.json':H(files['spanver/numbers.json'])},
               entry=fingerprint(compile_bytes(entry,'exe_entry.py')))
    z=io.BytesIO()
    with zipfile.ZipFile(z,'w') as out:
        out.writestr(zipfile.ZipInfo('dummy.pyc',(2026,12,26,0,0,0)),b'fixture')
    bodies={'PYZ.pyz':bytes(buf),'base_library.zip':z.getvalue(),'python310.dll':b'inert-fixture',
            'exe_entry':marshal.dumps(compile_bytes(entry,'source.py')),'spanver\\numbers.json':files['spanver/numbers.json']}
    kinds=['z','x','b','s','x']
    table={k:(0,len(v),len(v),0,kind) for (k,v),kind in zip(bodies.items(),kinds,strict=True)}
    arch=SimpleNamespace(extract=lambda key:bodies[key],open_embedded_archive=lambda key:embedded)
    return arch,table,'python310.dll',files,graph,entry,H(bodies['python310.dll'])
def main():
    sys.addaudithook(guard)
    reader=environment()
    record,files,blob=preflight(W/'package/cache/i2/copy-1/expanded','715f0e134533f267e0740a005f19ae56a3f8a37ef6e1798f3f334bcc80d4501b','23b57c043c2589c5b7a4d28eb080d4ee97758fac453fb95830851d59705ef87f')
    need(stamp(record)=='4bb4183f30958715f7753743c7895a7aab9217af1c380873e0702c86861bc790','repeated admission digest')
    summary=compact(record)
    actual=record['source']
    graph=record['graph']
    need(len(graph['required'])==72 and len(graph['sources'])==91 and len(graph['resources'])==10,'i2 scope')
    need(all('spanver.'+name in graph['required'] for name in ('widen65','dual65','logic65','frame65','gate65b','tight65','feat65')),'linked changes')
    tests=[]
    def reject(label,fn):
        try:fn()
        except ValueError as err:tests.append([label,str(err)])
        else:raise AssertionError('unrejected '+label)
    fixture=mockdata()
    package,table,dll,members,expected,entry,digest_dll=fixture
    result=examine_payload(*fixture)
    need(result['counts']=={'base_library':1,'resources':1,'core':2,'required':2,'source_total':2,'carchive':5,'pyz':2},'mock PYZ')
    asset='spanver/numbers.json'
    k=asset.replace('/','\\')
    binary={**table,k:(*table[k][:4],'b')}
    for_binary=dict(expected,wire={asset:'b'})
    accepted=examine_payload(package,binary,dll,members,for_binary,entry,digest_dll)
    assert accepted['resources']==result['resources']
    reject('unsignalled executable bit',lambda:examine_payload(package,binary,*fixture[2:]))
    reject('missing executable bit',lambda:examine_payload(package,table,dll,members,for_binary,entry,digest_dll))
    reject('unlisted wire entry',lambda:examine_payload(package,table,dll,members,dict(expected,wire={}),entry,digest_dll))
    reject('unknown resource kind',lambda:examine_payload(package,table,dll,members,dict(expected,wire={asset:'z'}),entry,digest_dll))
    reject('extra resource',lambda:examine_payload(package,table,dll,members,dict(expected,wire={asset:'x','spanver/spare.json':'x'}),entry,digest_dll))
    reject('different resource bytes',lambda:examine_payload(package,binary,dll,dict(members,**{asset:b'forged'}),for_binary,entry,digest_dll))
    def record_bytes(name):
        name=name.encode()
        length=(reader._TOC_ENTRY_LENGTH+len(name)+16)//16*16
        return struct.pack(reader._TOC_ENTRY_FORMAT,length,0,7,7,0,b'x')+name.ljust(length-reader._TOC_ENTRY_LENGTH,b'\0')
    raw=record_bytes('doc.txt')
    need(ctable(raw,reader)==reader._parse_toc(raw),'reader format')
    reject('duplicate CArchive',lambda:ctable(raw+raw,reader))
    reject('case alias',lambda:ctable(raw+record_bytes('doc.TXT'),reader))
    reject('path',lambda:ctable(record_bytes('../doc.txt'),reader))
    reject('excluded library',lambda:ctable(record_bytes('torch/subset'),reader))
    reject('archive short entry',lambda:ctable(raw[:-1],reader))
    reject('wrong DLL hash',lambda:examine_payload(*fixture[:-1],'0'*64))
    reject('wrong entry',lambda:examine_payload(*fixture[:5],b'value=5',digest_dll))
    reject('missing resource',lambda:examine_payload(package,{k:v for k,v in table.items() if not k.startswith('spanver')},*fixture[2:]))
    reject('wrong resource hash',lambda:examine_payload(*fixture[:4],dict(expected,resources={'spanver/numbers.json':'0'*64}),entry,digest_dll))
    reject('wrong compiled module',lambda:examine_payload(*fixture[:3],{**members,'spanver/toy.py':b'x=7'},*fixture[4:]))
    reject('missing linked module',lambda:examine_payload(*fixture[:4],dict(expected,required=[*expected['required'],'new.foo']),entry,digest_dll))
    reject('trailing marshal bytes',lambda:marshal_one(marshal.dumps(7)+b'\0'))
    reject('PYZ version',lambda:embedded_toc(b'FAKE'+package.extract('PYZ.pyz')[4:]))
    reject('PYZ extra bytes',lambda:embedded_toc(package.extract('PYZ.pyz')+b'z'))
    reject('no model interface',lambda:program_map({k:v for k,v in files.items() if k!='spanver/rule53.py'},content(ENTRY,pinned(ENTRY))))
    idx={k:H(v) for k,v in files.items()}
    reject('unrecorded module',lambda:unpacked(blob,{k:v for k,v in idx.items() if k!='spanver/widen65.py'}))
    reject('altered SHA',lambda:unpacked(blob,{**idx,'spanver/feat65.py':'0'*64}))
    reject('path source',lambda:path_input(HERE/'inputs'))
    reject('escaped tag',lambda:area('../retry'))
    reject('body cap',lambda:unpacked(b'A'*(ZIP_MAX+1),{}))
    reject('unapproved CP',lambda:guard('subprocess.Popen',(None,'python.exe',None,None)))
    try:guard('socket.connect',(None,('127.0.0.1',8765)))
    except PermissionError as err:tests.append(['network disabled',str(err)])
    else:raise AssertionError('network guard')
    impl=builder()
    stage=HERE/'scratch/build-1'
    rows=authorize(stage,impl)
    need(len(rows)==2 and not stage.exists() and not PERMITTED,'simulated invocation')
    PERMITTED.extend(rows)
    try:
        first,cwd,env=rows[0]
        reject('other command',lambda:guard('subprocess.Popen',(None,first+' bad',str(cwd),env)))
        # Windows CPython sends executable=None and a joined command string. This is an audit callback only.
        for cmd,directory,env in rows:guard('subprocess.Popen',(None,cmd,str(directory),env))
        need(not PERMITTED and not stage.exists(),'simulated command consumption')
    finally:PERMITTED.clear()
    fake=b'fixture only'
    output=dict(sha256=H(fake),bytes=len(fake),zip=actual['zip'],manifest=actual['manifest'],entry=pinned(ENTRY),
        source_date_epoch=EPOCH,versions=BUILD_VERSIONS,flags=FLAGS,python_exe=pinned(CP),builder=pinned(BUILD),
        log='0'*64,utc='2026-12-31T00:00:00+00:00')
    check_dimensions(output,actual)
    same_pair(fake,fake,output,dict(output,log='1'*64),result,result)
    for field,value in [('manifest','0'*64),('zip','0'*64),('versions',[]),('bytes',EXE_MAX+1),
                        ('source_date_epoch',1),('builder','0'*64),('entry','0'*64),('flags',[]),('python_exe','0'*64)]:
        reject('wrong proof '+field,lambda:check_dimensions({**output,field:value},actual))
    reject('different output bytes',lambda:same_pair(fake,b'fixture1',output,output,result,result))
    reject('different inventory',lambda:same_pair(fake,fake,output,output,result,{}))
    reject('different proofs',lambda:same_pair(fake,fake,output,dict(output,manifest='0'*64),result,result))
    fake_complete=report('mock',record,'0'*64,'1'*64,[{},{}],['0'*64,'1'*64],output,result)
    need(fake_complete['manifest']==actual['manifest'] and len(fake_complete['builds'])==2 and not fake_complete['executed'],'summary layout')
    ensure_no_app()
    print(js(dict(schema='N65.2.static',input=summary,source_only=True,versions=VERSIONS,mock=result['counts'],
            negative=len(tests),rejections=tests,versions_and_builder_commands_simulated=True,graph=graph,
            product_runs=0,builds=0,native_runs=0,network=False)).decode())
if __name__=='__main__':main()
