"""Runtime-only copy of the pinned CPU dependencies. Never modifies the inputs."""
from delivery63 import *
import shutil
from spanver.model_features import weights_sha
CONF='de8a80ed665a76912f515798e013e90059ac429872e92ef01bed81356c0ff11a'
REF=RUN/'optional'
CONTROL='Y-18331'
def check(folder,title,pins):
    target,weights,meta=pins
    path=REF/(title+'.json')
    if path.exists():return read(path)
    cmd=[sys.executable,'-I','-B','-S','-X','utf8',str(CODE/'optworker363.py'),str(folder),str(target),str(weights)]
    job=subprocess.run(cmd,env=env_clean(),cwd=folder,capture_output=True,timeout=1200)
    if job.returncode:raise RuntimeError(job.stderr.decode('utf8','replace')[-1600:])
    result=json.loads(job.stdout)
    n=sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())
    total=n+meta['deployed_bytes']+meta['model_bytes']
    return lock(path,dict(utc=now(),name=title,worker=sha(CODE/'optworker363.py'),result=result,
          app=n,total=total,under_1500_MB=total<=1500000000,runtime=sha(REF/'runtime.json')))
if __name__=='__main__':
    assert plan('optional')==CONF
    inputs=(Path(os.environ['BDEPS63'])/'runtime',Path(os.environ['BERT63']),read(REF/'runtime.json'))
    assert sha(REF/'files.json')==inputs[-1]['files']
    for label,directory in zip(('runtime','model'),inputs):
        for name,(size,digest_expected) in read(REF/'files.json')[label].items():
            assert (directory/name).stat().st_size==size and sha(directory/name)==digest_expected
    item=catalog('Y')[0]
    assert item['name']==CONTROL
    print(check(unpacked(item),'engineering',inputs),flush=True)
