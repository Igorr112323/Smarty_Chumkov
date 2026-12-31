"""Make a checked private copy on F of the original ZIP, exact rule chain and evaluators. No corpora."""
from pathlib import Path
import sys,os,subprocess,json,hashlib,zipfile,re
u=Path(os.environ['WORK65'])
root=Path(os.environ['ROOT_PROJECT']);w=Path(os.environ['WORK64']);v=Path(os.environ['WORK63'])
f=u.parents[1]
s61=Path(os.environ['W61_CODE']);s60=Path(os.environ['W61_PREV'])
def js(p):return json.loads(p.read_bytes())
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert __debug__ and u==Path(__file__).resolve().parent==Path('F:/Smarty_Chumkov_work/work/w65')
assert root==f/'work/repo' and Path(os.environ['TEMP']).drive=='F:'
assert sh(w/'qualification/release-lock.json')=='fa18c3be69b40023a4b23793b788be723612fcec83008f61d0377d090b081c8d'
assert sh(w/'review/status-311310.json')=='e0a8799ae00ee155745833b6ac5d2da150aa45cf351ea7eeff9410ed1503eeb0'
import datetime
r=js(w/'review/status-311310.json')
def git(*args):
 p=subprocess.run(['git','--no-optional-locks','--no-lazy-fetch','-C',str(root),*args],check=True,capture_output=True)
 return p.stdout.replace(b'\\r\\n',b'\\n')
h=git('rev-parse','HEAD').decode().strip()
br=git('branch','--show-current').decode().strip()
st=git('status','--porcelain=v1','--untracked-files=all')
n=len(st.splitlines());tree=hashlib.sha256(st).hexdigest()
print(h,br,n,tree)
assert (h,br,n,tree)==tuple(r[v] for v in ['head','branch','n','tree'])
assert sh(w/'plan.md')==r['plan'] and sh(w/'registration.json')==r['registration']
for p,val0 in r['evaluation'].items():assert sh(root/p)==val0

out=u/'original'
out.mkdir()
p=Path(os.environ['W61_ZIP'])
assert sh(p)=='d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec'
assert sh(root/'tools/rule53.py')=='96422483768fdfbffafbfcecb8326ee8bcf5f8ba198da6b8f737e18e476d09ec'
def put(place,data):
    assert place.resolve()==place and out in place.parents
    place.parent.mkdir(parents=True,exist_ok=True)
    with place.open('xb') as fp:
        fp.write(data);fp.flush();os.fsync(fp.fileno())
    assert place.read_bytes()==data
    return sh(place)
def store(x):
    assert f in x.parents and x.resolve()==x
    target=out/x.relative_to(f)
    assert put(target,x.read_bytes())==sh(x)
    return target
p2=store(p)
with zipfile.ZipFile(p2) as arc:
    assert arc.testzip() is None and len(arc.namelist())==len(set(arc.namelist()))==86
    for n in arc.namelist():
        assert (n=='README.txt' or n.startswith('spanver/')) and re.fullmatch(r'[a-zA-Z0-9_./-]+',n)
        assert not any(t in n.lower() for t in ('..','held','test301','manifest.jsonl','/data/','/tests/','/fixtures/'))
        put(out/'zip023'/n,arc.read(n))
inputs=[]
for n in ['39','42','42b','43b','44','46','47','48','53']:inputs.append(root/('tools/rule'+n+'.py'))
inputs+=[root/n for n in ['spanver/evaluate.py','spanver/protocol_candidates.py','spanver/v7_inputs.py',
       'tools/training_registry.py','tools/wave62/common62.py','tools/wave62/audit62.py','tools/wave62/grid62.py','docs/protocol.md']]
inputs+=[w/'data64.py',w/'flow64.py',w/'registration.json',w/'review/status-311310.json',
      u/'Session65.ps1',Path(__file__).resolve(),s61/'fit61.py',s60/'models60.py',s60/'train_detector_ranker.py',s60/'refit36.py']
inputs+=[v/'code'/n for n in ['common63.py','recount63.py','pathfit63.py','pathrun63.py','pathchild63.py','teacherR63.py','admission63.py','continuity63.py']]
for source in inputs:store(source)
inventory={t.relative_to(out).as_posix():sh(t) for t in sorted(out.rglob('*')) if t.is_file()}
rec=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),branch=br,head=h,dirty_lines=len(st.splitlines()),
           status_sha=tree,zip=sh(p2),zip_bytes=p2.stat().st_size,files=inventory,previous_release=sh(w/'qualification/release-lock.json'),
           held_authorized=False,accessed_data=False)
print('Preserved',len(inventory),put(out/'proof.json',(json.dumps(rec,sort_keys=True,indent=2)+'\n').encode()))
