from funcbase63 import *
from delivery63 import catalog
PROFILE=RUN/'engineering/hot'
SCRIPT=CODE/'hotworker63.py'
def profile(it,folder=None,dest=None):
    path=dest or PROFILE/(it['name']+'.json')
    if path.is_file():return read(path)
    if folder is None:folder=unpacked(it)
    cmd=[os.environ['PY10'],'-I','-B','-S','-X','utf8',str(SCRIPT)]
    t=subprocess.run(cmd,cwd=folder,capture_output=True,env=env_clean(),timeout=600)
    if t.returncode:raise RuntimeError(t.stderr.decode('utf8','replace')[-680:])
    values=json.loads(t.stdout)
    assert all(x['method']==it['name'] for x in values.values())
    print(it['name'],[round(z['single'],4) for z in values.values()],now(),flush=True)
    return lock(path,dict(utc=now(),program=sha(Path(__file__)),worker=sha(SCRIPT),test='engineering/only',
         measurements=values,archive=it['sha256'],method=it['name'],plan=plan('optimization')))
def main():
    assert plan('optimization')=='1124c44197ceee9645dc521dde603241f03b85b7281755b30e9280d05ecf1050'
    if sys.argv[1:]==['--selected']:
        it,zip_,folder=selected()
        profile(it)
    else:
        assert not sys.argv[1:]
        for s in ('Y','AA','AF','AH','AI','Q'):
            it=catalog(s)[0]
            assert it['index']==read(RUN/s/'lock.json')['chosen']['S']
            verify_directory(archive(it),unpacked(it),it['sha256'])
            profile(it)
if __name__=='__main__':main()
