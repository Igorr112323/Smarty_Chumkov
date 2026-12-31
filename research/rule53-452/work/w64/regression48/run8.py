"""R64.8. Preparation is static. Only --zip without --preflight can start the immutable worker."""
import argparse,ast,hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN={
  "plan.md": "78ac982cb85ce94a3f166b2c3360ad0c61c5ee75807925e37b66da1931036e6f",
  "registration.json": "df6af775fe421953e897b2b0640f3a8eb25e45421682f888df8562c2b631faf5",
  "plan-controls.md": "251e88ac4e408a8b419ab863270d83f22e0e09b98c8d54adf374a368639feec7",
  "trust8.py": "9eb0e34ea6e777fff9e2e2e90ae0154179319cf1120f66f97b39b01aca0557f7",
  "identity8.py": "3624cf778e2e9c5ea07c640fe6c1d5ef95a2bb7a4e49da9866e72bce5704c0b6",
  "format8.py": "e5088d66082800dcdbfa70022034b0b6e5b2eaab875582bb07551212e57bc0a1",
  "execution8.py": "e3df15be5e52b8df00d522e97495a3c152dfc254fe7eae6605ae475dc681d7a3",
  "admit8.py": "dcd1a9506254b95602323dedc260eb1e1c89765b7384f44898fb1d138d930197",
  "enroll8.py": "61b94f796ead804e3a7b47eb7d87c7a804036124d346087a5b51d9c2a13912af",
  "enroll8b.py": "47e49d04cdd7489b2c9ca0994caa615ac9c69355bb3a2f3dd969da77b4bbd091",
  "correction-a.md": "ed8021e890ebb09238115b03d73759680d826d045c45f6252b48565f84f574da",
  "register-a.txt": "90a7e3dc00b1ff996b70f43225c83c6fa7a60ea2f87ab65e398f3485d99550ba",
  "binding8.json": "8a915c3ba0fcb04819ee8dae6aceb8dfe058a41bb367bcfcc16aa5246ea29d8e",
  "issuer8.py": "2ca4cd10031ea0b4747f871449c550db215d3cde8fd945474214e0a252857da8",
  "plan-issuer.md": "5503f940e6d2329e1751e5a0be46e7d0b4975226023d0f8ba4be0be31f0e7585",
  "admit8b.py": "087268c185ca357e8845889125c1242e48da6eacc7773e8f0d05776e094102a9"
}
if not (__debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode and
        sys.version_info[:3]==(3,12,14) and HERE==Path('F:/Smarty_Chumkov_work/work/w64/regression48')):
    raise RuntimeError('Isolated Python 3.12.14 on F required')
for item,expected in PIN.items():
    path=HERE/item
    if path.resolve()!=path or path.stat().st_nlink!=1 or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise RuntimeError('Changed local dependency '+item)
sys.path.insert(0,str(HERE))
import trust8 as t
from trust8 import need,js,sha,checked,REG,BASE,W,CLI
AREA=REG/'confirmation'
def local():
    return {**PIN,'run8.py':sha(checked(HERE/'run8.py'))}
def same_worker():
    before=ast.parse(checked(REG/'run7.py'))
    after=ast.parse(checked(HERE/'execution8.py'))
    def text(tree,key):
        fn,=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==key]
        return ast.unparse(fn)
    need(text(before,'execute')==text(after,'execute'),'worker_execution')
    anchor="h(HERE / 'manifest7.json')"
    original=text(before,'verify')
    need(original.count(anchor)==1 and original.replace(anchor,"h(REVIEW / 'manifest8.json')")==text(after,'verify'),'worker_validation')
def source_context():
    old=t.load()
    import identity8,format8 as f
    need(Path(f.__file__)==HERE/'format8.py' and Path(identity8.__file__)==HERE/'identity8.py','new_controller')
    same_worker()
    exhibits=f.fresh()
    fmt=f.setup(old,exhibits)
    import issuer8
    fmt["sealed_sources"]=issuer8.inspect(fmt,exhibits[2])
    snap={k:old[k] for k in ('head','controls','inputs','nodes','python','pth','subprocess','pytest','requirements',
                             'ci_equivalent','real_inputs','vendor','allowlist')}
    snap.update(revision='R64.8',previous=t.PREVIOUS,admission7=t.HISTORY,local=local(),native=t.NATIVE,
         client=dict(manifest=t.CLIENT_M,admissions=t.CLIENT_A,gate=t.CLIENT),formats=fmt)
    need(snap['formats']['test_scope']==old['formats']['test_scope'] and f.names()==snap['allowlist'],'historical_nodes')
    return snap,exhibits,f
def preexisting():
    old=t.old_materials()
    same_worker()
    snap=json.loads(checked(HERE/'manifest8.json'))
    need(js(snap)==checked(HERE/'manifest8.json') and snap['local']==local(),'local_manifest')
    need(snap['revision']=='R64.8' and snap['previous']==t.PREVIOUS and snap['admission7']==t.HISTORY,'ancestry')
    need(snap['native']==t.NATIVE and snap['client']==dict(manifest=t.CLIENT_M,admissions=t.CLIENT_A,gate=t.CLIENT),'partners')
    for key in ('head','controls','inputs','nodes','python','pth','subprocess','pytest','requirements','ci_equivalent',
                'real_inputs','vendor','allowlist'):
        need(snap[key]==old[key],'prior_'+key)
    need(snap['formats']['test_scope']==old['formats']['test_scope'],'old_classification')
    import issuer8
    issuer8.sources()
    need(snap['formats']['sealed_sources']['inputs']==issuer8.PREPARED,'issuer_recheck')
    return snap
def check(snap,proof):
    fmt=snap['formats']
    expect={'L46':66,'L48':75}
    previous=json.loads(checked(REG/'admissions7.json',t.HISTORY))
    need(proof['issuer']=={'L46':'R45','L48':'R52'} and proof['issuer_bindings']==fmt['sealed_sources']['inputs'],'record_issuer')
    need(proof['manifest']==sha(js(snap)) and proof['revision']=='R64.8','proof_manifest')
    need(proof['totals']==dict(technical_passed=2,negative_rejected=141,unexpected=0),'proof_totals')
    need(proof['test_scope']==fmt['test_scope']['counts'] and proof['cache_count']==4 and proof['restored_body_count']==2,'scope')
    need(set(proof['results'])==set(expect) and not any(proof[k] for k in ('pytest_runs','product_executions','release_runs','client_runs')),'static_only')
    for tag,n in expect.items():
        item=proof['results'][tag]
        need(item['technical_only'] and item['accepted']==1 and item['rejected']==n and item['unexpected']==0,'pass')
        neg=item['negative']
        need(len({r['case'] for r in neg})==len(neg)==n and all(r['rejected'] and r['expected']==r['observed'] for r in neg),'negative')
        parent=previous['results']['L47' if tag=='L48' else tag]['negative']
        need([(x['case'],x['expected']) for x in parent]==[(x['case'],x['expected']) for x in neg[:66]],'preserved_66')
        pos=item['positive']
        source=fmt['technical'][tag]
        ident=fmt['identity'][tag]
        need(pos['variant']==tag and pos['zip']==source['zip'] and pos['receipt']==source['receipt'],'registered_product')
        need(pos['dag']==ident['dag'] and pos['members']==86 and pos['page_checks']==10 and pos['unchanged']==80,'registered_dag')
        need(pos['rename_in_memory_only'] and pos['primary_metadata_only'] and pos['clientsnext']['control']==fmt['clients']['manifest'],'client')
        need(pos['runtime']==ident['table'] and pos['lexical']==ident['lexical'] and pos['bridge']==ident['bridge'],'resources')
        need(pos['program_count']==70 and pos['edits']['identical_recovery'] and pos['historical_controls']==66,'scripts')
        need(set(pos['pycs'])=={'310','312'} and all(e['equal'] for e in pos['pycs'].values()),'caches')
        if tag=='L48':need(set(pos['restored_cache_bodies'])=={'310','312'},'restored_cache_bodies')
def verify(snap):
    data=checked(HERE/'admissions8.json')
    report=json.loads(data)
    check(snap,report)
    need(data==js(report),'canonical')
    print('R64.8',sha(js(snap)),sha(data),report['totals'],report['test_scope'],flush=True)
def release(opts,snap,artifacts,f):
    # A preflight without the signed primary release, its comparison and two input digests is rejected.
    import run7 as r7
    g=f.dag.gc
    import issuer8
    need(opts.xgp_input_sha==issuer8.PREPARED['L48'],'unregistered_primary_input')
    a,e,proposal,tech,c,page=artifacts[1]
    lock=g.strict(g.read(opts.lock,opts.lock_sha,cap=29_999_999)) if opts.lock==W/'qualification/release-lock.json' else None
    need(lock is not None,'canonical_lock')
    needed={p:sha(checked(HERE/p)) for p in ('run8.py','manifest8.json','admissions8.json')}
    g.map_pins(lock,{'work/w64/regression48/'+p:h for p,h in needed.items()})
    g.map_pins(lock,{f.dag.KEYS[key]:h for key,h in issuer8.PREPARED.items()})
    note=g.preflight(a,e,tech,artifacts[2],(c,page),opts.lock,opts.lock_sha,opts.xgp_input_sha,opts.zip,opts.exe)
    need(note['client_runs']==note['product_runs']==0 and note['lock']==opts.lock_sha,'clients_gate')
    all_hashes=set(r7.values(lock))
    archives=dict()
    rows=lock['products']
    former={r['zip'] for n in (3,4,5,6,7) for r in json.loads(checked(REG/f'manifest{n}.json'))['formats']['technical'].values()}
    former.add(r7.TECH)
    former.update(p['zip'] for p in f.PINS.values())
    for row,tag in zip(rows,('L48','L46'),strict=True):
        path=g.safe_release(row['zip'],'.zip')
        need(not r7.BLOCK.search(path.as_posix()),'release_domain')
        blob=g.read(path,row['zip_sha256'],cap=600000)
        need(sha(blob) not in former,'prior_release')
        files=f.unpack(blob,snap['allowlist'])
        d,details,_=f.validate(files,snap,approved=all_hashes)
        need(details['variant']==tag and details['model']==row['name'],'release_method')
        need(d==g.hashes(files),'released_members')
        archives[tag]=(files,d,details)
    files,d,details=archives['L48']
    primary=f.primary(lock,details['model'],opts.zip.relative_to(BASE).as_posix(),rows[0]['zip_sha256'],
                      dict(f.PINS['L48'],input_sha256=opts.xgp_input_sha))
    ui=page.check(REG/'pinned/tests/test_api.py',f.literal(files['spanver/web.py'],'PAGE'))
    need(ui['passed']==10,'page')
    caches=[name for name in files if name.endswith(('.pyc','.pyo')) or '__pycache__/' in name]
    need(set(caches)==set(f.CACHES.values()),'cache_names')
    launch={k:v for k,v in files.items() if k not in caches}
    need(len(launch)==84 and all(sha(b)==d[k] for k,b in launch.items()),'sources')
    ident=dict(technical=False,model=details['model'],zip=primary['zip_sha256'],lock=opts.lock_sha,
        manifest=needed['manifest8.json'],admissions=needed['admissions8.json'],primary=primary,
        members=d,bytecode_not_staged=caches,static_assertions=ui,admission=details,client_preflight=sha(js(note)))
    g.read(opts.zip,ident['zip'])
    g.read(opts.exe,note['exe'])
    g.read(opts.lock,opts.lock_sha)
    for path,h in needed.items():checked(HERE/path,h)
    need(not AREA.exists(),'attempt_exists')
    print('Static release preflight',sha(js(ident)),ident['zip'],ident['manifest'],flush=True)
    if opts.preflight:return 0
    import execution8
    return execution8.execute(AREA,snap,ident,launch)
def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    for k in ('prepare','admissions','check','verify'):mode.add_argument('--'+k,action='store_true')
    mode.add_argument('--zip',type=Path)
    parser.add_argument('--exe',type=Path)
    parser.add_argument('--lock',type=Path)
    parser.add_argument('--lock-sha')
    parser.add_argument('--xgp-input-sha')
    parser.add_argument('--preflight',action='store_true')
    opts=parser.parse_args()
    values=(opts.exe,opts.lock,opts.lock_sha,opts.xgp_input_sha)
    need(all(values) if opts.zip else not any(values) and not opts.preflight,'arguments')
    if opts.check:
        verify(preexisting())
        return 0
    if opts.prepare or opts.admissions or opts.zip:
        snap,artifacts,fmt=source_context()
        if opts.prepare:
            print('Prepared',t.write('manifest8.json',snap),len(snap['nodes']),'nodes',flush=True)
            return 0
        need(checked(HERE/'manifest8.json')==js(snap),'reproduced')
        if opts.admissions:
            need(not (HERE/'admissions8.json').exists(),'existing_admissions')
            import admit8b as admit8
            report=admit8.matrix(snap,sha(js(snap)))
            check(snap,report)
            print('Static checks',report['totals'],t.write('admissions8.json',report),flush=True)
            return 0
        verify(snap)
        return release(opts,snap,artifacts,fmt)
    if opts.verify:
        snap=preexisting()
        verify(snap)
        sys.path.insert(0,str(REG))
        import execution8
        return execution8.verify(AREA,snap)
    return 1
if __name__=='__main__':raise SystemExit(main())
