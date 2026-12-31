"""Numerical mock plugin only. No external data or formal scenarios."""
import sys,os,hashlib,json,re,ast,time,statistics
from pathlib import Path
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
assert sys.version.split()[0] in ('3.10.11','3.12.14')
base=Path.cwd().resolve()
assert base.parent.name in ('standard','portable') and base.name=='app'
mode=base.parent.parent.name
assert mode in ('X0','X1','X2','X3')
linked=mode!='X0'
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
    assert first['meta']['path']=='plugin64' and first['meta']['method']=='TECH-XA-1554'
    assert first['meta']['answer_len']==len(a) and first['meta']['doc_len']==len(d)
    assert first['meta']['tokens']==len(a.split())
    assert not any(x in sys.modules for x in ('torch','numpy','transformers','sklearn'))
    return dict(case=case,mode=mode,python=sys.version.split()[0],answer_hash=fingerprint(json.dumps(without_elapsed(first),sort_keys=True)),lengths=[len(a),len(d)],input_sha256=[fingerprint(a),fingerprint(d)],
       cold_ns=cold,samples_ns=samples,max_ns=max(samples),median_ns=statistics.median(samples),
       cold_pass=cold<=30_000_000,warm_pass=max(samples)<=30_000_000,method='TECH-XA-1554',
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
    assert 'spanver.entry63' not in sys.modules and answer['meta']['method']=='TECH-XA-1554'
    rows=[]
    for (path,line,name),(cc,n,own,total,callers) in pstats.Stats(prof).stats.items():
        rows.append(dict(file=Path(path).name,line=line,call=name,n=n,self_s=own,cumulative_s=total))
    return dict(python=sys.version.split()[0],profile_only=True,source='synthetic repair',
                by_self=sorted(rows,key=lambda x:-x['self_s'])[:36],
                by_cumulative=sorted(rows,key=lambda x:-x['cumulative_s'])[:36])


def compare(fallback=False):
    from spanver.module import verify as parity
    from spanver import product
    assert product.NAME=='TECH-XA-1554' and product.ROUTE_LIMITS==(4096,65536)
    if fallback:
        assert mode in ('X2','X3')
        product._rt64_compile=product._rt64_regex(('INCOMPATIBLE',))
        assert product._rt64_compile==re.compile
    elif mode in ('X2','X3'):
        assert product._rt64_compile!=re.compile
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
      (' '.join('слово'+str(i%13) for i in range(255)),'Отчёт по прибору 18.'),
      (' '.join('слово'+str(i%13) for i in range(256)),'Отчёт по прибору 18.'),
      (' '.join('слово'+str(i%13) for i in range(257)),'Отчёт по прибору 18.'),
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
    assert 'spanver.entry63' not in sys.modules
    assert ('spanver.plugin64' in sys.modules)!=linked
    assert ('spanver.xa64' in sys.modules)!=linked
    assert ('spanver.sem64' in sys.modules)!=linked
    if linked:
        linked_plugin=product._linked_plugin64()
    from spanver import plugin64,sem64,xa64,entry63,share_calibration,api
    actual=linked_plugin if linked else plugin64
    assert not any(x in sys.modules for x in ('numpy','torch','transformers','scipy'))
    class Local:
        backend='compact'
        head=product.HEAD_FILE
        weights=None
    current=product._resources()
    assert current['model']['theta']==current['theta']
    folded=[0.1,0.2,-0.25,0.3,-0.1,0.3,0.2,0.7,-0.4,0.4]
    fold={k:v for k,v in current.items() if not k.startswith('_')}
    fold.update(theta=folded,name='TECH-FOLD',model=dict(current['model'],theta=folded))
    assert current['theta']!=fold['theta']
    source=Path(__file__).resolve().parent/'technical-plugin'
    assert current['model']==json.loads((source/'XA-1554.json').read_bytes())
    import importlib.util
    ground=Path('F:/Smarty_Chumkov_work/work/w63/code/ground63.py')
    assert hashlib.sha256(ground.read_bytes()).hexdigest()=='d035d44b73f68cda396a6e5e8ea58d50dd757465440c404a6cb432e852da4282'
    spec=importlib.util.spec_from_file_location('reference_ground',ground)
    g=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    evidence=[]
    n_re=0
    # Verify every expression including those in tuple comprehensions.
    for left,right in [(actual.sem64,sem64),(actual.xa64,xa64)]:
        for key,item in sorted(vars(right).items()):
            if isinstance(item,re.Pattern):pairs=[(getattr(left,key),item)]
            elif key=='_CUES':pairs=zip(getattr(left,key),item,strict=True)
            else:continue
            for selected,ordinary in pairs:
                assert selected.pattern==ordinary.pattern and selected.flags==ordinary.flags
                assert selected.groups==ordinary.groups and selected.groupindex==ordinary.groupindex
                for answer,doc in cases[:10]:
                    t=answer+'\n'+doc
                    assert selected.findall(t)==ordinary.findall(t)
                    assert [m.span() for m in selected.finditer(t)]==[m.span() for m in ordinary.finditer(t)]
                    assert selected.sub('*',t)==ordinary.sub('*',t)
                n_re+=1
    assert n_re==26,n_re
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
                spans,vectors=xa64.infer_features64(d,a,model)
                assert spans==xa64.infer64(d,a,model)==actual.infer64(d,a,model)
                signal,f=sem64.inspect_features64(d,a)
                assert actual.inspect_components(d,a,model)==(spans,vectors,signal,f)
                assert tuple(row[2] for row in target)==tuple(vectors)
                annotation=((signal[1],signal[2]-1,'contradiction'),) if signal[0]=='add' else ()
                assert actual.infer_channels64(d,a,model)==(spans,annotation,vectors)
                events+=len(annotation)
                expected=entry63._render(a,spans,annotation,[v[0] for v in target],[v[1] for v in target],[v[-1] for v in target])
                assert actual_result['spans']==expected
                evidence.append((spans,vectors,signal,f))
            else:
                expected,attrs=entry63.analyze(a,d,dict(product.LONG,weights={'theta':cfg['theta']}))
                assert actual_result['spans']==expected and stats['path']=='E2-'+attrs['path']
                assert stats['detector']=='Q-18651'
            total_spans+=len(expected)
            evidence.append((actual_result,target))
    if mode=='X3':
        def must_fail(f):
            try:f()
            except ValueError:pass
            else:raise AssertionError('Expected error')
        must_fail(lambda:product.verify_fold(*cases[0],dict(fold,theta=current['theta'])))
        must_fail(lambda:list(product._checked_rows64('слово',[])))
        must_fail(lambda:list(product._checked_rows64('слово',[[0.,0.]])))
        must_fail(lambda:list(product._checked_rows64('слово',[[0.,0.,0.,0.,float('nan')]])))
        assert product._request64.get() is None
        normal=product._stream
        product._stream=lambda *arg:(_ for _ in ()).throw(AssertionError('Unexpected second token pass'))
        try:assert first[0]==cleared(product.verify(*cases[0]))
        finally:product._stream=normal
    h=fingerprint(json.dumps(evidence,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))
    return dict(aggregate=h,spans=total_spans,events=events,short=len(cases),long=len(longcases),
                ground_tokens=tokens,ground_signals=tokens*5,expressions=n_re,checked_api=len(cases)+len(longcases),
                linked=linked,mode=mode,python=sys.version.split()[0],fallback=fallback,
                compiled=bool(list(base.rglob('*.pyc'))),cli_inputs=cases[3],cli_expected=first[3])
def main():
    action=sys.argv[1]
    if action=='compare':value=compare('fallback' in sys.argv[2:])
    elif action=='timer':value=start(sys.argv[2])
    elif action=='profile':value=profile()
    else:raise ValueError(action)
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False))
if __name__=='__main__':main()
