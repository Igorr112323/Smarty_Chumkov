"""Check one locked vessel/a1 aggregate publication. No product or data loader."""
import argparse
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
ROOT = WORK.parents[1]
PIN = '632c3a1fbeb2a5b08c4ec4c43dd97a80e0694373e9f9b25539d3c7ab07b80b16'
LIB = WORK/'integrity'/'audit65.py'
if hashlib.sha256(LIB.read_bytes()).hexdigest()!='78fc03d1332685844147188022ce2e07978d49dfd6762dbbf9b91510ebe61c7e':
    raise RuntimeError('Arithmetic library changed')
sys.path.insert(0,str(LIB.parent))
import audit65 as a
sys.path.pop(0)
need = a.require
need(Path(a.__file__).resolve()==LIB,'library.origin')
FIXED = ('rule53','rule53-vessel-1','rule53-vessel-2')
NAMES = FIXED+('rule53-vessel-before','rule53-vessel-nested')
LINKS = ('lock','start','menu','schedule','choice','complete')


def installation():
    need(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and
         sys.flags.dont_write_bytecode and HERE==Path.cwd() and
         HERE==Path('F:/Smarty_Chumkov_work/work/w65/deliveryaudit'),'environment')
    record = a.read(HERE/'registration.json')
    need(record.digest==PIN,'registration')
    base = a.parse(record.data)
    need(a.read(HERE/'plan.md').digest==base['plan'],'plan')
    for n in ('integrity/audit65.py','integrity/registration.json','assess65.py','rollup65.py'):
        need(a.read(WORK/n).digest==base['files'][n],'source')
    seal = a.read(HERE/'controller.json')
    checks = a.parse(seal.data)
    need(checks['registration']==PIN,'seal')
    for n in ('verify65.py','selfcheck65.py'):
        need(a.read(HERE/n).digest==checks['files'][n],'controller')
    return seal.digest


def read_sealed(pin,external):
    need(a.valid_hash(pin) and (external is None or a.valid_hash(external)),'pin')
    base = WORK/'vessel'
    run = base/'a1'
    output = ROOT/'outputs/wave65/vessel/a1'
    files = {'complete':a.read(run/'complete.json')}
    need(files['complete'].digest==pin,'external.complete')
    files['lock'] = a.read(base/'lock.json')
    need(external is None or files['lock'].digest==external,'external.lock')
    for key in ('start','menu','schedule','choice'):
        files[key]=a.read(run/(key+'.json'))
    for key in a.COLUMNS:
        files['csv/'+key]=a.read(output/key)
    return files


def equal(x,y):
    return a.canonical(x)==a.canonical(y)


def links(files,pin,external):
    need(files['complete'].digest==pin,'external.complete')
    need(external is None or files['lock'].digest==external,'external.lock')
    lock,start,menu,talk,choice,done = (a.parse(files[name].data) for name in LINKS)
    need(start['stage']==choice['name']==done['method']=='vessel' and start['tag']==done['label']=='a1','study')
    need(start['protocol_version']=='1.0.0' and start['schemes']==list(a.SCHEMES),'protocol')
    need(all(x is True for x in (start['use_train_only'],choice['no_T_used'],done['train_only'])),'scope')
    need(a.valid_hash(start['registration']) and start['registration']==done['registered'],'registered')
    need(a.valid_hash(start['script']) and start['script']==choice['script']==done['script'],'script')
    need(a.valid_hash(start['baseline']) and start['baseline']==choice['source']==done['source'],'source')
    need(done['start']==choice['begin']==talk['begin']==files['start'].digest,'start')
    need(start['menu']==talk['menu']==files['menu'].digest,'menu')
    need(choice['lock']==talk['lock']==files['lock'].digest,'lock')
    need(choice['order']==files['schedule'].digest,'schedule')
    need(done['selection']==files['choice'].digest,'choice')
    need(done['files']=={name:files['csv/'+name].digest for name in a.COLUMNS},'csv')
    stamps=[a.moment(x['utc']) for x in (start,talk,choice,done)]
    need(stamps==sorted(stamps),'chronology')
    need('rank' not in choice and 'files' not in choice and
         equal(choice['inspected'],[0,1,2]) and equal(choice['fixed'],2) and equal(talk['fixed'],2),'selection')
    need(set(done['methods'])==set(NAMES),'methods')
    need(set(done['checks'])==set(a.SCHEMES),'checks')
    population = a.GOLD[3]+a.GOLD[4]
    for info in done['checks'].values():
        need(all(a.nat(info[k]) for k in ('rows','logical_calls','unique_evaluations')) and
             info['rows']==population and info['logical_calls']==len(NAMES)*population and
             info['unique_evaluations']<=info['logical_calls'],'calls')
    return lock,start,menu['parameters'],talk,choice,done,len(stamps)-len(set(stamps))


def grid(lock,start,params,talk,choice):
    need(a.valid_hash(lock['core_choice']) and isinstance(lock['family'],str) and lock['family'],'core')
    need(type(params) is list and a.nat(start['options']) and len(params)==start['options'] and
         3<=len(params)<=23 and all(type(row) is list and len(row)>=3 and type(row[0]) is int
                                   and a.nat(row[1]) for row in params),'options')
    need(params[0][:2]==[-1,0] and equal(choice['params'],params[2]),'parameters')
    core = lock['core_fixed']
    ids = lock['core_nested']
    need(a.nat(core) and set(ids)==set(a.SCHEMES),'core.schedule')
    extra=[]
    for scheme in a.SCHEMES:
        values=ids[scheme]
        need(type(values) is list and len(values)==5 and all(map(a.nat,values)),'core.indices')
        for v in values:
            if v!=core and v not in extra:
                extra.append(v)
    n=len(extra)
    need(len(params)==3+2*n,'unique')
    before={core:1}
    after={core:2}
    for i,v in enumerate(extra):
        before[v]=3+n+i
        after[v]=3+i
    for v in [core,*extra]:
        old,new=params[before[v]],params[after[v]]
        need(old[:2]==[0,v] and new[:2]==[1,v] and equal(old[1:],new[1:]),'pair')
    for key,lookup in (('before',before),('nested',after)):
        expected={s:[lookup[v] for v in ids[s]] for s in a.SCHEMES}
        need(equal(talk[key],expected) and equal(choice[key],expected),'map.'+key)
    return n


def audit(files,pin,external,controller):
    lock,start,params,talk,choice,done,ties = links(files,pin,external)
    extras = grid(lock,start,params,talk,choice)
    methods = done['methods']
    observed,rows,fields = a.measure_group(files,'csv/',methods)
    count = len(NAMES)*len(a.SCOPES)*len(a.FOLDS)
    need(count==120 and rows==count*22 and fields==count*413,'dimensions')
    checks=0
    for scope in a.SCOPES:
        s=scope.split('.')[0]
        reference = observed[FIXED[0]][scope]
        for name in NAMES:
            for row,ref in zip(observed[name][scope],reference,strict=True):
                need(row.population()==ref.population(),'population')
        for tag,key in zip(NAMES[3:],('before','nested'),strict=True):
            for k,index in enumerate(talk[key][s]):
                if index<len(FIXED):
                    other=FIXED[index]
                    need(observed[tag][scope][k]==observed[other][scope][k] and
                         equal(methods[tag][scope]['details'][k],methods[other][scope]['details'][k]),
                         'reused.fold')
                    checks+=1
    masks={name:{scope:''.join('1' if x else '0' for x in observed[name][scope][-1].flags[:4])
                 for scope in a.SCOPES} for name in NAMES}
    return dict(schema='vessel-arithmetic-1',scope='vessel/a1',result='verified_aggregates',
                registration=PIN,controller=controller,external_lock=external is not None,
                chain={key:files[key].digest for key in LINKS},csv=done['files'],
                recorded_utc={key:item['utc'] for key,item in zip(('start','schedule','choice','complete'),
                                                                (start,talk,choice,done),strict=True)},
                simultaneous_stamps=ties,extra_cores=extras,menu_length=len(params),matching_reused_folds=checks,
                groups=count,rows=rows,fields=fields,threshold_rows=count*14,methods=len(NAMES),
                micro_bit_order=['D','D_with_one','D_with_IoU','M1_M6'],micro_bits=masks,
                external_core_verified=False,baseline_history_verified=False,contractual_acceptance=None)


def main():
    p=argparse.ArgumentParser(description='Check a completed vessel/a1 aggregate package.',allow_abbrev=False)
    p.add_argument('--complete',required=True)
    p.add_argument('--lock')
    args=p.parse_args()
    seal=installation()
    pin=args.complete.lower()
    external=args.lock.lower() if args.lock is not None else None
    files=read_sealed(pin,external)
    report=audit(files,pin,external,seal)
    emitted=a.canonical(report)
    name='vessel-a1-'+pin[:12]+('-pinned' if external is not None else '')+'.json'
    path=HERE/name
    need(path.resolve()==path and not path.is_symlink(),'output.path')
    if not path.exists():
        with path.open('xb') as out:
            need(out.write(emitted)==len(emitted),'output.write')
    need(a.read(path).data==emitted,'output.different')
    print(a.sha(emitted),name,sep='  ')


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print('vessel check blocked',str(exc) if isinstance(exc,a.Failure) else type(exc).__name__,file=sys.stderr)
        raise SystemExit(2)
