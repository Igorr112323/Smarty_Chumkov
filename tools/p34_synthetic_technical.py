"""P34 one-batch synthetic technical receipt; no data corpora, fit or metrics.

Example: PYTHONPATH=/tmp/p32-package /tmp/p34-venv/bin/python tools/p34_synthetic_technical.py
Runs the extracted lab ZIP and an assembled pinned encoder. No downloads or tests.
"""
import json, os, platform, statistics, subprocess, sys, threading, time, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

TEXT = 'Лаборатория изучает свойства материалов. Исследование проводится при температуре двадцать градусов. '
WEIGHTS = '/tmp/p34-model'

def worker(backend, n):
    from spanver.module import verify
    from spanver.model_score import verify_model
    text = (TEXT * (n // len(TEXT) + 1))[:n]
    start = time.perf_counter()
    def call():
        return verify(text, text) if backend == 'lexical' else verify_model(text, text, WEIGHTS)
    first = call(); cold = time.perf_counter() - start
    samples = []
    for _ in range(1 if n == 2000000 else 5):
        start = time.perf_counter(); result = call(); samples.append(time.perf_counter()-start)
        if result['spans'] != first['spans']: raise RuntimeError('inconsistent spans')
    print(json.dumps({'backend':backend,'answer_chars':n,'document_chars':n,'cold_seconds':cold,'warm_samples_seconds':samples,'warm_median_seconds':statistics.median(samples),'warm_max_seconds':max(samples),'spans':len(first['spans'])}))


def main():
    if len(sys.argv) > 1:
        worker(sys.argv[1], int(sys.argv[2])); return
    from spanver import api, share_calibration
    env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', PYTHONHASHSEED='0')
    rows = []
    for backend in ['lexical','model']:
        for n in [1000,50000,2000000]:
            result = subprocess.run([sys.executable, __file__, backend, str(n)], env=env, capture_output=True, text=True, timeout=240)
            try: row = json.loads(result.stdout.strip().splitlines()[-1]) if result.returncode == 0 else {'backend':backend,'answer_chars':n,'error':result.stderr[-2000:],'returncode':result.returncode}
            except (ValueError,IndexError): row = {'backend':backend,'answer_chars':n,'error':'malformed output','returncode':result.returncode}
            rows.append(row); print(json.dumps(row,ensure_ascii=False),flush=True)
    answer = 'Завод выпускает детали.'; document = answer
    result = subprocess.run([sys.executable,'-m','spanver','verify','--answer',answer,'--document',document], env=env, cwd='/tmp/p32-package', capture_output=True,text=True,timeout=30)
    cli = json.loads(result.stdout)
    api.Handler.backend='lexical'; api.Handler.weights=None
    server = ThreadingHTTPServer(('127.0.0.1',0),api.Handler)
    thread = threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    base = 'http://127.0.0.1:'+str(server.server_port)
    def get(path):
        with urllib.request.urlopen(base+path, timeout=30) as response: return response.status,response.read()
    hs, health = get('/health'); ws, html = get('/')
    request = urllib.request.Request(base+'/verify',data=json.dumps({'answer':answer,'document':document}).encode('utf8'), headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(request,timeout=30) as response: ps, payload = response.status, json.load(response)
    server.shutdown();server.server_close();thread.join()
    calibration=[]
    for n in range(5):
        copied=[f'Документ содержит пункт номер {i}.' for i in range(4)]
        novel=[f'Ответ добавляет утверждение номер {i}.' for i in range(4)]
        a='\n'.join(copied[:4-n]+novel[:n]); d='\n'.join(copied)
        value,meta=share_calibration.estimate(a,d)
        calibration.append({'target':n/4,'raw':meta['ai_share_raw'],'ai_share':value,'error':value-n/4})
    report={'package_root':str(Path(api.__file__).parent),'backend':'shipped lexical + optional model; no new fits','python':platform.python_version(),'platform':platform.platform(),'cpu_count':os.cpu_count(),'torch':__import__('torch').__version__,'transformers':__import__('transformers').__version__,'workload':'repetitive synthetic equal-length answer and document; separate process per scenario; timing begins after Python imports but before first verification; 5 warm except 2M=1; single CPU thread','rows':rows,'smoke':{'cli_returncode':result.returncode,'cli_valid':isinstance(cli['spans'],list) and 0<=cli['ai_share']<=1,'health_status':hs,'health':json.loads(health),'web_status':ws,'html_page':b'<html' in html.lower(),'verify_status':ps,'http_cli_spans_agree':payload['spans']==cli['spans'],'http_cli_share_agree':payload['ai_share']==cli['ai_share'],'browser_interaction_tested':False},'source_mixture':calibration,'mixture_truth':'script-defined sentence source, not human/AI authorship','new_fit':False}
    path=Path('docs/reports/p34-technical-synthetic.json');path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':main()
