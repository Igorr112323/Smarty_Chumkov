"""Non-executable sizing study. Never save or run D2/D3 model code."""
from pathlib import Path
import sys,json,ast,os,datetime,base64,io,ctypes as ct,subprocess,struct,zlib,zipfile
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from budget128 import task_limits
import p3pack64 as u
import shell64 as win
from bundle64 import shafile,read,receipt,sha,write,json_bytes,PACKED,archive
PLAN='99b2fc88db6b1e4fe6aec17856542a27a7b5ed03165faab1d2d3c1dceaee3b81'
ROOT=HOME/'technical-22-standard'
P3=HOME/'p3-artifacts/XP-2982/P3/standard'
ZIP='64d76a178d754b8799237e184d64324f8e12f0eacb98d74af511d414a61a6ea4'
SRC='spanver/product.py'
VERSIONS=('3.10.11','3.12.14')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def native():
    assert shafile(HOME/'shell64.py')=='59fdad96dc81ee08508e0db60a70cce5c61e7a2238569d3f3769b627e6e53088'
    win.ROOT=ROOT
    incoming=P3/PACKED
    details=dict(path=str(incoming),sha256=ZIP,rows=win.manifest(read(incoming),True))
    shell=ct.WinDLL('shell32')
    ole=ct.WinDLL('ole32')
    shell.SHCreateItemFromParsingName.restype=win.HRESULT
    shell.SHCreateItemFromParsingName.argtypes=(win.wt.LPCWSTR,win.VOID,win.VOID,win.OUT)
    ole.CoInitializeEx.argtypes=(win.VOID,win.wt.DWORD)
    ole.CoInitializeEx.restype=win.HRESULT
    ole.CoUninitialize.argtypes=()
    ole.CoUninitialize.restype=None
    win.ok(ole.CoInitializeEx(None,2),'CoInitializeEx')
    try:result=win.verify(shell,'P3-original',details)
    finally:ole.CoUninitialize()
    assert result['success'] and result['files_ok']==len(details['rows'])
    return result
def smaller(source):
    version='3.12.14'
    args=[str(u.CPYTHONS[version]),'-B','-S','-X','utf8','-X','no_debug_ranges',str(HOME/'byte64.py'),version]
    payload=json_bytes({SRC:base64.b64encode(source).decode('ascii')})
    p=subprocess.run(args,env=u.local_env(),input=payload,cwd=HOME,capture_output=True,timeout=90)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf8','replace')[-1200:])
    outputs={k:base64.b64decode(v,validate=True) for k,v in json.loads(p.stdout).items()}
    assert len(outputs)==1 and all(b[4:8]==b'\3\0\0\0' for b in outputs.values())
    return outputs

COST={}
def best(raw):
    key=sha(raw)
    if key in COST:return COST[key]
    result=(len(raw),'STORE')
    for level in (8,9):
        for mem in (8,9):
            for strategy in (zlib.Z_DEFAULT_STRATEGY,zlib.Z_FILTERED):
                obj=zlib.compressobj(level,zlib.DEFLATED,-15,mem,strategy)
                packed=obj.compress(raw)+obj.flush()
                assert zlib.decompress(packed,-15)==raw
                result=min(result,(len(packed),'DEFLATE-'+str((level,mem,strategy))))
    COST[key]=result
    return result
def sizes(content):
    raw,allfiles=archive(content)
    selections={k:best(v) for k,v in allfiles.items()}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        compressed={k:z.getinfo(k).compress_size for k in z.namelist()}
    overhead=len(raw)-sum(compressed.values())
    selected=overhead+sum(z[0] for z in selections.values())
    assert selected<=len(raw)
    observed={k:v for k,v in compressed.items() if k==SRC or k.endswith('.pyc') or k.startswith('spanver/literal')}
    return dict(deflate=len(raw),optimistic=selected,header=overhead,extra_vs_limit=selected-u.CAP,
                zip_sha=sha(raw),parts=observed,strategy=selections)
def codes(source):
    rows=[]
    data={}
    literals={}
    for i,prefix in enumerate(('        table=','    CONSTANTS=')):
        line,=[s for s in source.split('\n') if s.startswith(prefix)]
        payload=ast.literal_eval(line[len(prefix):])
        if i==0:
            for p,flags,final,raw,g,names,look in payload:
                data[p,flags]=(final,raw,g,dict(names),tuple(look))
        else:
            for expected,(p,final,raw,g,names,look) in payload:
                record=(final,raw,g,dict(names),tuple(look))
                assert data.setdefault((p,expected),record)==record
        source=source.replace(line+'\n',prefix+'_T'+str(i)+'\n')
        rows.append(len(payload))
    payload=bytearray()
    blocks={}
    headers=[]
    for sig,table in u.dispatch64.tables(sorted(data)):
        entries=[]
        for p,flags,final,seq,g,names,look in table:
            b=struct.pack('<%dI'%len(seq),*seq)
            assert tuple(memoryview(b).cast('I'))==seq
            if sig[1]==(3,10,11):assert data[p,flags]==(final,b,g,dict(names),tuple(look))
            if b not in blocks:
                blocks[b]=len(payload)
                payload.extend(b)
            entries.append([p,flags,final,blocks[b],len(b),g,names,look])
        headers.append((sig,entries))
    for b,start in blocks.items():assert payload[start:start+len(b)]==b
    front=json_bytes(headers)
    packed=zlib.compress(struct.pack('<I',len(front))+front+payload,9)
    assert zlib.decompress(packed)==struct.pack('<I',len(front))+front+payload
    return source,packed,dict(source_tables=rows,patterns=len(data),unique=len(blocks),raw_bytes=len(payload),metadata=len(front),
        packed=len(packed),abis=[sig for sig,_ in headers],sha=sha(packed))
class Cost(ast.NodeTransformer):
    def __init__(self):
        self.fragments={}
        self.refs=0
    def visit(self,node):
        if isinstance(node,ast.JoinedStr):return node
        if isinstance(node,(ast.List,ast.Tuple,ast.Dict,ast.Set)) and isinstance(getattr(node,'ctx',ast.Load()),ast.Load) or (
            isinstance(node,ast.Constant) and isinstance(node.value,(str,bytes))):
            try:v=ast.literal_eval(node)
            except (ValueError,TypeError):return self.generic_visit(node)
            text=ast.unparse(node)
            if len(text.encode('utf8'))>=32:
                restored=ast.literal_eval(text)
                assert type(restored) is type(v) and restored==v
                self.refs+=1
                offset=self.fragments.setdefault(text,len(self.fragments))
                return ast.copy_location(ast.parse('_L['+str(offset)+']',mode='eval').body,node)
        return self.generic_visit(node)
def literals(source):
    transform=Cost()
    reduced=transform.visit(ast.parse(source))
    ast.fix_missing_locations(reduced)
    raw=json_bytes(list(transform.fragments))
    assert json.loads(raw)==list(transform.fragments)
    binary=zlib.compress(raw,9)
    return ast.unparse(reduced)+'\n',binary,dict(literals=len(transform.fragments),references=transform.refs,
            unit_minimum=32,encoded=len(raw),packed=len(binary),sha=sha(binary))
def main():
    job=task_limits()
    u.check();u.check_plan()
    assert shafile(HOME/'plan-dual-standard.md')==PLAN and not ROOT.exists()
    assert shafile(P3/PACKED)==ZIP
    meta=json.loads(read(P3/'receipt.json'))
    assert meta['zip']==ZIP and meta['demo'] and meta['identical_rebuild'] and meta['bytecode']==['3.10.11']
    write(ROOT/'start.json',receipt(dict(utc=now(),plan=PLAN,script=shafile(Path(__file__).resolve()),
        job=job(),zip=ZIP,product=meta['product'],shell_version=list(sys.getwindowsversion()))))
    with zipfile.ZipFile(P3/PACKED) as z:
        assert not z.testzip()
        plain={k:z.read(k) for k in z.namelist() if k!='SHA256SUMS.txt'}
    assert sha(archive(plain)[0])==ZIP
    assert sha(plain[SRC])==meta['product']
    oldcode={k:v for k,v in plain.items() if k.endswith('.pyc')}
    assert u.bytecode({SRC:plain[SRC]},VERSIONS[0])==oldcode
    files={k:v for k,v in plain.items() if not k.endswith('.pyc')}
    omit=meta['attempts'][-1]['omitted']
    if any(k.startswith('spanver/lt/') for k in files):
        graph=u.auditlt64.audit(files)
        files={k:v for k,v in files.items() if k not in graph['removed']}
        after=omit+list(graph['removed'])
    else:
        graph=meta['training_graph']
        after=omit
    old_guide=u.text_guide(meta['name'],omit,['3.10.11'],True)
    new_guide=u.text_guide(meta['name'],after,VERSIONS,True)
    assert graph['isolated'] and files['README.txt'].startswith(old_guide)
    files['README.txt']=new_guide+files['README.txt'][len(old_guide):]
    assert all('spanver/'+k in files for k in ('ranker_weights_v26.zlib','ranker_weights.json','model_head.json','entry63.py'))
    src=files[SRC].decode('utf8')
    second,packed,codes_report=codes(src)
    third,literal_data,literal_report=literals(second)
    print(codes_report,literal_report,flush=True)
    output={}
    for key,s,values in [
        ('D0',src,{}),('D1',src,{}),('D2',second,{'spanver/literal_sre.z':packed}),
        ('D3',third,{'spanver/literal_sre.z':packed,'spanver/literal_data.z':literal_data})]:
        payload=s.encode('utf8')
        program={SRC:payload}
        cp10=u.bytecode(program,VERSIONS[0])
        cp12=u.bytecode(program,VERSIONS[1]) if key=='D0' else smaller(payload)
        assert (set(cp10)&set(cp12))==set()
        content={**files,**program,**cp10,**cp12}
        exact=sizes({**content,**values})
        ideal=sizes(content) if values else exact
        output[key]=dict(measured=exact['deflate'],best=exact['optimistic'],
            uncharged=ideal['deflate'],uncharged_best=ideal['optimistic'],parts=exact['parts'],
            charge_included=bool(values),full_loader=not bool(values),deployment=False)
        write(ROOT/(key+'.json'),receipt(dict(step=key,compact_lines=key!='D0',
            programs={k:sha(v) for k,v in {**program,**cp10,**cp12}.items()},
            model_executed=False,actual=exact,lower=ideal,estimate_only=bool(values))))
        print(key,output[key],flush=True)
    write(ROOT/'estimates.json',receipt(dict(utc=now(),source_zip=ZIP,codes=codes_report,literals=literal_report,
        size=output,job=job(),limit=u.CAP,graph=graph['graph_sha'])))
    result=native()
    write(ROOT/'complete.json',receipt(dict(utc=now(),job=job(),source=ZIP,size=output,shell=result,
        engineering_only=True,no_new_release=True)))
    print('Complete',job(),flush=True)
if __name__=='__main__':main()
