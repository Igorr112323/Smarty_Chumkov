"""Resource and exactness smoke tests on invented two-million-codepoint pairs."""
import sys,os,hashlib,json,datetime,subprocess,time,traceback
from pathlib import Path
HOME=Path(__file__).resolve().parent
OUT=HOME/'technical-14-long'
TESTS=('solid_literal','solid_difference','distributed')
N=2_000_000
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8'))
def deny(event,args):
    if event.startswith('socket.') and event!='socket.__new__':raise AssertionError('No network')
def synthetic(k):
    if k=='solid_literal':
        return 'я'*N,'я'*N
    if k=='solid_difference':
        return 'я'*(N-1)+'ж','я'*N
    if k=='distributed':
        def story(count):
            word=('На вымышленной исследовательской площадке «Ромашковое кольцо» мастер 🚜 проверил '
                  +count+' переносных измерителей давления и пересчитал герметичные контейнеры по заявке №44.\n'
                  'Учебная лаборатория с обозначением \U0001e030 завершила пробную инвентаризацию. ')
            return (word*(N//len(word)+1))[:N]
        return story('43'),story('49')
    raise KeyError(k)
def probe(mode,case):
    sys.addaudithook(deny)
    assert Path.cwd()==HOME/'merged-artifacts/XI-130'/mode/'standard/app'
    sys.path.insert(0,str(Path.cwd()))
    assert sys.version.split()[0]=='3.10.11'
    a,d=synthetic(case)
    assert len(a)==len(d)==N and (a==d)==(case=='solid_literal')
    total=len(a.split())
    assert (total==1)==case.startswith('solid')
    if case=='distributed':assert '\U0001e030' in a and '🚜' in d
    from spanver.module import verify as alias
    start=time.perf_counter_ns()
    from spanver import product
    data=product.verify(a,d)
    product_ns=time.perf_counter_ns()-start
    if mode=='O2':assert 'spanver.entry63' not in sys.modules and product._entry64.cache_info().currsize==1
    from spanver import entry63,share_calibration
    cfg=product._resources()
    assert cfg['name']=='TECH-XI-130'
    long={'name':'Q-18651','stage':'Q','schema':'compact63.1','recipe':[1,3,3,.7,.25,3]}
    assert product.LONG==long
    start=time.perf_counter_ns()
    expected,stats=entry63.analyze(a,d,dict(long,weights={'theta':cfg['theta']}))
    share,meta=share_calibration.estimate(a,d)
    reference_ns=time.perf_counter_ns()-start
    assert data['spans']==expected and data['ai_share']==share
    attrs=data['meta']
    assert attrs['doc_len']==attrs['answer_len']==N and attrs['tokens']==total and attrs['n_spans']==len(expected)
    assert attrs['path']=='E2-'+stats['path']==('E2-literal' if a==d else 'E2-stream')
    assert attrs['method']==cfg['name'] and attrs['detector']=='Q-18651'
    assert all(attrs[k]==v for k,v in meta.items()) and attrs['ai_share_validation_accepted']
    assert all(attrs[k]==v for k,v in stats.items() if k not in ('path','method'))
    assert attrs['backend']=='compact' and attrs['offsets']=='unicode-zero-based-inclusive'
    assert data['answer_risk']==round(max((float(r['risk']) for r in expected),default=0.),4)
    assert attrs['reliability']==round(1.-data['answer_risk'],6)
    assert attrs['ai_share_definition']=='noncopy_sentence_fraction' and not attrs['ai_authorship_verified']
    prev=-1
    for rec in expected:
        assert prev<rec['start']<=rec['end']<N
        prev=rec['end']
    rejects=0
    for x,y,error in ((a+'я',d,OverflowError),(a,d+'ж',OverflowError),('Я\0',d,ValueError),(a,'Ю\0',ValueError)):
        try:product.verify(x,y)
        except error:rejects+=1
        else:raise AssertionError('Invalid input accepted')
    assert rejects==4
    attrs.pop('elapsed_ms')
    return dict(case=case,mode=mode,python=sys.version.split()[0],path=attrs['path'],tokens=total,spans=len(expected),
        lengths=[len(a),len(d)],bytes_utf8=[len(a.encode()),len(d.encode())],input_sha=[sha(a.encode()),sha(d.encode())],
        full_hash=digest(data),spans_hash=digest(expected),reference_hash=digest((expected,stats,share,meta)),
        equal_output=True,share=share,invalid_rejected=rejects,product_ns=product_ns,reference_ns=reference_ns)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    if not __debug__:raise RuntimeError('Assertions required')
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
    if len(sys.argv)>1:
        assert len(sys.argv)==3 and sys.argv[1] in ('O1','O2') and sys.argv[2] in TESTS
        print(json.dumps(probe(*sys.argv[1:]),sort_keys=True))
        return 0
    sys.path.insert(0,str(HOME))
    from budget128 import task_limits,local_env
    from bundle64 import write,receipt,read,shafile,CP310,PACKED
    import merged64
    cap=task_limits()
    merged64.require()
    done=json.loads(read(HOME/'technical-14-merged/complete.json'))
    assert not OUT.exists() and not done['errors'] and sum(done['checked'].values())==5
    mode='O2'
    root=HOME/'merged-artifacts/XI-130'/mode/'standard'
    rec=json.loads(read(root/'receipt.json'))
    assert rec['zip']==shafile(root/PACKED)=='d9a4b7a96df439517ef0c410ecb313dae8b420c202b32248ccd54e4a4ea05bc4'
    assert rec['merged_plan']==merged64.PLAN
    base=root/'app'
    for line in read(base/'SHA256SUMS.txt').decode('ascii').splitlines():
        h,n=line.split('  ',1)
        assert h==shafile(base/n)
    write(OUT/'registration.json',receipt(dict(utc=now(),plan=merged64.PLAN,program=shafile(Path(__file__)),
        source=rec['zip'],technical_only=True,job=cap(),cases=TESTS,timeout_s=600)))
    report={}
    for k in TESTS:
        try:
            t=time.perf_counter_ns()
            p=subprocess.run([str(CP310),'-I','-B','-S','-X','utf8',str(Path(__file__).resolve()),mode,k],
                cwd=base,env=local_env(),timeout=600,capture_output=True)
            wall=time.perf_counter_ns()-t
            assert p.returncode==0,(p.returncode,p.stderr.decode('utf8','replace')[-1200:])
            data=json.loads(p.stdout)
            assert data['case']==k and data['mode']==mode and data['equal_output']
            row=dict(utc=now(),case=k,success=True,wall_ns=wall,job=cap(),data=data)
        except Exception:row=dict(utc=now(),case=k,success=False,job=cap(),error=traceback.format_exc())
        report[k]=row
        write(OUT/(k+'.json'),receipt(row))
        print(k,row['success'],row.get('wall_ns'),row.get('data',{}).get('tokens'),cap(),row.get('error','')[-300:],flush=True)
    status=dict(utc=now(),technical_only=True,qualifies=False,result=report,
        passed=sum(r['success'] for r in report.values()),total=len(TESTS),job=cap())
    write(OUT/'complete.json',receipt(status))
    return 0 if status['passed']==len(TESTS) else 3
if __name__=='__main__':raise SystemExit(main())
