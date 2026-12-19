"""P36 synthetic model-only diagnostics: offline inference, HTTP and profile.
No corpus, quality evaluation, fit, VAL or held IO.
"""
import cProfile, json, os, platform, pstats, socket, statistics, sys, threading, time, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
from spanver.model_score import verify_model
from spanver import api
WEIGHTS = '/tmp/p34-model'
TEXT = 'Лаборатория изучает свойства материалов. Исследование проводится при температуре двадцать градусов. '
text = (TEXT * 12)[:1000]
connect, connect_ex = socket.socket.connect, socket.socket.connect_ex
blocked = []
def safe_connect(self, address):
    if not isinstance(address, tuple) or address[0] not in ('127.0.0.1', '::1'):
        blocked.append('external connection blocked')
        raise OSError('external connections forbidden in P36 smoke')
    return connect(self, address)
def safe_connect_ex(self, address):
    if not isinstance(address, tuple) or address[0] not in ('127.0.0.1', '::1'):
        blocked.append('external connection blocked')
        raise OSError('external connections forbidden in P36 smoke')
    return connect_ex(self, address)
socket.socket.connect = safe_connect
socket.socket.connect_ex = safe_connect_ex
started=time.perf_counter(); direct=verify_model(text,text,WEIGHTS); cold=time.perf_counter()-started
samples=[]
for _ in range(5):
    start=time.perf_counter(); result=verify_model(text,text,WEIGHTS); samples.append(time.perf_counter()-start)
    assert result['spans']==direct['spans'] and 0<=result['answer_risk']<=1
profile=cProfile.Profile();profile.enable();verify_model(text,text,WEIGHTS);profile.disable()
stats=pstats.Stats(profile);top=sorted(stats.stats.items(),key=lambda x:x[1][3],reverse=True)[:15]
profile_rows=[{'function':f'{Path(k[0]).name}:{k[1]}:{k[2]}','calls':v[1],'cumulative_seconds':v[3]} for k,v in top]
api.Handler.backend='model';api.Handler.weights=WEIGHTS
server=ThreadingHTTPServer(('127.0.0.1',0),api.Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
    request=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+'/verify',data=json.dumps({'answer':text,'document':text}).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(request,timeout=45) as response: status=response.status; payload=json.load(response)
finally:server.shutdown();server.server_close();thread.join()
assert status==200 and payload['spans']==direct['spans'] and payload['answer_risk']==direct['answer_risk']
report={'scenario':'synthetic 1000 answer and document; local model on CPU, no HELD/VAL; socket.connect/connect_ex deny all non-loopback', 'platform':platform.platform(),'python':platform.python_version(),'weights':'rubert-tiny2 assembled from manifest','package_file':str(Path(api.__file__).resolve()),'affinity_cpus':sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,'cold_seconds':cold,'warm_samples_seconds':samples,'median_seconds':statistics.median(samples),'max_seconds':max(samples),'profile_cumulative_inclusive_do_not_sum':profile_rows,'network_blocked_attempts_count':len(blocked),'http_model_status':status,'http_spans_match':payload['spans']==direct['spans'],'answer_risk':payload['answer_risk'],'source_data_opened':False}
Path('docs/reports/p36-model-synthetic.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
