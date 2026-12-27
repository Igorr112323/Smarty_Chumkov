"""Smoke tests against the same compact code through the actual shipped entry points."""
from ops63 import *
from job63 import owned,timed
import http.client,socket,threading,queue,contextlib,time
from concurrent.futures import ThreadPoolExecutor
from spanver.web import PAGE
NODE=CODE/'ui63.cjs'
SERVICE=OP/'service'
WEB='8d7047fcecc16031d78cb6dfb12e517ed0390e9c8ca1bd9dc75a685a037ca1a2'
API='7452c0c32c328199ead4691902bd9a6265bd4cb2927a2827b01f115157ec4fe3'
CLI='e6800f24e5b1027bce6dcf2e428eb3feb110733efe38af3e8e2b399924d01f62'
UPDATE='67e8be95760f8c9d62c2741cd402f0e2d5d866582b3380243ed8b77931fa1087'
CODEPOINTS='unicode-zero-based-inclusive'
HOST='localhost:8765'
VALID={'contradiction','entity','number','omission','scope','temporal','unsupported_addition'}
A='Отчёт № 7 🗒️.\r\nВ октябре на склад поступило 184 штуки. Решение утвердили 15 ноября 2025 года.'
D='Отчёт № 7 🗒️.\r\nВ октябре на склад поступило 101 штука. Решение не утвердили 12 ноября 2025 года.'
def stamp(root):
    checked={p:sha(root/'spanver'/p) for p in ('web.py','cli.py','api.py','update.py')}
    assert checked=={'web.py':WEB,'cli.py':CLI,'api.py':API,'update.py':UPDATE}
    return checked
def on_disk(base,name,data):
    p=base/name
    if p.exists():assert p.read_bytes()==data
    else:
        with p.open('xb') as f:f.write(data)
    return p
def command(folder,mode,layer=None):
    if mode=='exe':return [str(folder)]
    py=os.environ['PY10'] if mode=='zip310' else sys.executable
    code="import sys,runpy;sys.path.insert(0,sys.argv.pop(1));"
    if layer is not None:code+="sys.path.insert(1,sys.argv.pop(1));"
    code+="sys.argv[0]='spanver';runpy.run_module('spanver',run_name='__main__')"
    return [py,'-I','-B','-S','-X','utf8','-c',code,str(folder)]+([str(layer)] if layer is not None else [])
def invoke(cmd,args,scratch,want=0,text=False):
    env=clean_extra(scratch)
    stdout,stderr,detail=timed([*cmd,*map(str,args)],scratch,env,timeout=180)
    if detail.get('exit_code')!=want:
        raise RuntimeError((args[0],want,detail,stderr.decode('utf8','replace')[-420:],stdout[:100]))
    msg=stdout.decode('utf8').strip()
    return (msg if text else json.loads(msg)),detail
def stable(record):
    out=dict(record,meta=record['meta'].copy())
    out['meta'].pop('elapsed_ms',None)
    return out
def schema(r,a,d,name):
    meta=r['meta']
    assert meta['backend']=='compact' and meta['method']==name
    assert meta['answer_len']==len(a) and meta['doc_len']==len(d) and meta['offsets']==CODEPOINTS
    assert meta['tokens']==len(a.split()) and meta['n_spans']==len(r['spans'])
    assert len(meta['token_feature_means'])==5 and all(math.isfinite(y) for y in meta['token_feature_means'])
    assert 0<=r['answer_risk']<=1 and 0<=r['ai_share']<=1 and 0<=meta['reliability']<=1
    assert meta['ai_authorship_verified'] is False
    last=-1
    for s in r['spans']:
        start,end=s['start'],s['end']
        assert type(start)==type(end)==int and last<start<=end<len(a) and a[start:end+1]
        assert s['type'] in VALID and 0<=s['risk']<=1 and 0<=s['confidence']<=1
        last=end
    return digest(stable(r))
def large():
    text='🚉 Протокол № 15 принят в апреле. '
    x=(text*(2_000_000//len(text)+1))[:2_000_000]
    assert len(x)==2_000_000
    return x
def args(a,d):return ['verify','--answer-text',a,'--document-text',d,'--json']
def cli(cmd,scratch,ver,name,full=True):
    total=[]
    def run(argv,want=0,text=False):
        value,detail=invoke(cmd,argv,scratch,want,text)
        total.append([argv[0],want,detail['wall_ns'],detail['peak_committed_job']])
        return value
    v=run(['--version'],text=True)
    assert v=='spanver '+ver
    primary=run(args(A,D))
    h=schema(primary,A,D,name)
    ans=on_disk(scratch,'Ответ 1.txt',A.encode('utf-8-sig'))
    doc=on_disk(scratch,'Источник 1.txt',D.encode('utf8'))
    rep=run(['verify','--answer-file',ans,'--document-file',doc,'--json'])
    assert digest(stable(rep))==h
    matched=run(args(D,D))
    assert not matched['spans'] and schema(matched,D,D,name)
    bad=on_disk(scratch,'Неверный.txt',b'\xff\xff')
    empty=on_disk(scratch,'Пусто.txt',b'')
    nul=on_disk(scratch,'NUL-byte.txt',b'1\0a')
    for file in [bad,empty,nul]:
        assert run(['verify','--answer-file',file,'--document-file',doc,'--json'],2)['error']
    lex=run([*args(D,D),'--backend','lexical'])
    assert 'spans' in lex and 0<=lex['answer_risk']<=1
    assert run([*args(A,D),'--backend','model'],2)['error']
    result=dict(version=v,full_response=h,spans=len(primary['spans']),literal=digest(stable(matched)),
        bom_crlf_equal=True,invalid_utf8=True,empty=True,null_byte=True,lexical=True,missing_model_rejected=True)
    if full:
        text=large()
        valid=on_disk(scratch,'Предел.txt',text.encode('utf-8-sig'))
        invalid=on_disk(scratch,'Лишний знак.txt',(text+'а').encode('utf8'))
        def files(x,y):return ['verify','--answer-file',x,'--document-file',y,'--json']
        success=run(files(valid,valid))
        assert not success['spans']
        result['boundary']=schema(success,text,text,name)
        assert run(files(ans,invalid),2)['error'] and run(files(invalid,doc),2)['error']
        result.update(max_chars=len(text),too_long_rejected=[2000001,2000001])
    result['calls']=total
    return result
def request(verb,route,code,body=None,mime='application/json',origin='http://'+HOST):
    conn=http.client.HTTPConnection('127.0.0.1',8765,timeout=160)
    headers={'Host':HOST,'Origin':origin,'Content-Type':mime}
    if body is not None and not isinstance(body,bytes):body=jbytes(body)
    try:
        conn.request(verb,route,body,headers)
        res=conn.getresponse()
        blob=res.read()
        assert res.status==code,(route,res.status,code)
        assert int(res.getheader('Content-Length'))==len(blob)
        assert res.getheader('Cache-Control')=='no-store' and res.getheader('X-Content-Type-Options')=='nosniff'
        assert res.getheader('Referrer-Policy')=='no-referrer'
        assert "connect-src 'self'" in res.getheader('Content-Security-Policy')
        if route=='/' and code==200:
            assert res.getheader('Content-Type')=='text/html; charset=utf-8'
            return blob.decode('utf8')
        assert res.getheader('Content-Type')=='application/json; charset=utf-8'
        obj=json.loads(blob)
        if code>=400:assert obj.get('error')
        return obj
    finally:conn.close()
def post(a,d,code=200):return request('POST','/verify',code,dict(answer=a,document=d))
@contextlib.contextmanager
def loopback(cmd,scratch,backend='compact'):
    # Never query an already running service. Require our own exact launch receipt.
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        s.bind(('127.0.0.1',8765))
    with owned([*cmd,'serve','--host','localhost','--port','8765'],scratch,clean_extra(scratch),serve=True) as (p,mem):
        q=queue.Queue()
        t=threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True)
        t.start()
        line=q.get(timeout=65).decode('utf8').strip()
        t.join(timeout=5)
        assert line=='Spanver  http://localhost:8765/  ('+backend+')' and p.poll() is None,(line,p.poll())
        yield mem
    assert p.poll() is not None
def ui(page,response,scratch):
    node=Path(os.environ['NODE63'])
    assert node.is_file()
    body=jbytes(dict(page=page,response=response,answer=A,document=D))
    proc=subprocess.run([str(node),str(NODE)],input=body,capture_output=True,cwd=scratch,env=clean_extra(scratch),
        creationflags=subprocess.CREATE_NO_WINDOW,timeout=60)
    if proc.returncode:raise RuntimeError(proc.stderr.decode('utf8','replace')[-420:])
    return dict(json.loads(proc.stdout),exe=sha(node),script=sha(NODE))
def http_test(cmd,scratch,name,baseline,full):
    with loopback(cmd,scratch) as mem:
        status=request('GET','/health',200)
        assert status==dict(status='ok',service='spanver',backend='compact')
        page=request('GET','/',200)
        assert page==PAGE
        first=post(A,D)
        assert schema(first,A,D,name)==baseline['full_response']
        second=request('POST','/verify',200,b'\xef\xbb\xbf'+jbytes(dict(answer=A,document=D)))
        assert digest(stable(second))==baseline['full_response']
        failures=[]
        def error(code,*args):
            request('POST','/verify',code,*args)
            failures.append(code)
        for data in [b'\xff\xfe',b'{',b'[1]',dict(answer=0,document=D),dict(answer=' ',document=D),dict(answer=A,document='x\0x')]:error(400,data)
        error(415,b'{}','text/plain')
        error(403,b'{}','application/json','http://localhost:8766')
        request('GET','/absent',404)
        clients=12
        def one(i):
            a=D if i%2 else A
            x=post(a,D)
            return schema(x,a,D,name)==baseline['literal' if i%2 else 'full_response']
        with ThreadPoolExecutor(max_workers=4) as pool:assert all(pool.map(one,range(clients)))
        result=dict(health=status,page_sha=hashlib.sha256(page.encode()).hexdigest(),same_page=True,
            response=baseline['full_response'],invalid=failures,missing_route=404,headers=True,
            mixed_parallel_calls=clients,threads=4,port=8765,origin='http://'+HOST,repeat_equal=True,bom=True)
        if full:
            data=large()
            success=post(data,data)
            assert schema(success,data,data,name)==baseline['boundary']
            post(A,data+'ё',413)
            post(data+'🚄',D,413)
            result.update(boundary=baseline['boundary'],max_lengths=[len(data)]*2,rejections=[413,413])
        result.update(memory=mem())
    result.update(dom=ui(page,first,scratch))
    return result
def try_one(cmd,scratch,ver,name,full):
    scratch.mkdir(parents=True,exist_ok=False)
    c=cli(cmd,scratch,ver,name,full)
    print('CLI',name,len(c['calls']),c['version'],now(),flush=True)
    h=http_test(cmd,scratch,name,c,full)
    print('API',name,h['health'],h['mixed_parallel_calls'],now(),flush=True)
    return dict(cli=c,http=h)
def smoke():
    z,old=previous('030')
    stamp(old)
    assert plan('operations')==OPS
    oldexe=Path(os.environ['COPYFROM63'])/'outputs/spanver-0.3.0.exe'
    assert sha(oldexe)==OLD_EXE
    root=SERVICE/'smoke'
    root.mkdir(exist_ok=True,parents=True)
    dest=on_disk(root,'original-0.3.0.exe',oldexe.read_bytes())
    assert sha(dest)==OLD_EXE
    values=[]
    for model,path in [('zip310',old),('exe',dest)]:
        area=Path(tempfile.mkdtemp(dir=root,prefix=model+'-'))
        outcome=try_one(command(path,model),area/'run','0.3.0','D-P-25858',False)
        lock(area/'receipt.json',dict(outcome,utc=now(),code=sha(Path(__file__)),old=sha(z),exe=sha(dest)))
        values.append(outcome['cli']['full_response'])
    assert values[0]==values[1]
    print('Historical service smoke OK')
def run():
    proof,info,z,folder=identity('service63')
    headers=stamp(folder)
    begin=SERVICE/'start.json'
    registered(begin,dict(proof,headers=headers,js=sha(NODE),node=sha(Path(os.environ['NODE63']))))
    rows={}
    for model,path in [('zip310',folder),('zip312',folder),('exe',EXE)]:
        rec=SERVICE/(model+'.json')
        if rec.exists():
            row=read(rec)
            assert row['source']==sha(begin)
        else:
            value=try_one(command(path,model),SERVICE/model,info['version'],info['name'],True)
            row=lock(rec,dict(value,utc=now(),source=sha(begin),arm=model))
        rows[model]=row
    same={k:len(set(x['cli'][k] for x in rows.values()))==1 for k in ('full_response','literal','boundary')}
    lock(SERVICE/'complete.json',dict(utc=now(),proof=sha(begin),same=same,receipts={k:sha(SERVICE/(k+'.json')) for k in rows}))
    print('Cross format',same,flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['smoke']:smoke()
    elif sys.argv[1:]==['run']:run()
    else:raise SystemExit('Choose smoke or run')
