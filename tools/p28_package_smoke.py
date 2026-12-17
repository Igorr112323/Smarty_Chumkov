"""Exercise extracted package CLI and localhost web/API with authored inputs."""
import json,math,os,subprocess,sys,tempfile,time,urllib.error,urllib.request,zipfile
from pathlib import Path

def valid(data,answer):
 assert isinstance(data['spans'],list) and 0<=data['ai_share']<=1
 for s in data['spans']:
  assert type(s['start']) is int and type(s['end']) is int and 0<=s['start']<=s['end']<len(answer)
  assert all(isinstance(s[k],(int,float)) and math.isfinite(s[k]) and 0<=s[k]<=1 for k in ('risk','confidence')) and isinstance(s['type'],str)

def main():
 root=Path(__file__).resolve().parent.parent;package=root/'out/p28-package/spanver-0.2.0.zip';answer='Ёж 🦔 прибыл в 2024 году. Завод выпустил 1200 деталей.';document='Ёж прибыл. Завод выпускает детали.'
 with tempfile.TemporaryDirectory() as folder:
  with zipfile.ZipFile(package) as z:z.extractall(folder)
  env=dict(os.environ);env.pop('PYTHONPATH',None)
  cmd=subprocess.run([sys.executable,'-m','spanver','verify','--answer',answer,'--document',document],cwd=folder,env=env,capture_output=True,text=True,timeout=30,check=True);output=json.loads(cmd.stdout);valid(output,answer)
  server=subprocess.Popen([sys.executable,'-m','spanver','serve','--host','127.0.0.1','--port','8765'],cwd=folder,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   for _ in range(60):
    if server.poll() is not None:raise RuntimeError('local server exited')
    try:
     with urllib.request.urlopen('http://127.0.0.1:8765/health',timeout=2) as x:health=json.load(x)
     break
    except (urllib.error.URLError,TimeoutError):time.sleep(.2)
   else:raise RuntimeError('local server not ready')
   with urllib.request.urlopen('http://127.0.0.1:8765/',timeout=10) as r:page=r.read().decode('utf8');assert r.status==200 and 'Проверить' in page and "Array.from(answer).slice(span.start, span.end + 1).join('')" in page
   request=urllib.request.Request('http://127.0.0.1:8765/verify',data=json.dumps({'answer':answer,'document':document},ensure_ascii=False).encode(),headers={'Content-Type':'application/json; charset=utf-8'},method='POST')
   with urllib.request.urlopen(request,timeout=30) as r:web=json.load(r);assert r.status==200
   valid(web,answer);assert output['spans']==web['spans'] and output['ai_share']==web['ai_share'];assert health['status']=='ok'
  finally:server.terminate();server.wait(timeout=10)
 report={'extracted_package':True,'backend':'lexical','cli':True,'http_api':True,'web_html_http':True,'actual_browser_interaction':False,'host':'127.0.0.1:8765','unicode':'UTF-8 input, inclusive Unicode code point offsets; browser display maps code points with Array.from','per_span_risk_confidence_valid':True,'api_cli_same':True,'ai_share_note':'source-mixture estimate, not overall hallucination risk','VAL_opened':False,'held_opened':False};(root/'out/p28-interface.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
