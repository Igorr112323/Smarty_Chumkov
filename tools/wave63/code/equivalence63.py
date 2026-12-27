"""Deterministic equivalence across complete requests, exact token values and all open folds."""
from engine63 import *
from compat63 import catalog
from delivery63 import verification,FIRSTBATCH
from collections import defaultdict
import base64,zlib,random,hotworker63,concurrent.futures as cf
ARM=CODE/'eqworker63.py'
VERSIONS=('3.10.11','3.12.14')
PROOF=RUN/'engineering/checked-parity'
def artificial():
    from random import Random
    rng=Random(6319)
    tree=ast.parse((CODE/'technical63.py').read_text('utf8'))
    f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='pairs')
    ns={}
    exec(compile(ast.Module(body=[f],type_ignores=[]),'<portable>', 'exec'),ns)
    rows=ns['pairs']()
    for i in range(80):
        palette=['31.05.2020','№','7,8','2-й','2.2. «Пункт!»','Состав','мае','декабрь','авг','млн','миллиметров','~','оно',
                 'не','1\u202f235,1','⌚','\\','[2]','?…','г.','тыс.','СПб','м','²','0','из-за','١٢','Ⅳ','Я.',"да!»']",'-2','−45','!','без']
        def draw(n):
            return ''.join(rng.choice(palette)+rng.choice((' ','   ','\t','\n','\r\n','\r','\u202f','\x1c')) for _ in range(n))
        a=draw(1+rng.randrange(100));d=draw(2+rng.randrange(113))
        if i%9==0:d='## 45\n'+a.rstrip()
        rows.append((a,d))
    for n in (1,2,94,95,96,97,254,255,256,257,511,512,513):
        a=' '.join((str(i)+'а') if i%4 else 'май.' for i in range(n))
        rows.append((a,'## 19\nВводная строка. '+a+' Продолжение.'))
        rows.append((a,'Исходные данные. '+a.replace('а','у')))
    rows.extend([(x,x+' тестовое сообщение') for x in ('Ш','     ! '.strip(),'а'*3478,'}\n\nПример', '1000\tрублей')])
    rows.extend([(a,d) for _,a,d in hotworker63.series()])
    rows.extend([('Приказ отменён.','## 20\n'),('Счёт оформлен.','## 3\n## 22\n## 3\r\n')])
    return rows
def run_worker(folder,payload,exe):
    p=subprocess.run([exe,'-I','-B','-S','-X','utf8',str(ARM)],cwd=folder,env=env_clean(),input=payload,
       capture_output=True,timeout=6000)
    if p.returncode:
        err=p.stderr.decode('utf8','replace').splitlines()
        frames=[l.strip() for l in err if l.strip().startswith('File ')]
        raise RuntimeError((folder.name,err[-1].split(':')[0] if err else p.returncode,frames[-5:]))
    return json.loads(zlib.decompress(p.stdout))
def compare(it,version,kind,phases,py,payload):
    h=hashlib.sha256(payload).hexdigest()
    seal=proof(it,version)
    output=PROOF/it['name']/kind/(version+'-'+py+'.json')
    core=dict(archive=seal['sha256'],name=it['name'],source=sha(ARM),plan=XR,kind=kind,version=version,python=py,
              driver=sha(Path(__file__)),data=h)
    if output.exists():return registered(output,core)
    folder=location(it,version)[1]
    res=run_worker(folder,payload,os.environ['PY10'] if py==VERSIONS[0] else sys.executable)
    assert res['python']==py and set(res['results'])==set(phases)
    audit=res['results']
    controls={}
    for key,row in audit.items():
        pts=row.pop('spans_for_fold')
        if key!='full':
            assert jbytes(pts)==jbytes(phases[key])
            controls[key]=dict(open_coordinates=digest(pts),matches=True)
        else:assert len(pts)==0
    proofrow=lock(output,dict(core,utc=now(),data_checks=controls,arms=audit))
    print('checked',it['name'],kind,version,py,sum(x['calls'] for x in audit.values()),
                   sum(x['tokens'] for x in audit.values()),round(sum(x['ns'] for x in audit.values())/1e9,4),now(),flush=True)
    return proofrow
def input_sets(it,kind,g=None,splits=None):
    tests={}
    rows=artificial() if kind=='generated' else run_rows(g)
    jobs={'full':('',list(range(len(rows))))}
    tests['full']=None
    if kind=='train':
        s=it['stage']
        if s in FIRSTBATCH:from ship63 import model_for
        elif s=='N':from extra63 import resource as model_for
        elif s=='S':from relink63 import resource as model_for
        else:from late63 import resource as model_for
        from compiler63 import spec
        earlier=unpack(RUN/s/'coords.z')
        ref=read(verification(s)/'3.10.11.json')['export_runs']
        pins=next(x['model_hashes'] for x in ref if x['precompiled']==it['precompiled'])
        ix=str(it['index'])
        for scheme,ids in splits.items():
            for k in range(5):
                key=scheme+str(k)
                _,c,t=role(ids,k)
                cfg,blob=model_for(spec(s,it['index']),key)
                assert hashlib.sha256(blob).hexdigest()==pins[key][ix]
                assert cfg['name']==it['name']
                for phase,indices in [('C',c),('T',t)]:
                    jobs[key+phase]=[base64.b64encode(blob).decode('ascii'),indices]
                    tests[key+phase]=[earlier[scheme+'.'+phase][ix][i] for i in indices]
    payload=zlib.compress(jbytes(dict(jobs=jobs,texts=rows,name=it['name'])),1)
    return payload,tests
def check(it,versions,kind,sets):
    inputs,phases=sets
    results=defaultdict(dict)
    assert versions[0]=='base' and plan('runtime')==XR
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        pending={pool.submit(compare,it,v,kind,phases,py,inputs):(v,py) for py in VERSIONS for v in versions}
        for job in cf.as_completed(pending):
            v,py=pending[job];results[py][v]=job.result()
    def without_timers(raw):return {k:{f:q for f,q in r.items() if f!='ns'} for k,r in raw['arms'].items()}
    d={}
    for version in versions:
        for py in VERSIONS:
            prev=results[py]['base']
            current=results[py][version]
            same=without_timers(prev)==without_timers(current) and prev['data_checks']==current['data_checks']
            if kind=='train':
                assert sum(x['calls'] for x in current['arms'].values())==5*551
                assert sum(x['tokens'] for x in current['arms'].values())==5*20836
                assert len(current['data_checks'])==20
            d[py+'-'+version]=dict(identical=same,archive=current['archive'],fields=digest(without_timers(current)),
                        receipt=sha(PROOF/it['name']/kind/(version+'-'+py+'.json')))
    verdict=lock(PROOF/it['name']/kind/('agreement-'+versions[-1]+'.json'),
              dict(utc=now(),versions=versions,procedure=sha(Path(__file__)),program=sha(ARM),
                 sizes={k:(sum(x['calls'] for x in rs['arms'].values()),sum(x['tokens'] for x in rs['arms'].values())) for k,rs in results[VERSIONS[0]].items()},
                 checks=d,same=all(v['identical'] for v in d.values())))
    print('equal fields',it['name'],kind,verdict['same'],flush=True)
    return verdict
def development(patch='E1',stages=TRIALS):
    for s in stages:
        it=catalog(s)[0]
        check(it,['base',patch],'generated',input_sets(it,'generated'))
def selected_train(versions):
    from continuity63 import source
    it=selected()[0]
    g,v,t,splits,groups,receipt=source()
    test=check(it,versions,'generated',input_sets(it,'generated'))
    return test,check(it,versions,'train',input_sets(it,'train',g,splits))
if __name__=='__main__':
    if sys.argv[1:2]==['--selected']:selected_train(['base']+(sys.argv[2:] or ['E1']))
    else:development(*(sys.argv[1:] if sys.argv[1:] else []))
