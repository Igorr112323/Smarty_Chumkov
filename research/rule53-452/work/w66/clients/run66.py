"""C66.1. Inspect statically or, on explicit selection, run isolated synthetic clients on Windows."""
import sys,os,hashlib,stat
from pathlib import Path
TOP=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and sys.dont_write_bytecode
        and TOP==Path('F:/Smarty_Chumkov_work/work/w66/clients') and not (TOP/'__pycache__').exists()):
    raise RuntimeError('Use the isolated interpreter on F')
PIN={
  "browser65.cjs": "77a3a8677c21e8b32b085cbff961cb8e099c3861b4e19fd65d21e43369ec999b",
  "probe65.py": "3c0203034f8ea3eed1cbb85048a7ab0777df6d1b52978dbdbb53b829de5632f0",
  "owner65.py": "833db3344b06613149c52566909df3abb1d6c19f719b4954a0fe621fde329e71",
  "specimens65.py": "e4bf6f72023aff3943b3406b0996862f9abe03e8702670c0e0a5ea60da988ace",
  "extended65.py": "6a56e84ff1c32da6f38fde3bfe261994d60cfa8308aa13064d58df2509e4de4d",
  "transport65.py": "fd3d9b1fab156046cac2885584155cd676f60c5f301f5253d67468207eb9a273",
  "recount65.py": "73787ffff88d23619d1278251e2f374cc0e181fe4cc2eea557d8259caed05798",
  "integrity65.py": "7208bcd729884922546cb056413dfc1160cc61682cb98bf5c5d28f322df54af1",
  "plan.md": "4f4dbf1148a4cb11b23621f571beb5e242d1222a8688234eea1124f23f6837da",
  "worker65.py": "25e43e31fcad8f9f7f27e3932bf29a5ee5f08f901ffcbd5872f553290baadcf2"
}
def lock():
    for name,h in PIN.items():
        fn=TOP/name
        st=fn.lstat()
        if fn.resolve()!=fn or st.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT or st.st_nlink!=1 or hashlib.sha256(fn.read_bytes()).hexdigest()!=h:
            raise RuntimeError('Changed dependency '+name)
lock()
sys.path.insert(0,str(TOP))
import argparse,time
from recount65 import *
import owner65 as own
ARMS=('zip310','zip312','exe')
SUITES=('direct','cli','http','gui')
def self_control():
    lock()
    return {**PIN,'run66.py':H(local(TOP/'run66.py'))}
def parse(items,domain):
    split=items.split(',')
    need(split and set(split)<=set(domain) and len(split)==len(set(split)),'invalid selection')
    return [t for t in domain if t in split]
def args():
    parser=argparse.ArgumentParser(description=__doc__)
    actions=parser.add_subparsers(required=True,dest='action')
    actions.add_parser('static')
    for name in ('inspect','run'):
        a=actions.add_parser(name)
        a.add_argument('--approval',required=True)
        a.add_argument('--approval-sha',required=True)
        a.set_defaults(arms=','.join(ARMS),suites=','.join(SUITES),tier='full')
        if name=='run':a.add_argument('--tag',required=True)
    a=actions.add_parser('check')
    a.add_argument('--tag',required=True)
    a.add_argument('--receipt-sha',required=True)
    return parser.parse_args()
def workdir(tag):
    need(re.fullmatch(r'[a-z0-9-]{2,40}',tag) and not BAD.search(tag),'tag')
    return HERE/('run-'+tag)
def check(opts):
    root=clean(workdir(opts.tag),HERE,True)
    need(digest(opts.receipt_sha),'receipt')
    report=strict(local(root/'complete.json',opts.receipt_sha))
    init=strict(local(root/'start.json',report['start']))
    need(init['controls']==self_control() and init['synthetic_only'] is True,'wrong script')
    ident=init['identity']
    q,path,index,exefile=registered(ident['approved'],ident['binding'])
    need(ident['zip']==q['zip']and ident['exe']==q['exe']and ident['files']==index,'source changed')
    need(report==summarise(root,report['start']),'records no longer match')
    print('Verified receipts',opts.receipt_sha,report['passed'],report['total'],'selected ok',report['ok'])
    return 0 if report['ok'] else 2
def inspect(opts):
    q,opts.zip,index,opts.exe=registered(opts.approval,opts.approval_sha)
    opts.zip_sha,opts.exe_sha=q['zip'],q['exe']
    arms=parse(opts.arms,ARMS)
    suites=parse(opts.suites,SUITES)
    need(('exe' not in arms and opts.exe is None and opts.exe_sha is None)
        or ('exe' in arms and opts.exe and digest(opts.exe_sha) and set(suites)-{'direct'}),'EXE selection')
    need(bool(opts.approval)==bool(opts.approval_sha),'approval pair')
    binaries,identity=archive(opts.zip,opts.zip_sha,opts.approval,opts.approval_sha)
    exe=None
    if 'exe' in arms:
        exe=native(opts.exe,opts.exe_sha)
        identity.update(exe=opts.exe_sha,exe_bytes=len(exe),approved=opts.approval,reference=q['receipt'])
    refs=[k for k in arms if k!='exe'] or ['zip312']
    interpreters={k:H(interpreter(k).read_bytes()) for k in refs}
    browser=browser_env() if 'gui' in suites else None
    result=dict(stage='C66.1',tier=opts.tier,arms=arms,suites=suites,references=refs,technical=identity['technical'],
        identity=identity,synthetic_only=True,controls=self_control(),interpreters=interpreters,browser=browser)
    print('Inspected without candidate execution',stamp(result),identity['entry_count'],identity['zip_bytes'],
          'technical',identity['technical'],'suites',suites,'arms',arms,flush=True)
    return result,binaries,exe
def argv(root,kind,arm,head):
    if arm=='exe':
        exe=root/'binary/spanver.exe'
        local(exe,strict(local(root/'start.json',head))['identity']['exe'])
        return [str(exe)]
    return [str(interpreter(arm)),'-I','-B','-S','-X','utf8','-u',str(TOP/'worker65.py'),kind,arm,head]
def processed(folder,cmd,timeout,browser=False):
    out,err,receipt=own.process(cmd,folder,browser=browser,timeout=timeout)
    receipt['stdout']=put(folder/'process.out',out)
    receipt['stderr']=put(folder/'process.err',err)
    emit(folder/'process.json',receipt)
    need(receipt['exit']==0 and not receipt['timeout'],'process failure in '+folder.name)
def direct_set(root,arm,head):
    folder=mkdir(root/('direct-'+arm))
    processed(folder,argv(root,'direct',arm,head),600)
    return read(folder/'combined.json')
def wait_released():
    until=time.monotonic()+155
    while True:
        try:
            port_free()
            return True
        except OSError as e:
            if getattr(e,'winerror',0) not in (10013,10048) or time.monotonic()>=until:raise
            time.sleep(.5)
@contextmanager
def listener(root,arm,head):
    folder=mkdir(root/('http-'+arm))
    port_free()
    line=argv(root,'http',arm,head)+['serve','--host','127.0.0.1','--port','8765']
    row=dict(address=ORIGIN,owned=False,alive=False,port_after=False)
    try:
        with own.isolated(line,folder) as (p,mem):
            row['banner']=own.firstline(p,70)
            need(row['banner']=='Spanver  http://localhost:8765/  (compact)' and p.poll() is None,'listener identity')
            row['owned']=True
            try:yield folder
            finally:row.update(mem(),alive=p.poll() is None)
        row['port_after']=wait_released()
    finally:
        row['ok']=row['owned'] and row['alive'] and row['port_after']
        emit(folder/'server.json',row)
    need(row['ok'],'listener evidence')
def gui(root,arm,ref,spec,identity):
    folder=mkdir(root/('gui-'+arm))
    browser_env()
    job=dict(inputs=str(root/'inputs'),input_sha=H(local(root/'inputs/spec.json')),page=identity['page'],
             routes={key:q['route'] for key,q in ref['rows'].items()},negative=True,tasks=gui_tasks(spec,arm))
    emit(folder/'job.json',job)
    processed(folder,[os.environ['NODE63'],str(TOP/'browser65.cjs')],1200,True)
    evidence=verify_gui(folder,arm,spec,ref,identity)
    emit(folder/'complete.json',evidence)
def one(root,arm,head,init,reports,spec):
    expected=reports.get(arm,reports[init['references'][0]])
    suites=init['suites']
    if 'cli' in suites:
        folder=mkdir(root/('cli-'+arm))
        prefix=argv(root,'cli',arm,head)
        def invoke(a):
            return own.process(prefix+a,folder,timeout=250)
        run_checks(root,folder,expected,invoke)
    if 'http' in suites or 'gui' in suites:
        with listener(root,arm,head) as service:
            if 'http' in suites:service_checks(root,service,expected,init['identity']['page'])
            if 'gui' in suites:gui(root,arm,expected,spec,init['identity'])
def run(opts,init,package,exe):
    if 'http' in init['suites'] or 'gui' in init['suites']:port_free()
    root=mkdir(workdir(opts.tag))
    try:
        spec=stage_all(root,init['tier'])
        unpack(package,root)
        if exe is not None:put(mkdir(root/'binary')/'spanver.exe',exe)
        need(inventory(root/'package')==init['identity']['files'],'stage inventory')
        init.update(utc=now(),spec=H(local(root/'inputs/spec.json')))
        head=emit(root/'start.json',init)
        print('Start',opts.tag,head,flush=True)
        reports={}
        for arm in init['references']:
            reports[arm]=direct_set(root,arm,head)
            print('Direct',arm,reports[arm]['inputs'],'changed',reports[arm]['changed'],flush=True)
        for arm in init['arms']:
            one(root,arm,head,init,reports,spec)
            print('Completed selected checks for',arm,flush=True)
        need(self_control()==init['controls'],'controller changed')
        q,_,index,_=registered(opts.approval,opts.approval_sha)
        need(q['zip']==opts.zip_sha and q['exe']==opts.exe_sha and index==init['identity']['files'],'changed product')
        report=summarise(root,head)
        receipt=emit(root/'complete.json',report)
        print('Receipt',receipt,report['passed'],report['total'],'ok',report['ok'],'full',report['complete_scope'],flush=True)
        return 0 if report['ok'] else 2
    except Exception as e:
        failure=show_error(e)
        emit(root/'incident.json',dict(utc=now(),failure=failure,partial=True,synthetic_only=True))
        print('Incomplete',failure,flush=True)
        raise
def main():
    if __name__!='__main__':raise RuntimeError('script only')
    environment()
    sys.addaudithook(net_guard)
    opts=args()
    if opts.action=='static':
        controls=self_control()
        mod=auth()
        assert mod.R==W and browser_env()==WEB
        for k in ACTUAL:assert H(interpreter(k).read_bytes())==PY[k]
        for k in controls:
            if k.endswith('.py'):compile(local(TOP/k),k,'exec')
        for key in ('stage_all','full_direct','verify_gui','run_checks','service_checks','summarise'):
            assert callable(globals()[key])
        print('No product executed',len(controls),stamp(controls),len(list(demo.pairs('full'))))
        return 0
    if opts.action=='check':return check(opts)
    start=inspect(opts)
    if opts.action=='inspect':return 0
    return run(opts,*start)
if __name__=='__main__':raise SystemExit(main())
