"""Numerical mock plugin only. No external data or formal scenarios."""
import sys,os,hashlib,json,re,ast,time,statistics
from pathlib import Path
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
assert sys.version.split()[0] in ('3.10.11','3.12.14')
base=Path.cwd().resolve()
assert base.parent.name in ('portable','standard') and base.name=='app'
linked=base.parent.parent.name=='P1'
sys.path.insert(0,str(base))

def block_network(event,args):
    if event.startswith('socket.') and event!='socket.__new__':raise AssertionError('No network')
sys.addaudithook(block_network)

def synthetic(k):
    def inventory(changed):
        return ''.join('На инвентаризации обнаружено %d ламп и %d шкафов. Комплект проверили в комнате %d. '%(
            360+i+(600 if changed else 0),20+i,50+i) for i in range(40))
    def repair(changed):
        return ''.join('Ремонт лифта занял %d часов. Бригада №%d заменила %d креплений и опломбировала датчик. '%(
            15+i,i+1,155+i+(350 if changed else 0)) for i in range(40))
    if k=='inventory':return inventory(True)[:973],inventory(False)[:997]
    if k=='repair':return repair(True)[:1013],repair(False)[:1019]
    if k=='citation':return inventory(False)[:973],inventory(False)[:997]
    raise AssertionError(k)
def fingerprint(a):return hashlib.sha256(a.encode('utf8')).hexdigest()
def start(case):
    from spanver.module import verify as parity
    a,d=synthetic(case)
    if case=='repair':assert (len(a),len(d))==(1013,1019)
    else:assert (len(a),len(d))==(973,997)
    assert 'spanver.product' not in sys.modules and 'spanver.plugin64' not in sys.modules
    t=time.perf_counter_ns()
    from spanver.product import verify
    first=verify(a,d,backend='compact')
    cold=time.perf_counter_ns()-t
    samples=[]
    def without_elapsed(v):
        m=v['meta'].copy()
        m.pop('elapsed_ms')
        return dict(v,meta=m)
    for j in range(5):
        t=time.perf_counter_ns()
        repeated=verify(a,d,backend='compact')
        samples.append(time.perf_counter_ns()-t)
        assert without_elapsed(repeated)==without_elapsed(first)
    assert 'spanver.entry63' not in sys.modules and ('spanver.plugin64' in sys.modules)!=linked
    assert first['meta']['path']=='plugin64' and first['meta']['method']=='MOCK-64'
    assert bool(first['spans'])==(case!='citation')
    assert first['meta']['tokens']==len(a.split())
    assert not any(x in sys.modules for x in ('torch','numpy','transformers','sklearn'))
    return dict(case=case,python=sys.version.split()[0],lengths=[len(a),len(d)],input_sha256=[fingerprint(a),fingerprint(d)],
       cold_ns=cold,samples_ns=samples,max_ns=max(samples),median_ns=statistics.median(samples),
       cold_pass=cold<=30_000_000,warm_pass=max(samples)<=30_000_000,method='MOCK-64',
       spans=len(first['spans']),tokens=first['meta']['tokens'],entry63_loaded=False)
def profile():
    import cProfile,pstats
    from spanver.module import verify as parity
    a,d=synthetic('repair')
    def first():
        from spanver.product import verify
        return verify(a,d,backend='compact')
    prof=cProfile.Profile()
    answer=prof.runcall(first)
    assert answer['spans'] and 'spanver.entry63' not in sys.modules
    rows=[]
    for (path,line,name),(cc,n,own,total,callers) in pstats.Stats(prof).stats.items():
        rows.append(dict(file=Path(path).name,line=line,call=name,n=n,self_s=own,cumulative_s=total))
    return dict(python=sys.version.split()[0],profile_only=True,source='synthetic repair',
                by_self=sorted(rows,key=lambda x:-x['self_s'])[:36],
                by_cumulative=sorted(rows,key=lambda x:-x['cumulative_s'])[:36])

def compare():
    from spanver.module import verify as parity
    from spanver import product
    assert product.NAME=='MOCK-64' and product.ROUTE_LIMITS==(4096,65536)
    cases=[
        ('🚌 Резерв — 203 стойки.','Фонд содержит 204 стойки и три ящика.'),
        ('Пункт 12: акт принят.\r\nСроки 🧾 85 дней.','## 3\r\nПункт 12: акт принят.\r\nСроки 🧾 89 дней.'),
        ('Вчера был дождь.','Вчера был дождь.'),
        ('▸ Сумма 25 800,00 ₽.','Ежемесячная сумма 20 800,00 ₽.'),
        ('X',' ## 1\nY'),
        ('Путь 𝟞𝟛 открыт ⑨.','Путь 𝟞𝟜 открыт.'),
        (' '.join('слово'+str(i%13) for i in range(255)),'Сведения 14.'),
        (' '.join('слово'+str(i%13) for i in range(256)),'Сведения 14.'),
        (' '.join('слово'+str(i%13) for i in range(257)),'Сведения 14.'),
        ('В цех принесли 846 деталей. ' * 70,'В цех принесли 846 деталей. ' * 75),
        ('Завод 7 получил 9 удостоверений.','Акт сверки от 7 сентября. ' * 2400),
        (('Узел 845 проверен. ' * 300)[:4096],('Отчёт 846 о плановом осмотре. ' * 2600)[:65536])
    ]
    assert len(cases[-1][0])==4096 and len(cases[-1][1])==65536
    short=[]
    for a,d in cases:
        output=product.verify(a,d)
        assert output['meta']['path']=='plugin64'
        short.append((a,d,output,list(product.iter_tokens(a,d))))
    assert 'spanver.entry63' not in sys.modules
    assert (('spanver.plugin64' in sys.modules) and ('spanver.digits64' in sys.modules))!=linked
    if linked:assert 'spanver.plugin64' not in sys.modules and 'spanver.digits64' not in sys.modules
    from spanver import entry63,plugin64,share_calibration,api
    assert not any(x in sys.modules for x in ('torch','numpy','transformers','sklearn'))
    current=product._resources()
    theta=current['theta']
    assert theta==json.loads((Path(__file__).resolve().parent/'demo/theta.json').read_bytes())
    class Local:
        backend='compact'
        head=product.HEAD_FILE
        weights=None
    def no_clock(z):
        q=dict(z,meta=z['meta'].copy())
        q['meta'].pop('elapsed_ms')
        return q
    def check_stats(meta,rows):
        assert meta['tokens']==len(rows)
        assert all(0<=r['risk']<=1 and len(r['features'])==5 for r in rows)
        totals=[0.0]*5
        risk=0.
        for row in rows:
            for j,x in enumerate(row['features']):totals[j]+=x
            risk+=row['risk']
        assert [round(t/len(rows),10) for t in totals]==meta['token_feature_means']
        assert round(risk/len(rows),10)==meta['mean_token_risk']
    def expect_error(fn):
        try:fn()
        except (ValueError,OverflowError):pass
        else:raise AssertionError('Expected rejection')
    total=0
    for a,d,z,rows in short:
        expected=list(entry63.tokens(a,d,theta))
        assert rows==expected
        total+=len(rows)
        check_stats(z['meta'],rows)
        assert [a[r['start']:r['end']+1] for r in rows]==a.split()
        intervals,events=plugin64.analyze64(d,a,current['model'])
        assert intervals==plugin64.infer64(d,a,current['model'])
        expected=entry63._render(a,intervals,events,[r['start'] for r in rows],[r['end'] for r in rows],[r['risk'] for r in rows])
        assert z['spans']==expected
        assert [(r['start'],r['end']) for r in z['spans']]==list(intervals)
        mixture,status=share_calibration.estimate(a,d)
        assert z['ai_share']==mixture and all(z['meta'][k]==v for k,v in status.items())
        assert no_clock(api.Handler.payload(Local(),a,d))==no_clock(z)
    synthetic_cfg={k:v for k,v in current.items() if not k.startswith('_')}
    fold=dict(synthetic_cfg,name='FOLD-MOCK',theta=[0.55,0.6,-0.25,0.18,0.7,0.12,0.15,0.33,0.7,0.9])
    original=product._resources
    def forbidden():raise AssertionError('Expired resources used by fold')
    product._resources=forbidden
    try:
        for a,d,z,rows in short:
            result=product.verify_fold(a,d,fold)
            assert result['ai_share']==round(share_calibration.copy_novelty(a,d),4)
            assert not result['meta']['ai_share_calibrated'] and result['meta']['method']==fold['name']
            check_stats(result['meta'],list(entry63.tokens(a,d,fold['theta'])))
    finally:product._resources=original
    longcases=[
        (('Труба соответствует проекту 85. '*150)[:4097],'Отчёт об испытаниях трубы 88.'),
        ('Серия 91 принята. ',('Серия 90 отклонена. ' * 3500)[:65537]),
        (('Погрузка в пятницу. '*270)[:4097],('Погрузка в пятницу. '*3500)[:65537])]
    assert (len(longcases[0][0]),len(longcases[1][1]))==(4097,65537)
    longtokens=0
    for a,d in longcases:
        z=product.verify(a,d)
        rows=list(product.iter_tokens(a,d))
        assert rows==list(entry63.tokens(a,d,theta))
        longtokens+=len(rows)
        for cfg,response in ((current,z),(fold,product.verify_fold(a,d,fold))):
            vals,stats=entry63.analyze(a,d,dict(product.LONG,weights={'theta':cfg['theta']}))
            assert response['spans']==vals and response['meta']['method']==cfg['name']
            assert response['meta']['path']=='E2-'+stats['path']
            assert response['meta']['detector']=='Q-18651'
            check_stats(response['meta'],list(entry63.tokens(a,d,cfg['theta'])))
            for k in ('tokens','mean_token_risk','token_feature_means'):assert response['meta'][k]==stats[k]
    invalid=[('', 'x'),('x',' \n'), ('a\0','b'),('a','\udcff'), ('a'*2_000_001,'b')]
    for a,d in invalid:expect_error(lambda:product.verify(a,d))
    bad=[((-1,0),),((0,3),),((1,0),),((0,0),(0,1)),((1,1),(0,0)),((True,1),)]
    for seq in bad:expect_error(lambda:product._describe('абв',seq,(),[],[],[]))
    for cfg in [dict(fold,schema='invalid'),dict(fold,theta=[0]*9),dict(fold,theta=[float('nan')]*10),dict(fold,long={})]:
        expect_error(lambda:product.verify_fold('123','456',cfg))
    expect_error(lambda:product.decode(b'corrupt'))
    expect_error(lambda:product._verified(product._MODEL,'0'*64))
    if linked:plugin64=product._linked_plugin64()
    original=plugin64.analyze64
    del plugin64.analyze64
    try:
        simple=product.verify('Ремонт 78 окон','Ремонт 79 окон')
        assert [(x['start'],x['end'],x['type']) for x in simple['spans']]==[(7,8,'number')]
    finally:plugin64.analyze64=original
    # Check all exposed rows against independent, unoptimized ground63, including both thetas.
    import importlib.util
    ground=Path('F:/Smarty_Chumkov_work/work/w63/code/ground63.py')
    assert hashlib.sha256(ground.read_bytes()).hexdigest()=='d035d44b73f68cda396a6e5e8ea58d50dd757465440c404a6cb432e852da4282'
    spec=importlib.util.spec_from_file_location('reference_ground',ground)
    g=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    def reference(a,d,t):
        expected=[]
        for block in g.prepare(a,d):
            for (l,r),vec in zip(block['coords'],g.channels(block['lm'],t),strict=True):
                expected.append((l,r,vec,entry63.token_risk(vec)))
        return tuple(expected)
    n_ground=0
    diff=0
    audit=[]
    for a,d in cases+longcases:
        ref_f=reference(a,d,fold['theta'])
        ref_full=reference(a,d,current['theta'])
        assert ref_f==product.token_rows64(a,d,theta=fold['theta'])
        assert ref_full==product.token_rows64(a,d,theta=current['theta'])
        diff+=(ref_f!=ref_full)
        n_ground+=len(ref_f)+len(ref_full)
        audit.extend([no_clock(product.verify(a,d)),product.verify_fold(a,d,fold),ref_f,ref_full])
    assert diff>=10
    group=fingerprint(json.dumps(audit,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))
    # Every ordinary call should build one, and only one, stream for this request.
    calls=[]
    original=product._stream
    def traced(*args):
        calls.append(tuple(args[2]))
        return original(*args)
    product._stream=traced
    try:
        for next_cfg in (current,fold,fold,current):
            if next_cfg is current:product.verify(*cases[0])
            else:product.verify_fold(*cases[0],next_cfg)
            assert product._request64.get() is None
        assert calls==[tuple(t['theta']) for t in (current,fold,fold,current)]
    finally:product._stream=original
    bad_model=dict(fold,model={})
    try:product.verify_fold(*cases[0],bad_model)
    except KeyError:pass
    else:raise AssertionError('Expected missing field')
    assert product._request64.get() is None
    assert product.token_rows64(*cases[0])==reference(*cases[0],current['theta'])
    assert not any(x in sys.modules for x in ('numpy','scipy','torch','transformers'))
    return dict(aggregate=group,ground_tokens=n_ground,ground_signals=n_ground*5,changed=diff,request_cleanup=True,
                compiled=bool(list(base.rglob('*.pyc'))),linked=linked,one_stream_calls=len(calls),
                python=sys.version.split()[0],short=len(short),compared_tokens=total,checked_feature_values=total*5,
                checked_api=len(short),checked_fold=len(short)+len(longcases),long=len(longcases),long_tokens=longtokens,
                invalid=len(invalid)+len(bad)+4+2,no_events=True,short_excludes_entry63=True,short_excludes_ml=True,
                cli_expected=no_clock(short[0][2]),cli_inputs=cases[0])

def main():
    if sys.argv[1]=='timer':value=start(sys.argv[2])
    elif sys.argv[1]=='profile':value=profile()
    elif sys.argv[1]=='compare':value=compare()
    else:raise ValueError(sys.argv[1])
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False))
if __name__=='__main__':main()
