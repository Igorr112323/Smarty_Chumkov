"""Offline Windows smoke test of the actual packaged executable, not a Python mock.

The local test server uses only loopback. A newly created process is assigned
to a private Windows job, with no intervention in any existing user services.
"""
import argparse,ctypes,http.client,json,os,socket,subprocess,sys,time,zipfile
from pathlib import Path
from contextlib import contextmanager
from ctypes import wintypes as w
from tools.runtime38 import environment,WIN,ROOT,REPORT,export,sha,checksum
from spanver.web import PAGE

DOC='Мастерская открылась в 2018 году в Перми. За первый год мастерская выпустила 12 станков.'
YES='Мастерская открылась в 2003 году в Омске. За первый год она выпустила 900 станков.'
NO='Мастерская открылась в 2018 году в Перми.'

def choose_port():
    with socket.socket()as sock:
        try:sock.bind(('127.0.0.1',8765))
        except OSError:sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]

@contextmanager
def backend(cmd,cwd):
    # Starting a separate no-window job prevents a console launcher child
    # from surviving its test harness. The process runs only code in the bundle.
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    handle=w.HANDLE
    def fun(key,args,out=w.BOOL):
        f=getattr(kernel,key)
        f.argtypes=args;f.restype=out
        return f
    job=fun('CreateJobObjectW',[ctypes.c_void_p,w.LPCWSTR],handle)(None,None)
    check=lambda ok:ok or (_ for _ in ()).throw(ctypes.WinError(ctypes.get_last_error()))
    check(job)
    bind=fun('AssignProcessToJobObject',[handle,handle])
    close=fun('CloseHandle',[handle])
    end=fun('TerminateJobObject',[handle,w.UINT])
    resume=fun('ResumeThread',[handle],w.DWORD)
    wait=fun('WaitForSingleObject',[handle,w.DWORD],w.DWORD)
    class Startup(ctypes.Structure):
        _fields_=[('cb',w.DWORD),('lpReserved',w.LPWSTR),('lpDesktop',w.LPWSTR),('lpTitle',w.LPWSTR),
            ('pos',w.DWORD*8),('wShowWindow',w.WORD),('cbReserved2',w.WORD),('extra',ctypes.c_void_p),
            ('stdin',handle),('stdout',handle),('stderr',handle)]
    class Process(ctypes.Structure):
        _fields_=[('process',handle),('thread',handle),('pid',w.DWORD),('tid',w.DWORD)]
    create=fun('CreateProcessW',[w.LPCWSTR,w.LPWSTR,ctypes.c_void_p,ctypes.c_void_p,w.BOOL,w.DWORD,
        ctypes.c_void_p,w.LPCWSTR,ctypes.POINTER(Startup),ctypes.POINTER(Process)])
    si=Startup();si.cb=ctypes.sizeof(si);pi=Process()
    line=ctypes.create_unicode_buffer(subprocess.list2cmdline(cmd))
    env=ctypes.create_unicode_buffer(''.join(k+'='+v+'\0'for k,v in sorted(environment().items()))+'\0')
    assigned=False
    try:
        check(create(cmd[0],line,None,None,False,subprocess.CREATE_NO_WINDOW|0x4|0x400,env,str(cwd),ctypes.byref(si),ctypes.byref(pi)))
        check(bind(job,pi.process))
        assigned=True
        check(resume(pi.thread)!=0xffffffff)
        yield lambda:wait(pi.process,0)==258
    finally:
        if assigned:end(job,0)
        elif pi.process:fun('TerminateProcess',[handle,w.UINT])(pi.process,1)
        for part in (pi.thread,pi.process,job):
            if part:close(part)

def validate(doc,a,out,kind,tag):
    assert out['meta']['backend']==kind
    if kind=='model':assert out['meta']['method']==tag
    assert out['meta']['answer_len']==len(a)and out['meta']['doc_len']==len(doc)
    assert 0<=out['ai_share']<=1
    assert out['meta']['n_spans']==len(out['spans'])
    last=-1
    for s in out['spans']:
        assert last<s['start']<=s['end']<len(a)
        assert 0<=s['confidence']<=1 and 0<=s['risk']<=1 and s['type']
        last=s['end']
    return len(out['spans'])

def verify(tag,kind,folder=None):
    base=Path(folder).resolve()if folder else WIN.resolve()
    path=base/('spanver.exe' if folder else 'spanver-'+tag+'.exe')
    exe=str(path)
    record=json.loads((REPORT/('portable-'+tag+'.json')).read_bytes())
    assert record['exe']==checksum(exe)
    options=['--backend','compact']if kind=='compact'else []
    port=choose_port()
    def request(route,method='GET',payload=None,mime='application/json'):
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=300)
        try:
            conn.request(method,route,body=payload,headers={'Content-Type':mime})
            response=conn.getresponse()
            return response.status,response.read()
        finally:conn.close()
    def post(doc,answer):
        raw=json.dumps(dict(answer=answer,document=doc),ensure_ascii=False).encode()
        code,data=request('/verify','POST',raw)
        if code!=200:raise RuntimeError('POST failed '+str(code)+' '+data[:145].decode(errors='replace'))
        return json.loads(data)
    begin=time.monotonic()
    cli=subprocess.run([exe,'verify','--document-text',DOC,'--answer-text',YES,'--json',*options],
        env=environment(),cwd=base.parent,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
    if cli.returncode:raise RuntimeError(cli.stderr.decode(errors='replace')[-500:])
    data=json.loads(cli.stdout)
    positive=validate(DOC,YES,data,kind,tag)
    print('cli',kind,positive,round(time.monotonic()-begin,2),flush=True)
    with backend([exe,'serve','--port',str(port),*options],base.parent)as live:
        deadline=time.monotonic()+45
        while True:
            if not live():raise RuntimeError('server ended')
            try:status,raw=request('/health')
            except OSError:
                if time.monotonic()>=deadline:raise
                time.sleep(.2)
            else:break
        assert status==200 and json.loads(raw)['backend']==kind
        status,page=request('/')
        assert status==200 and page==PAGE.encode()
        invalid=[request('/verify','POST',body,mime)[0]for body,mime in [
            (b'{','application/json'),(b'{}','application/json'),(b'{}','text/plain'),
            (b'{"answer":1,"document":"x"}','application/json')]]
        assert all(400<=code<500 for code in invalid),invalid
        same=post(DOC,YES)
        n=validate(DOC,YES,same,kind,tag)
        assert (n,same['spans'],same['ai_share'])==(positive,data['spans'],data['ai_share'])
        clean=validate(DOC,NO,post(DOC,NO),kind,tag)
        assert request('/health')[0]==200
    out=dict(tag=tag,sha256=record['exe'],backend=kind,cli=True,local_web=sha(page),port=port,http=True,
        sample=dict(document=DOC,altered=YES,extractive=NO),altered_spans=positive,extractive_spans=clean,
        cli_api_same=True,invalid_input_statuses=invalid,probe_seconds=round(time.monotonic()-begin,2),
        isolation='Same Windows installation. Explicit environment, system directories on PATH, isolated sibling CPython, no site, loopback. No VM, no registry claim.',
        script=checksum(__file__))
    target=REPORT/('win-'+tag+'-'+kind+('-delivered' if folder else '')+'.json')
    print('checked',kind,port,positive,clean,invalid,export(target,out),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--kind',choices=['compact','model'],default='compact')
    p.add_argument('--folder')
    verify(**vars(p.parse_args()))
