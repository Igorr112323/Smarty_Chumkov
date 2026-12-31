"""Verified release inputs to the existing time65c controller. No edits to worker, metrics or scenarios."""
from pathlib import Path
import os,sys,hashlib,json,traceback,re
Q=Path(__file__).resolve().parent
assert Q==Path('F:/Smarty_Chumkov_work/work/w66/qa')and __debug__
assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
def checked(p,s):assert hashlib.sha256(p.read_bytes()).hexdigest()==s and p.resolve()==p
checked(Q/'approval452.py','aa49f90a746894101861532f622afc8b5bdf160bd4b70a8edf6a77400dea9343')
sys.path.insert(0,str(Q))
import approval452 as a
TM=a.W65/'timing'
PRG='65fe9efe5bc54b8c615ca241ca5dd370a7e1c533657ef7ce25d0bd17e00a3ce4'
BIND='ff8bab7b7088f9754f89891450230fb16b1ad7600a1f2240317c80298eea2042'
checked(TM/'time65c.py',PRG);checked(TM/'binding65c.py',BIND)
sys.path.insert(0,str(TM))
import time65c as t
g=t.g
assert Path(t.__file__)==TM/'time65c.py'and Path(g.__file__)==TM/'binding65c.py'
def guard(event,args):
    if event=='open'and type(args[0])in (str,bytes):
        name=os.fsdecode(args[0]).lower().replace(chr(92),'/')
        if name.endswith(('.jsonl','.ndjson','.parquet','/splits.json','/semantic_acceptance.json'))or any(x in name for x in ('/held','/test301','/validation/','/quality/public/','/extra/','/m7/','/m8/')):
            raise RuntimeError('No dataset')
        if args[2]&(os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC)and name not in ('nul','nul:')and not name.startswith('f:/'):
            raise RuntimeError('No writes outside F')
    if event in ('socket.connect','socket.getaddrinfo','socket.bind','os.system','os.startfile'):raise RuntimeError('offline')
sys.addaudithook(guard)
def pinned():
    a.input_checks()
    assert not any(n=='spanver'or n.startswith('spanver.')for n in sys.modules)
    checked(TM/'time65c.py',PRG);checked(TM/'binding65c.py',BIND)
    return g.static_sources()
def check():
    contents,defs=pinned()
    assert len(t.CHECK)==11
    for x in (t.validate,t.cases,t.campaign,t.attempt,t.route,t.group_rows):
        assert Path(x.__code__.co_filename)==TM/'time65c.py'
    print('Static verified',len(contents),len(defs),'source files',PRG,BIND)
def timing(tag,sig,job):
    check()
    release=a.approved(tag,sig)
    note,folder,rec,names,exe,info=release
    assert rec['zip']==note['zip']
    args=t.cli(['full','--frozen','--tag',job,'--package',str(folder),'--zip-sha256',note['zip'],'--receipt-sha256',note['receipt']])
    assert args.mode=='full'and args.arms=='both'and args.abis=='both'and args.frozen
    output=t.fresh(Q/'timing',job)
    try:
        g.put(output/'launch.json',dict(options=vars(args),utc=g.utc(),script=PRG,bindings=BIND,
            runner=a.h(a.get(Path(__file__))),release=sig,plan=a.PL,registered=tag))
        scratch=output/'tmp';scratch.mkdir()
        for k in ('TEMP','TMP','TMPDIR'):os.environ[k]=str(scratch)
        bench,identities=g.load_bench()
        compact=dict(zip=note['zip'],bytes=rec['bytes'],receipt=note['receipt'],variant=note['method'],
                files=len(names),expanded=g.digest(g.canonical(names)),product=names['spanver/product.py'],
                weights=note['model'],proof=note['proof'],manifest=rec['manifest'],selector=rec['config'])
        folders=dict(compact=folder/'expanded',rule53=output/'baseline85')
        baseline,original=g.baseline_tree(folders['rule53'])
        material=dict(compact=compact,rule53=baseline)
        def recheck(family):
            if family=='compact':
                assert a.approved(tag,sig)==release
                g.compare_tree(folders['compact'],names)
            elif family=='rule53':
                g.same_file(g.WORK/g.BASE,g.BASE_HASHES[g.BASE])
                g.compare_tree(folders['rule53'],original)
            else:raise RuntimeError('Unexpected series')
            pinned()
        assert set(t.ordered(args))=={('compact','310','compact310'),('compact','312','compact312'),
                   ('rule53','310','rule53'),('rule53','312','rule53')}
        for family,abi,arm in t.ordered(args):assert len(t.cases(bench,arm,'full'))==11
        print('44 serial workers',g.utc(),flush=True)
        summary=t.campaign(output,args,bench,identities,material,folders,t.route,recheck)
        path=output/('complete.json'if summary['integrity_ok']else'incomplete.json')
        assert g.strict(path.read_bytes())==summary
        assert summary['attempts']==44 and not summary['engineering']
        print('Attempted',summary['attempts'],'verified',summary['valid_measurements'],a.h(a.get(path)),flush=True)
        if not summary['integrity_ok']:return 3
        return 0
    except BaseException:
        g.put(output/'failure.json',dict(utc=g.utc(),detail=traceback.format_exc()))
        raise
if __name__=='__main__':
    if sys.argv[1:]==['static']:check()
    else:raise SystemExit(timing(*sys.argv[1:]))
