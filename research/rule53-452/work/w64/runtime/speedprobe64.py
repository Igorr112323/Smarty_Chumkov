"""Numerical mock plugin only. No external data or formal scenarios."""
import sys,os,hashlib,json,re,ast,time,statistics
from pathlib import Path
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
assert sys.version.split()[0] in ('3.10.11','3.12.14')
base=Path.cwd().resolve()
assert base.parent.name in ('standard','portable') and base.name=='app'
mode=base.parent.parent.name
if mode=='U1':mode='V0'
assert mode in ('V0','V1','V2','V3')
linked=True
family=base.parent.parent.parent.name
assert family in ('XB-R','XB-G','XB-E','XB-REG','XC','XS')
method='TECH-'+family
need_e2=family=='XS'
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
    cpu_start=time.process_time_ns()
    t=time.perf_counter_ns()
    from spanver.product import verify
    first=verify(a,d,backend='compact')
    cold=time.perf_counter_ns()-t
    cpu_cold=time.process_time_ns()-cpu_start
    samples=[]
    cpu_samples=[]
    def without_elapsed(v):
        m=v['meta'].copy()
        m.pop('elapsed_ms')
        return dict(v,meta=m)
    for j in range(5):
        cpu_now=time.process_time_ns()
        t=time.perf_counter_ns()
        repeated=verify(a,d,backend='compact')
        samples.append(time.perf_counter_ns()-t)
        cpu_samples.append(time.process_time_ns()-cpu_now)
        assert without_elapsed(repeated)==without_elapsed(first)
    assert ('spanver.entry63' in sys.modules)==need_e2 and ('spanver.plugin64' in sys.modules)!=linked
    assert first['meta']['path']=='plugin64' and first['meta']['method']==method
    assert first['meta']['answer_len']==len(a) and first['meta']['doc_len']==len(d)
    assert first['meta']['tokens']==len(a.split())
    assert not any(x in sys.modules for x in ('torch','numpy','transformers','sklearn'))
    return dict(case=case,mode=mode,python=sys.version.split()[0],answer_hash=fingerprint(json.dumps(without_elapsed(first),sort_keys=True)),lengths=[len(a),len(d)],input_sha256=[fingerprint(a),fingerprint(d)],
       cold_ns=cold,samples_ns=samples,cpu_cold_ns=cpu_cold,cpu_samples_ns=cpu_samples,max_ns=max(samples),median_ns=statistics.median(samples),
       cold_pass=cold<=30_000_000,warm_pass=max(samples)<=30_000_000,method=method,
       spans=len(first['spans']),tokens=first['meta']['tokens'],entry63_loaded=need_e2)
def profile():
    import cProfile,pstats
    from spanver.module import verify as parity
    a,d=synthetic('repair')
    def first():
        from spanver.product import verify
        return verify(a,d,backend='compact')
    prof=cProfile.Profile()
    answer=prof.runcall(first)
    assert ('spanver.entry63' in sys.modules)==need_e2 and answer['meta']['method']==method
    rows=[]
    for (path,line,name),(cc,n,own,total,callers) in pstats.Stats(prof).stats.items():
        rows.append(dict(file=Path(path).name,line=line,call=name,n=n,self_s=own,cumulative_s=total))
    return dict(python=sys.version.split()[0],profile_only=True,source='synthetic repair',
                by_self=sorted(rows,key=lambda x:-x['self_s'])[:36],
                by_cumulative=sorted(rows,key=lambda x:-x['cumulative_s'])[:36])



def digest(value):
    return fingerprint(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))


def force_plain(e):
    assert mode in ('V2','V3')
    e._bind=e._build(('deliberately incompatible',))
    assert e._bind.__name__=='<lambda>'
    keys=[k for k in vars(e) if k.startswith('_assemble_')]
    assert len(keys)==10
    for name in keys:
        setattr(e,'_lib_'+name[len('_assemble_'):],getattr(e,name)())
    e.base=e._lib_ground

def check_emitted(e,plugin,actual,models,cases,fallback):
    import importlib.util
    source=Path('F:/Smarty_Chumkov_work/outputs/wave63/source/compact/spanver/entry63.py')
    raw=source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='df8664e0a535644f78a84ef103f3b9bc32e7fbe43d77676cd0d84d50a1159f10'
    spec=importlib.util.spec_from_file_location('_reference_e2',source)
    original=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    assert e._bind.__name__==('<lambda>' if fallback or mode in ('V0','V1') and sys.version_info[:3]!=(3,10,11) else 'linked')
    expression_count=0
    for i,(flags,parts) in enumerate(original.CONSTANTS):
        pattern=parts[0]
        expected=re.compile(pattern,flags)
        got=e._bind(i,pattern,flags)
        assert (got.pattern,got.flags,got.groups,got.groupindex)==(
               expected.pattern,expected.flags,expected.groups,expected.groupindex)
        for answer,doc in cases[3:9]:
            text=answer+'\n'+doc
            assert expected.findall(text)==got.findall(text)
            assert [m.span() for m in expected.finditer(text)]==[m.span() for m in got.finditer(text)]
            assert expected.sub('_',text)==got.sub('_',text)
        expression_count+=1
    extra=[
      ('Лифт проверили 15 мая 2022 года.','Лифт проверили 17 мая 2022 года.'),
      ('Ремонт длился 6 часов.','Ремонт длился 360 минут.'),
      ('Ремонт длился 360 минут.','Ремонт длился 6 часов.'),
      ('Игорь не подписал документ.','Игорь подписал документ.'),
      ('Михаил подписал письмо.','Олег подписал письмо.'),
      ('Со склада вывезли 25 ламп.','Со склада вывезли 35 ламп.'),
      ('Со склада вывезли 25 ламп.','Со склада вывезли 25 ламп.'),
      ('Путь в 2 км.','Путь в 2000 м.'),
      ('Деталь №32 принята.\nПриёмку провела Елена.','Приёмку провела Елена. Деталь №42 принята.'),
      (' '.join('узел'+str(i%13) for i in range(268)),'Ремонтировали узел15.')
    ]
    signals={'keep':0,'add':0,'clear':0}
    different=0
    full=0
    out=0
    for a,d in extra:
        op=plugin.sem64.inspect_features64(original._lib_ground._HDR.sub('\n',d),a)[0]
        signals[op[0]]=signals.get(op[0],0)+1
        if plugin.xs64.prepare64(d,a)[0] is None:different+=1
        for model in models:
            truth=plugin.infer64(d,a,model)
            assert truth==actual.infer64(d,a,model)
            if mode=='V3':
                pred,events,vectors=actual.infer_channels64(d,a,model)
                assert pred==truth and events==()
                target=tuple(row['features'] for row in original.tokens(a,d,model['theta']))
                assert target==tuple(vectors)
            out+=1
    for a,d in cases+extra:
        for model in models:
            config=dict(name='Q-18651',recipe=[1,3,3,0.7,0.25,3],stage='Q',weights={'theta':model['theta']})
            assert digest(original.analyze(a,d,config))==digest(e.analyze(a,d,config))
            full+=1
    return dict(original_calls=full,expressions=expression_count,branches=signals,multiblock=different,
        extra_xs_calls=out,fallback=fallback)

def compare():
    fallback='fallback' in sys.argv[2:]
    if fallback:
        from spanver import entry63
        force_plain(entry63)
    from spanver.module import verify as parity
    from spanver import product
    assert product.NAME==method and product.ROUTE_LIMITS==(4096,65536)
    cases=[synthetic(k) for k in ['inventory','repair','citation']]+[
      ('На складе 🚚 отгрузили 153 рулона.','На складе 🚚 отгрузили 135 рулонов.'),
      ('Приезд назначили на 24.03.2017.','Курьеры выехали 25.03.2017.'),
      ('Анастасия вернула рукопись Максиму.','Рукопись Максиму вернула Светлана.'),
      ('Отчёт готов.\r\nВыполнена корректура.',' ## 1\nОтчёт готов.\r\nКорректуре предшествовала вёрстка.'),
      ('Путь 𝟞𝟛 открыт ⑨.','Путь 𝟞𝟜 открыт.'),
      ('Сводка за понедельник.','Сводка за понедельник.'),
      ('Пломба','Пломбы не предусмотрены.'),
      ('Коробку опечатали.','## 2\nПакет осмотрен.'),
      ('План не содержит упоминания об обрыве.','Связь установлена через обходную линию.'),
      (('Узел 845 проверен. '*300)[:4096],('Отчёт 846 о плановом осмотре. '*2600)[:65536])]
    assert (len(cases[-1][0]),len(cases[-1][1]))==(4096,65536)
    longcases=[
       (('Труба соответствует проекту 85. '*150)[:4097],'Отчёт об испытаниях трубы 88.'),
       ('Серия 91 принята. ',('Серия 90 отклонена. '*3500)[:65537]),
       (('Погрузка в пятницу. '*270)[:4097],('Погрузка в пятницу. '*3500)[:65537])]
    assert len(longcases[0][0])==4097 and len(longcases[1][1])==65537
    def cleared(z):
        m=dict(z['meta'])
        m.pop('elapsed_ms')
        return dict(z,meta=m)
    first=[cleared(product.verify(a,d)) for a,d in cases]
    assert ('spanver.entry63' in sys.modules)==need_e2
    assert ('spanver.plugin64' in sys.modules)!=linked
    if linked:linked_plugin=product._linked_plugin64()
    from spanver import plugin64,entry63,share_calibration,api
    actual=linked_plugin if linked else plugin64
    if need_e2:
        assert actual.xs64._q is entry63
        assert actual.xs64.BASE is entry63._lib_ground
        assert actual.xs64.inspect_features64 is actual.sem64.inspect_features64
    assert not any(x in sys.modules for x in ('numpy','torch','transformers','scipy'))
    class Local:
        backend='compact'
        head=product.HEAD_FILE
        weights=None
    current=product._resources()
    assert current['model']['theta']==current['theta']
    folded=[-0.3,0.2,-0.15,0.1,-0.1,0.3,0.2,0.7,-0.4,0.4]
    fold={k:v for k,v in current.items() if not k.startswith('_')}
    fold.update(theta=folded,name='TECH-FOLD',model=dict(current['model'],theta=folded))
    assert current['theta']!=fold['theta']
    model_file=product._MODEL.read_bytes()
    decoded=product.decode(model_file)
    assert decoded=={key:value for key,value in current.items() if not key.startswith('_')}
    assert list(decoded['model'])==list(current['model'])
    old=json.dumps(decoded,separators=(',',':'),allow_nan=False).encode('utf8')
    import zlib
    assert product.decode(zlib.compress(old))==decoded
    assert product._request64.get() is None
    assert isinstance(product.verify(*cases[3],backend='lexical')['spans'],list)
    assert not any(x in sys.modules for x in ('numpy','torch','transformers','scipy'))
    import importlib.util
    ground=Path('F:/Smarty_Chumkov_work/work/w63/code/ground63.py')
    assert hashlib.sha256(ground.read_bytes()).hexdigest()=='d035d44b73f68cda396a6e5e8ea58d50dd757465440c404a6cb432e852da4282'
    spec=importlib.util.spec_from_file_location('reference_ground',ground)
    g=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    evidence=[]
    tokens=total_spans=events=0
    for index,(a,d) in enumerate(cases+longcases):
        full=first[index] if index<len(cases) else cleared(product.verify(a,d))
        assert full==cleared(api.Handler.payload(Local(),a,d))
        mix,record=share_calibration.estimate(a,d)
        assert full['ai_share']==mix and all(full['meta'][k]==v for k,v in record.items())
        original=product._resources
        def banned():raise AssertionError('Full model accessed on a fold')
        product._resources=banned
        try:
            sample=product.verify_fold(a,d,fold)
        finally:product._resources=original
        assert sample['ai_share']==round(share_calibration.copy_novelty(a,d),4)
        assert not sample['meta']['ai_share_calibrated']
        blocks=list(g.prepare(a,d))
        for cfg,actual_result in [(current,full),(fold,sample)]:
            target=[]
            for block in blocks:
                numbers=g.channels(block['lm'],cfg['theta'])
                for (l,r),v in zip(block['coords'],numbers,strict=True):
                    target.append((l,r,v,entry63.token_risk(v)))
            tokens+=len(target)
            assert tuple(target)==product.token_rows64(a,d,cfg['theta'])
            if cfg is current:
                assert tuple(target)==tuple((row['start'],row['end'],row['features'],row['risk']) for row in product.iter_tokens(a,d))
            totals=[0.0]*5
            risk=0.
            for _,_,v,score in target:
                risk+=score
                for j,x in enumerate(v):totals[j]+=x
            stats=actual_result['meta']
            assert stats['method']==cfg['name'] and stats['tokens']==len(target)
            assert stats['token_feature_means']==[round(v/len(target),10) for v in totals]
            assert stats['mean_token_risk']==round(risk/len(target),10)
            if index<len(cases):
                assert stats['path']=='plugin64'
                model=cfg['model']
                spans=plugin64.infer64(d,a,model)
                assert spans==actual.infer64(d,a,model)
                if family=='XC':
                    selected,anno,vectors=actual.infer_channels64(d,a,model)
                    assert selected==spans and anno==()
                    assert tuple(row[2] for row in target)==tuple(vectors)
                if family.startswith('XB-'):
                    assert actual.xb64.infer_rows64(d,a,model,target)==spans
                    assert list(model['g'])==list(model['l'])
                    assert set(model['g'])==set(model['recipe'][0])
                if family=='XS':
                    assert actual.sem64.inspect_features64(d,a)==plugin64.sem64.inspect_features64(d,a)
                expected=entry63._render(a,spans,(),[v[0] for v in target],[v[1] for v in target],[v[-1] for v in target])
                assert actual_result['spans']==expected
                assert product._request64.get() is None
            else:
                expected,attrs=entry63.analyze(a,d,dict(product.LONG,weights={'theta':cfg['theta']}))
                assert actual_result['spans']==expected and stats['path']=='E2-'+attrs['path']
                assert stats['detector']=='Q-18651'
            total_spans+=len(expected)
            evidence.append((actual_result,target))
    calls=[]
    original_stream=product._stream
    def track(answer,doc,theta):
        calls.append((len(answer),len(doc)))
        return original_stream(answer,doc,theta)
    product._stream=track
    try:assert first[0]==cleared(product.verify(*cases[0]))
    finally:product._stream=original_stream
    assert len(calls)==(0 if mode=='V3' and plugin64.xs64.prepare64(cases[0][1],cases[0][0])[0] is not None else 1)
    extended=check_emitted(entry63,plugin64,actual,[current['model'],fold['model']],cases+longcases,fallback)
    assert product._request64.get() is None
    h=fingerprint(json.dumps(evidence,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))
    return dict(aggregate=h,spans=total_spans,events=events,short=len(cases),long=len(longcases),
                ground_tokens=tokens,ground_signals=tokens*5,checked_api=len(cases)+len(longcases),
                linked=linked,mode=mode,python=sys.version.split()[0],family=family,short_e2=need_e2,
                compiled=bool(list(base.rglob('*.pyc'))),cli_hash=digest(first[3]),lexical_verified=True,extended=extended,
                isolated_folds=len(cases)+len(longcases),stream_calls=len(calls))

def main():
    action=sys.argv[1]
    if action=='compare':value=compare()
    elif action=='timer':value=start(sys.argv[2])
    elif action=='profile':value=profile()
    else:raise ValueError(action)
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False))
if __name__=='__main__':main()
