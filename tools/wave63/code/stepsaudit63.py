"""Review the original 37 completed open steps on the retained F: laboratory, without new predictions."""
from pathlib import Path
import sys,os,json,csv,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
STEPS='A B C D E F FACTS G H J L PRIOR K FACTORY M N O Q RTEACH R SLEARN S T U V W X Y ZTEACH Z AA AC AD AE AF AG AH AI'.split()
H='d00559e354acee19f4c1c38e802b41953b84e10a068a5400dfa9676a24eb2a63'
def readonly(event,args):
    if (event.startswith('socket.') or event in {'subprocess.Popen','os.system','os.remove','os.rename','os.rmdir','os.link','os.symlink','os.chmod','os.truncate'}):
        raise PermissionError(event)
    if event=='open':
        path,mode,flags=args
        if set(mode or '') & set('xwa+') or flags & (os.O_CREAT|os.O_APPEND|os.O_TRUNC|os.O_RDWR|os.O_WRONLY):
            raise PermissionError('Read-only audit')
    if event=='os.mkdir' and not os.path.isdir(args[0]):raise PermissionError('No new directory')
def main():
    assert __debug__ and sys.version_info[:3]==(3,12,14)
    assert len(sys.argv)==1
    sys.addaudithook(readonly)
    import refit63 as run,reissue63 as packs
    kit=Path(os.environ['KIT63'])
    saved=kit/'evidence/replay'
    assert run.sha(Path(run.__file__))=='60a479d019ed8804780d1cca2134b2d5019025e26846d0e5f569096436205744'
    assert run.sha(Path(packs.__file__))=='41ccdc5b6ff87a8af828eedc34898a37f8777a8e06d4da52ac4c4fea0c4ac743'
    dest=run.directory('replay63-01');run.guard(dest)
    assert run.sha(saved/'rebuilt/complete.json')==H==run.sha(dest/'rebuilt/complete.json')
    with (kit/'tables/reproduction-steps.csv').open(encoding='utf-8-sig',newline='') as f:items=list(csv.DictReader(f))
    assert len(items)==37 and [v['step'] for v in items]==[v for v in STEPS if v!='PRIOR']
    assert sorted(q.stem for q in (dest/'steps').glob('*.json'))==sorted(v['step'] for v in items)
    assert len(list((dest/'checked').glob('*.json')))==39
    assert len(run.read(dest/'fixed.json')['inputs'])==6
    for f,h in run.read(dest/'fixed.json')['inputs'].items():
        assert run.sha(dest/f)==run.sha(run.BASE/f)==h
    for item in items:
        tag=item['step']
        rec=run.read(dest/'steps'/(tag+'.json'))
        module,argv,names=run.definition(tag)
        assert module+'.py'==item['program']
        assert rec['module']==item['code_sha256']==run.sha(run.CODE/item['program'])
        assert rec['log']==item['log_sha256']==run.sha(dest/'logs'/rec['logfile'])
        assert rec['args']==argv and rec['driver']==item['driver_sha256']
        assert all((dest/'checked'/(s+'.json')).is_file() for s in names)
        run.invoke(dest,tag)
    packs.verify_all(dest)
    print('Verified 37 recorded steps, 39 families, 555153 choices, 253 ZIPs. No new model calls.')
if __name__=='__main__':main()
