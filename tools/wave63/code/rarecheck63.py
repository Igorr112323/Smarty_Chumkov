"""Compare the guarded functions under both supported interpreters."""
from engine63 import *
from compat63 import catalog
SCRIPT=CODE/'rareworker63.py'
def test():
    it=catalog('AG')[0]
    rows={}
    for py in (os.environ['PY10'],sys.executable):
        batch={}
        for variant in ('base','E1','E2'):
            z,u=location(it,variant)
            item=proof(it,variant)
            p=subprocess.run([py,'-I','-B','-S','-X','utf8',str(SCRIPT)],cwd=u,env=env_clean(),
                         capture_output=True,timeout=200)
            if p.returncode:raise RuntimeError(p.stderr.decode('utf8','replace')[-600:])
            result=json.loads(p.stdout)
            v=result['version']
            batch[variant]=dict(archive=item['sha256'],result=result)
            print('parity',v,variant,result['sentences'],result['events'],now(),flush=True)
        assert batch['base']['result']==batch['E1']['result']==batch['E2']['result']
        rows[v]=batch
    return lock(RUN/'engineering/extra_cases.json',dict(utc=now(),worker=sha(SCRIPT),program=sha(Path(__file__)),
           method=it['name'],inside_version=True,versions=rows,comparisons=4))
if __name__=='__main__':test()
