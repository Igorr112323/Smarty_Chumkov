"""End-to-end test. Only the EXE and authored inputs are placed in the test folder."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import tempfile
import time

from tools.replay34 import dump,development,short
from spanver.measurement import measure

BASE = 'В парке проходят выставки. Вход свободный. Основная экспозиция работает ежедневно. '


def fixture(n):
    return (BASE*(n//len(BASE)+1))[:n]


def data(d,a):
    return json.dumps({'answer':a,'document':d},ensure_ascii=False).encode()


def run(exe,folder,port,dev):
    # Use the same canonical path at launch and shutdown, including runner TEMP aliases.
    folder=folder.resolve()
    shutil.copyfile(exe,folder/'spanver.exe')
    target = str(folder/'spanver.exe')
    env = {k:v for k,v in os.environ.items() if k.upper() in
           {'SYSTEMROOT','WINDIR','TEMP','TMP','COMSPEC','SYSTEMDRIVE','USERPROFILE','LOCALAPPDATA'}}
    env['PATH'] = os.pathsep.join((str(Path(env['SYSTEMROOT'])/'System32'),env['SYSTEMROOT']))
    options = dict(cwd=folder,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    d,a = '🚊 Рейс в 15 часов.\r\nБилет стоит 120 рублей.','🚊 Рейс в 16 часов.\r\nБилет стоит 220 рублей.'
    for name,s in [('документ',d),('ответ',a)]:
        (folder/(name+'.txt')).write_bytes(s.encode('utf-8-sig'))
    args = [target,'verify','--answer-file','ответ.txt','--document-file','документ.txt']
    tic = time.perf_counter()
    call = subprocess.run(args,capture_output=True,timeout=45,**options)
    cold = time.perf_counter()-tic
    assert call.returncode==0,call.stderr[:300]
    result = json.loads(call.stdout)
    def slices(a,p):
        return [a[s['start']:s['end']+1] for s in p['spans']]
    assert slices(a,result)==['16','220'],result
    assert result['meta']['answer_len']==len(a)
    for s in result['spans']:
        assert s['type']=='number' and 0<=s['confidence']<=1 and 0<=s['risk']<=1
    for k in ('answer_risk','ai_share'):
        assert 0<=result[k]<=1
    (folder/'ответ.txt').write_bytes(b'\xff\xff')
    bad = subprocess.run(args,capture_output=True,timeout=45,**options)
    assert bad.returncode==2 and 'error' in json.loads(bad.stdout) and not bad.stderr
    report = dict(exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),bytes=exe.stat().st_size,
                  windows=platform.platform(),arch=platform.machine(),threads=os.cpu_count(),
                  isolated_folder=True,system_path_only=True,clean_os_vm=False,
                  cold_cli_seconds=cold,cli=result,bad_utf8_exit=bad.returncode,
                  web_port=port,latency=[],errors={})
    assert report['bytes']<=9_000_000

    def request(raw=None,route='/verify',mime='application/json',origin=None,headers=None):
        conn = http.client.HTTPConnection('127.0.0.1',port,timeout=100)
        extra = {'Content-Type':mime,'Host':'localhost:'+str(port)}
        if origin:
            extra['Origin'] = origin
        extra.update(headers or {})
        try:
            conn.request('GET' if raw is None else 'POST',route,raw,extra)
            r = conn.getresponse()
            body = r.read()
            assert r.getheader('Cache-Control')=='no-store'
            return r.status, (body.decode() if route=='/' else json.loads(body))
        finally:
            conn.close()

    child = subprocess.Popen([target,'serve','--port',str(port)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,**options)
    try:
        for _ in range(150):
            try:
                status,health = request(route='/health')
                break
            except ConnectionError:
                if child.poll() is not None:
                    raise RuntimeError('EXE exited before readiness')
                time.sleep(.1)
        else:
            raise TimeoutError('EXE not ready')
        assert child.poll() is None and status==200 and health['backend']=='compact'
        status,page = request(route='/')
        assert status==200 and 'Проверить ответ' in page and 'id="annotated"' in page
        report['web_html_sha256']=hashlib.sha256(page.encode()).hexdigest()
        code,actual = request(data(d,a),origin='http://localhost:'+str(port))
        assert code==200 and actual['spans']==result['spans']
        for case,raw,kwargs,expected in [
            ('null',b'null',{},400),('array',b'[]',{},400),('unicode',b'\xff',{},400),
            ('invalid_json',b'{',{},400),('surrogate',b'{"answer":"\\udfff","document":"a"}',{},400),
            ('empty',data('x',' '),{},400),('wrong_type',data('x',False),{},400),
            ('unknown_route',b'{}',{'route':'/other'},404),
            ('wrong_mime',b'{}',{'mime':'text/plain'},415),
            ('cross_origin',b'{}',{'origin':'http://example.invalid'},403),
            ('bad_length',b'',{'headers':{'Content-Length':'-5'}},400),
            ('oversize_body',b'',{'headers':{'Content-Length':'999999999'}},413),
            ('document+1',data('я'*2_000_001,'ответ'),{},413),
            ('answer+1',data('документ','я'*2_000_001),{},413)]:
            status,body = request(raw,**kwargs)
            assert status==expected and 'error' in body, (case,status)
            report['errors'][case] = status
        assert request(route='/health')[0]==200
        for nd,na,repeats in [(1000,1000,12),(50000,1000,5),(50000,50000,4),
                              (2_000_000,1000,2),(2_000_000,2_000_000,2),(1000,2_000_000,2)]:
            source = fixture(nd)
            answer = fixture(na-26)+' В зале было 798 зрителей.'
            answer = (answer+'  ')[:na]
            if len(answer)<na:
                answer=answer.ljust(na)
            assert len(answer)==na and '798' in answer
            payload = data(source,answer)
            engine, wall = [], []
            for turn in range(repeats+1):
                t = time.perf_counter()
                status,value = request(payload)
                seconds = time.perf_counter()-t
                assert status==200 and value['meta']['doc_len']==nd and value['meta']['answer_len']==na
                assert value['spans'], (nd,na,'missed change')
                if turn:
                    wall.append(round(seconds,6))
                    engine.append(value['meta']['elapsed_ms']/1000)
            row = dict(doc=nd,answer=na,compute_seconds=engine,roundtrip_seconds=wall,
                       median=statistics.median(engine),worst=max(engine),worst_http=max(wall),
                       spans=len(value['spans']),last_slice=slices(answer,value)[-1][-40:])
            print(row,flush=True)
            report['latency'].append(row)
        # Different wording with no literal numeric substitution. Exercise the classifier.
        source = fixture(1000)
        answer = ('Посетителям разрешено бесплатно смотреть выставки в парке. ' * 20)[:1000]
        assert len(answer)==len(source)==1000
        engine,wall=[],[]
        for turn in range(13):
            t=time.perf_counter()
            status,value=request(data(source,answer))
            elapsed=time.perf_counter()-t
            assert status==200 and value['meta']['method'] in ('forest','ranker','alignment')
            if turn:
                engine.append(value['meta']['elapsed_ms']/1000)
                wall.append(round(elapsed,6))
        report['classifier_latency']=dict(method=value['meta']['method'],doc=1000,answer=1000,compute_seconds=engine,roundtrip_seconds=wall,
            median=statistics.median(engine),worst=max(engine),worst_http=max(wall),spans=len(value['spans']))
        if dev:
            _,val,_ = development()
            outputs=[]
            from spanver.product import verify
            for r in val:
                a,d = r['model_output'],r['document_text']
                status,x = request(data(d,a))
                assert status==200 and x['spans']==verify(a,d)['spans']
                outputs.append(x['spans'])
            report['exe_val'] = measure(val,outputs)
            print('val',short(report['exe_val']),flush=True)
            report['exe_source_parity']=len(val)
    finally:
        if child.poll() is None:
            # PyInstaller --onefile keeps a launcher while a second process serves.
            if os.name=='nt':
                # Stop only the inner copy from this private test directory. The launcher
                # then reaps the child and removes its onefile extraction directory.
                shell=Path(env['SYSTEMROOT'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
                command=("$ErrorActionPreference='Stop'; "
                         "$targets=@(Get-Process -Name spanver -ErrorAction SilentlyContinue | "
                         "Where-Object { $_.Path -eq $env:TEST_EXE -and $_.Id -ne [int]$env:TEST_PID }); "
                         "if ($targets.Count -ne 1) { "
                         "$targets=@(Get-CimInstance Win32_Process -Filter "
                         "(\"Name='spanver.exe' AND ParentProcessId=\"+[int]$env:TEST_PID) | "
                         "ForEach-Object {Get-Process -Id $_.ProcessId}) }; "
                         "if ($targets.Count -ne 1) {throw 'Expected one test child'}; "
                         "$targets | Stop-Process -ErrorAction Stop")
                # Resolve 8.3 paths returned by tempfile on hosted Windows runners.
                # Avoid an orphaned test process if PowerShell itself times out.
                try:
                    subprocess.run([str(shell),'-NoProfile','-NonInteractive','-Command',command],
                                   env=dict(env,TEST_EXE=str(Path(target).resolve()),TEST_PID=str(child.pid)),
                                   creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=75,check=True)
                    child.wait(timeout=25)
                except (subprocess.SubprocessError,OSError):
                    if child.poll() is None:
                        stop=Path(env['SYSTEMROOT'])/'System32/taskkill.exe'
                        subprocess.run([str(stop),'/PID',str(child.pid),'/T','/F'],env=env,capture_output=True,
                                       creationflags=subprocess.CREATE_NO_WINDOW,timeout=30,check=True)
                    raise
            else:
                child.terminate()
        child.communicate(timeout=20)
    report['residual_files']=sorted(p.name for p in folder.iterdir())
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('exe',type=Path)
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--dev',action='store_true')
    opts=p.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        result=run(opts.exe.resolve(),Path(directory),opts.port,opts.dev)
    dump('windows.json',result)
