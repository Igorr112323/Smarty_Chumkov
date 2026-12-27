"""Replay the frozen 0.3.0 package against the original evaluator, open data only."""
import os,sys,zipfile,json,subprocess,hashlib,datetime,shutil
from pathlib import Path
src=Path(os.environ['ROOT_PROJECT'])
home=Path(os.environ['BASE62'])
tmp=Path(os.environ['WORK63'])/'audit'
def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    sys.path.insert(0,str(src/'tools/wave62'))
    from common62 import registry,counts,evaluate,read,save,brief,now,digest
    zpath=home/'spanver-0.3.0.zip'
    assert h(zpath)==dict(line.split('  ')[::-1] for line in (home/'SHA256SUMS.txt').read_text('utf8').splitlines())['spanver-0.3.0.zip']
    dest=tmp/'replay62'
    with zipfile.ZipFile(zpath) as z:
        for n in z.namelist():
            assert '\\' not in n and (dest/n).resolve().is_relative_to(dest.resolve())
            if not (dest/n).exists():z.extract(n,dest)
            assert (dest/n).read_bytes()==z.read(n)
    g,val,t,prov=registry()
    prior=read(home/'evidence/validation.json')['metrics']['D-P-25858']
    ins=[[r['model_output'],r['document_text']] for r in val]
    child="""import sys,json
from spanver.product import verify
data=json.load(sys.stdin)
out=[]
for a,d in data:
 o=verify(a,d,backend='compact')
 assert 0<=o['ai_share']<=1
 for s in o['spans']:
  assert 0<=s['start']<=s['end']<len(a)
  assert 0<=s['risk']<=1 and 0<=s['confidence']<=1
 out.append(o['spans'])
print(json.dumps(out,ensure_ascii=True,sort_keys=True,allow_nan=False))
"""
    result=dict(utc=now(),package=h(zpath),protocol_version='1.0.0',runs={})
    for python in [sys.executable,os.environ['PY10']]:
        name=subprocess.check_output([python,'-B','-S','-V']).decode().strip()
        print(name,now(),flush=True)
        output=subprocess.check_output([python,'-B','-S','-E','-X','utf8','-c',child],cwd=dest,input=json.dumps(ins).encode())
        spans=json.loads(output)
        m=evaluate(val,spans)
        assert counts(m)==counts(prior)
        assert m['fragment_candidate_level']['out_of_universe_predictions']==prior['fragment_candidate_level']['out_of_universe_predictions']
        print(name,digest(spans),brief(counts(m)),flush=True)
        result['runs'][name]=dict(metrics=m,sha256=digest(spans),matches=True)
        save(tmp/'replay62.json',result)
    print('complete',now(),flush=True)
if __name__=='__main__':main()
