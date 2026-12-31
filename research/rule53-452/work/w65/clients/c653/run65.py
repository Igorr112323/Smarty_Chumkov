"""C65.3. Inspect statically or, on explicit selection, run isolated synthetic clients on Windows."""
import sys,os,hashlib,stat
from pathlib import Path
TOP=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and sys.dont_write_bytecode
        and TOP==Path('F:/Smarty_Chumkov_work/work/w65/clients/c653') and not (TOP/'__pycache__').exists()):
    raise RuntimeError('Use the isolated interpreter on F')
PIN={
  "browser65.cjs": "02f9affa54c642b396e8808e8a7f0ceec19f82f42ca5e845463778f7788fed43",
  "extended65.py": "0c7ab95abe6a2a4f7ee11c8f5b4e11d4ee5d80b335b31f1e25b957d7ff541d74",
  "integrity65.py": "59f8a89a1eaa345399d9ae469b1bc3a3fa97062e14f6796dd5920afe0f759d9b",
  "members65.json": "3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3",
  "owner65.py": "833db3344b06613149c52566909df3abb1d6c19f719b4954a0fe621fde329e71",
  "plan.md": "67c87ac095b715e985b8f55a3c59802fb4bdb7fd49bba2fb28a4277a5afd3b04",
  "probe65.py": "30ebc8aac9bcada5a35300778a84cac34e50c5a53acd503c13984d3ba21352e8",
  "recount65.py": "59da14c424ad8b61627e5cdf2488a838d212d5a9580105cf94c2a51d9f5c69d7",
  "registration.json": "b2745ea8bfa70b80e3b7b732207ef5cc9752c807a87e853d769d4214cfe60bfc",
  "specimens65.py": "e4bf6f72023aff3943b3406b0996862f9abe03e8702670c0e0a5ea60da988ace",
  "tape65.py": "af4ea2956cd03c2c424bbcb5d9ae556364326de5ee458ec1b2194e3ee18c5e25",
  "transport65.py": "fd3d9b1fab156046cac2885584155cd676f60c5f301f5253d67468207eb9a273",
  "worker65.py": "c0fc1f1cde9f9ecdec629cae20ac81c7b7cffed8f49aa5c854b025150020cc51"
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
    return {**PIN,'run65.py':H(local(TOP/'run65.py'))}
def parse(items,domain):
    split=items.split(',')
    need(split and set(split)<=set(domain) and len(split)==len(set(split)),'invalid selection')
    return [t for t in domain if t in split]
def args():
    parser=argparse.ArgumentParser(description=__doc__)
    actions=parser.add_subparsers(required=True,dest='action')
    for name in ('inspect','run'):
        a=actions.add_parser(name)
        a.add_argument('--zip',type=Path,required=True)
        a.add_argument('--zip-sha',required=True)
        a.add_argument('--approval',type=Path)
        a.add_argument('--approval-sha')
        a.add_argument('--exe',type=Path)
        a.add_argument('--exe-sha')
        a.add_argument('--tier',choices=('quick','normal','full'),default='quick')
        a.add_argument('--arms',default='zip310,zip312',help='zip310,zip312,exe')
        a.add_argument('--suites',default='direct',help='direct,cli,http,gui')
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
    need(report==summarise(root,report['start']),'records no longer match')
    print('ABI comparison',js(report['direct_comparison']).decode())
    print('Verified receipts',opts.receipt_sha,report['passed'],report['total'],'selected ok',report['ok'])
    return 0 if report['ok'] else 2
def inspect(opts):
    arms=parse(opts.arms,ARMS)
    suites=parse(opts.suites,SUITES)
    need(('exe' not in arms and opts.exe is None and opts.exe_sha is None)
        or ('exe' in arms and opts.exe and digest(opts.exe_sha) and set(suites)-{'direct'}),'EXE selection')
    need(bool(opts.approval)==bool(opts.approval_sha),'approval pair')
    binaries,identity=archive(opts.zip,opts.zip_sha,opts.approval,opts.approval_sha)
    exe=None
    if 'exe' in arms:
        exe=native(opts.exe,opts.exe_sha)
        identity.update(exe=opts.exe_sha,exe_bytes=len(exe))
    refs=[k for k in ('zip310','zip312') if k in arms or (k=='zip310' and 'exe' in arms)]
    need(refs,'at least one reference ABI')
    interpreters={k:H(interpreter(k).read_bytes()) for k in refs}
    browser=browser_env() if 'gui' in suites else None
    result=dict(stage='C65.3',tier=opts.tier,arms=arms,suites=suites,references=refs,technical=identity['technical'],
        identity=identity,synthetic_only=True,controls=self_control(),interpreters=interpreters,browser=browser)
    print('Inspected without candidate execution',stamp(result),identity['entry_count'],identity['zip_bytes'],
          'technical',identity['technical'],'suites',suites,'arms',arms,flush=True)
    print('Pinned interfaces',js(dict(clients=identity['clients'],http_server=identity['http_server'],page=identity['page'],
          delta=identity['binding'],features=identity['feature_file'],reference_abis=refs,
          rule_variant=identity['rule_variant'],rule_source=identity['rule_source'])).decode(),flush=True)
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
             rule_variant=identity['rule_variant'],routes={key:q['route'] for key,q in ref['rows'].items()},
             negative=True,tasks=gui_tasks(spec,arm))
    emit(folder/'job.json',job)
    processed(folder,[os.environ['NODE63'],str(TOP/'browser65.cjs')],1200,True)
    evidence=verify_gui(folder,arm,spec,ref,identity)
    emit(folder/'complete.json',evidence)
def one(root,arm,head,init,reports,spec):
    expected=reports['zip310'] if arm=='exe' else reports[arm]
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
    need(not init['technical'] and init['identity']['feature_file'] and digest(init['identity']['binding']),'only approved feature candidates may execute')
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
        report=summarise(root,head)
        receipt=emit(root/'complete.json',report)
        print('ABI comparison',js(report['direct_comparison']).decode(),flush=True)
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
    if opts.action=='check':return check(opts)
    start=inspect(opts)
    if opts.action=='inspect':return 0
    return run(opts,*start)
if __name__=='__main__':raise SystemExit(main())
