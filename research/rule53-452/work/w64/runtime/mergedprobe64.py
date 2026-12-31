"""Numerical mock plugin only. No external data or formal scenarios."""
import sys,os,hashlib,json,re,ast,time,statistics
from pathlib import Path
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
assert sys.version.split()[0] in ('3.10.11','3.12.14')
base=Path.cwd().resolve()
assert base.parent.name in ('standard','portable') and base.name=='app'
mode=base.parent.parent.name
assert mode in ('O1','O2')
linked=True
family=base.parent.parent.parent.name
assert family=='XI-130'
method='TECH-'+family
need_e2=False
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
    mini={'number':('Со склада вывезли 25 ламп.','Со склада вывезли 35 ламп.'),
          'negative':('Игорь не подписал документ.','Игорь подписал документ.'),
          'person':('Михаил подписал письмо.','Олег подписал письмо.'),
          'unit':('Ремонт длился 6 часов.','Ремонт длился 360 минут.')}
    if k in mini:return mini[k]
    if k=='inventory':return inventory(True)[:973],inventory(False)[:997]
    if k=='repair':return repair(True)[:1013],repair(False)[:1019]
    if k=='citation':return inventory(False)[:973],inventory(False)[:997]
    raise AssertionError(k)
def fingerprint(a):return hashlib.sha256(a.encode('utf8')).hexdigest()
def start(case):
    from spanver.module import verify as parity
    a,d=synthetic(case)
    if case=='repair':assert (len(a),len(d))==(1013,1019)
    elif case in ('inventory','citation'):assert (len(a),len(d))==(973,997)
    else:assert 10<len(a)<100 and 10<len(d)<100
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
    assert (not need_e2 or 'spanver.entry63' in sys.modules) and ('spanver.plugin64' in sys.modules)!=linked
    assert first['meta']['path']=='plugin64' and first['meta']['method']==method
    assert first['meta']['answer_len']==len(a) and first['meta']['doc_len']==len(d)
    assert first['meta']['tokens']==len(a.split())
    assert not any(x in sys.modules for x in ('torch','numpy','transformers','sklearn'))
    if linked:
        from spanver import product
        op=product._linked_plugin64().inspect64(d,a)
        expected=need_e2 or not (op[0]=='clear' or op[0]=='add' and op[1]==0 and op[2]==len(a))
        if mode=='O2':
            assert 'spanver.entry63' not in sys.modules
            assert bool(product._entry64.cache_info().currsize)==expected
        else:
            assert ('spanver.entry63' in sys.modules)==expected
    return dict(case=case,mode=mode,python=sys.version.split()[0],answer_hash=fingerprint(json.dumps(without_elapsed(first),sort_keys=True)),lengths=[len(a),len(d)],input_sha256=[fingerprint(a),fingerprint(d)],
       cold_ns=cold,samples_ns=samples,cpu_cold_ns=cpu_cold,cpu_samples_ns=cpu_samples,max_ns=max(samples),median_ns=statistics.median(samples),
       cold_pass=cold<=30_000_000,warm_pass=max(samples)<=30_000_000,method=method,
       spans=len(first['spans']),tokens=first['meta']['tokens'],entry63_loaded='spanver.entry63' in sys.modules,embedded_e2_loaded=mode=='O2' and bool(product._entry64.cache_info().currsize))
def profile():
    import cProfile,pstats
    from spanver.module import verify as parity
    a,d=synthetic('repair')
    def first():
        from spanver.product import verify
        return verify(a,d,backend='compact')
    prof=cProfile.Profile()
    answer=prof.runcall(first)
    assert (not need_e2 or 'spanver.entry63' in sys.modules) and answer['meta']['method']==method
    rows=[]
    for (path,line,name),(cc,n,own,total,callers) in pstats.Stats(prof).stats.items():
        rows.append(dict(file=Path(path).name,line=line,call=name,n=n,self_s=own,cumulative_s=total))
    return dict(python=sys.version.split()[0],profile_only=True,source='synthetic repair',
                by_self=sorted(rows,key=lambda x:-x['self_s'])[:36],
                by_cumulative=sorted(rows,key=lambda x:-x['cumulative_s'])[:36])



def digest(value):
    return fingerprint(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))



def extra_logic(actual,original,model,source):
    import inspect
    ent,statements,agree=actual._bindings64()
    cls=inspect.getclosurevars(statements).nonlocals['Context']
    guards=0
    labels=0
    counts=0
    total=0
    checked=0
    events=[]
    for n in (1,2,7,8,9,16,33):
        terms=['Мастер отремонтировал %d шкафов в цехе №%d.'%(90+k,k+1) for k in range(n)]
        d=' '.join(terms)
        a=' '.join(reversed(terms))
        novel='Мастер отремонтировал 72 шкафа в цехе №29.'
        events.extend([(a,d),(novel,d),(novel,d+' '+novel),
             (' '.join(terms[:n//2]+[novel]+terms[n//2+1:]),d)])
    for sample in (
        'Машины перевезли {} кг топлива.',
        'На полке №{} лежало {} принадлежностей.',
        'Участок прошли за {} часов.',
        'Деталь в ящике {}.',
        'Подъезд {} закрыли, если не предъявлен пропуск.',
        'Поставщик не принял {} деталей.',
        'Закрытие {} отделов привело к сокращению рабочих мест.',
        'Олег передал Марине {} расписок.',
        'Марине переданы Олегом {} расписок.',
        'Провели {} проверок в течение {} минут.',
        'Масса {} кг, высота {} м.',
        'Текст №{} подлежит проверке.',
        'Согласно источнику {} вероятность составила {} процента.',
        'Время {}:35 осталось.',
        'Срок до {}.09.2010.',
        'Из #{}, артикул А{} готов.',
        'Комплект №{}в.',
        'Кабель {} 120 см закуплен.',
        'Один отсек и {} корзин.',
        'Объём {} тысяч тонн.',
        'Площадь увеличилась на {} метров.',
        'Сроками назначены {} мая и {} июня.',
        'На улице Ёлочная у дома {} выросли {} ёлок.',
        'В городе Санкт-Петербург прошло {} лет.',
        'Изменение положения в РФ затронуло {} человек.',
        'Общий сбор {} рублей!',
        'Оплачено {} млн рублей.',
        'Показатель {}.5 см.',
        'Отчёт № {} № {} подписан.',
        '№{} №{} из {}.',
        'На складе 🚛 принято {} ящиков.',
        'Сумма {} %.',
        'Документ №{} содержит номер {}.',
        'Объём {} 555 343 кубометров',
        'Отказ невозможно дать без {} подписей.',
        'Нет сведений о {} событиях.',
        'Заказ №{} поступил?',
    ):
        xs=['0','0002','77','016','77138','423456789012345678','1234567890123456789','𝟙𝟜']
        lines=[sample.format(x,xs[(j+1)%len(xs)],xs[(j+2)%len(xs)]) for j,x in enumerate(xs)]
        events.append((' '.join(lines[1::2]),' '.join(lines[::2])))
        events.append((' '.join(lines[::2]),' '.join(lines)))
    events.extend([
      ('Лампы меняют при наличии 2 заявок.','В случае ремонта при наличии 2 заявок заменят лампы.'),
      ('Часы №42 перенастроены.','Часы №41 перенастроены. Часы №42 перенастроены вчера.'),
      ('Номер 6 указан.','Указан номер 7. Указан номер 8. В документе 6 указан номер 6.'),
      ('Игорь не вернул 3 экземпляра.','Игорь вернул 5 экземпляров. Игорь не вернул 03 экземпляра.'),
      ('Борис передал Игорю 3 документа.','Игорь передал Борису 2 документа. Борис передал Игорю 3 договора.'),
      ('У двери 8 собрались 3 посетителя.','У двери 3 собрались 8 посетителей. У двери 8 собрались 3 посетителя вчера.')
    ])
    for a,d in events:
        ref=original.proof.Context(d)
        alt=cls(d)
        for k in ('words','nums','by','docs','raw','literals'):
            assert getattr(ref,k)==getattr(alt,k),(k,checked)
        if hasattr(alt,'patterns'):
            guards+=sum(bool(v) for v in alt.patterns.values())
        for piece in alt.raw:
            assert alt.flags64(piece)==original.proof.flags(piece)
            assert alt.match(piece,False)==ref.match(piece,False)
            labels+=1
        for l,r in ent._lib_scope.regions(a):
            assert alt.flags64(a[l:r+1])==original.proof.flags(a[l:r+1])
            for previous in (False,True):
                assert alt.match(a[l:r+1],previous)==ref.match(a[l:r+1],previous)
                counts+=1
        assert statements(a,d)==original.proof.statements(a,d)
        assert actual.infer64(d,a,model)==original.infer64(d,a,source)
        assert ent._seg_request.get() is None
        assert ent._shape_cache.get() is None
        checked+=1
        total+=len(alt.docs)
    if mode in ('O1','O2'):assert guards>0
    return dict(cases=checked,contexts=total,literal_matches=labels,comparisons=counts,forms=guards)

def compare():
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
    assert ('spanver.plugin64' in sys.modules)!=linked
    from spanver import plugin64,entry63,share_calibration,api
    actual=product._linked_plugin64() if linked else plugin64
    import importlib.util,spanver
    reference=Path(__file__).resolve().parent/'xi-artifacts/XI-130/T0/standard/app/spanver'
    known=json.loads((reference.parent.parent/'receipt.json').read_bytes())['plugin']
    for key in ('sem64','dual64','proof64','cost64','xi64'):
        path=reference/(key+'.py')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==known['spanver/'+key+'.py']
        if 'spanver.'+key in sys.modules:continue
        spec=importlib.util.spec_from_file_location('spanver.'+key,path)
        ref=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=ref
        setattr(spanver,key,ref)
        spec.loader.exec_module(ref)
    from spanver import xi64,cost64,sem64
    orig=product.decode((reference/'model64.json.z').read_bytes())['model']
    assert orig['recipe']==[0,0,.7,0]
    assert xi64.LEGACY==(1,5,.10,4,.70,1)
    assert xi64.BASES[0]==(1,5,.10,4) and xi64.MIX[0]==0.
    assert xi64.proof.VARIANTS[1]==(0,2,.25)
    assert not any(x in sys.modules for x in ('numpy','torch','transformers','scipy'))
    class Local:
        backend='compact'
        head=product.HEAD_FILE
        weights=None
    current=product._resources()
    assert current['model']['theta']==current['theta']
    assert all(orig[k]==v for k,v in current['model'].items())
    assert set(current['model'])==({'theta','conditional','recipe'} if linked else set(orig))
    folded=[-0.3,0.2,-0.15,0.1,-0.1,0.3,0.2,0.7,-0.4,0.4]
    fold={k:v for k,v in current.items() if not k.startswith('_')}
    fold.update(theta=folded,name='TECH-FOLD',model=dict(current['model'],theta=folded))
    assert current['theta']!=fold['theta']
    if linked:
        try:actual.infer64('Документ','Ответ',dict(current['model'],recipe=[0,1,.70,0]))
        except ValueError:pass
        else:raise AssertionError('Another XI recipe must use the full interpreter')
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
    stats0={'clear':0,'keep':0,'add':0,'active':0,'off':0,'blocks':0,'multiple':0,'bypass':0}
    sys.path.insert(1,str(Path(__file__).resolve().parent))
    import stressprobe64 as stress
    semantic=stress.semantic_check(sem64,actual)
    bound,_,_=actual._bindings64()
    assert (bound is entry63)==(mode=='O1')
    stems=stress.stems(entry63,bound)
    logic=extra_logic(actual,xi64,current['model'],orig)
    stats0['forced']=0
    def parity64(a,d,model):
        raw=dict(orig,theta=model['theta'],conditional=model['conditional'])
        x=xi64.infer64(d,a,raw)
        storage,op=xi64.prep64(d,a)
        assert op==sem64.inspect64(d,a)
        engine,statements,agree=actual._bindings64()
        assert engine is bound
        assert statements(a,d)==xi64.proof.statements(a,d)
        if linked:
            assert op==actual.inspect64(d,a)
            fast=actual.decision64(d,a,model)[0] is None
            assert fast==((op[0]=='clear' or op[0]=='add' and op[1]==0 and op[2]==len(a)))
            stats0['bypass']+=int(fast)
        stats0[op[0]]+=1
        stats0['multiple']+=int(len(storage)>1)
        spans=[]
        vectors=[]
        for pair,ev in storage:
            state,ch=cost64.inputs(a,*pair,ev,raw)
            margin=state[2][1]-.10*state[6][5]+state[7][4]
            truth=tuple(cost64.decide(state,xi64.LEGACY))
            if linked:
                other,selected,features=actual.part64(a,pair,ev,model)
                assert margin.hex()==other.hex() and selected==truth and tuple(ch)==tuple(features)
                shortcut,forced,channels=actual.effective64(a,pair,ev,model)
                assert forced==truth and tuple(ch)==tuple(channels)
                m=state[1]
                assert (shortcut is None)==bool(m[2] or m[1] and m[3])
                if shortcut is None:stats0['forced']+=1
                else:assert margin.hex()==shortcut.hex()
                assert engine._seg_request.get() is None
            stats0['blocks']+=1
            stats0['active' if margin>=.70 else 'off']+=1
            spans.extend(truth)
            vectors.extend(ch)
        assert x==xi64.sem_apply(tuple(spans),op)
        assert x==plugin64.infer64(d,a,model)
        if linked:
            pred,events,feats=actual.infer_channels64(d,a,model)
            assert pred==x and not events and tuple(feats)==tuple(vectors)
        return x,tuple(vectors)
    for a,d in extra:
        for cfg in (current,fold):
            x,features=parity64(a,d,cfg['model'])
            assert tuple(row[2] for row in product.token_rows64(a,d,cfg['theta']))==features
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
                spans,vectors=parity64(a,d,model)
                assert tuple(row[2] for row in target)==vectors
                expected=entry63._render(a,spans,(),[v[0] for v in target],[v[1] for v in target],[v[-1] for v in target])
                assert actual_result['spans']==expected
                assert product._request64.get() is None
            else:
                expected,attrs=entry63.analyze(a,d,dict(product.LONG,weights={'theta':cfg['theta']}))
                assert actual_result['spans']==expected and stats['path']=='E2-'+attrs['path']
                assert stats['detector']=='Q-18651'
            total_spans+=len(expected)
            evidence.append((actual_result,target))
    h=fingerprint(json.dumps(evidence,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))
    return dict(aggregate=h,spans=total_spans,events=events,short=len(cases),long=len(longcases),
                ground_tokens=tokens,ground_signals=tokens*5,checked_api=len(cases)+len(longcases),
                linked=linked,mode=mode,python=sys.version.split()[0],family=family,xi=stats0,logic=logic,semantic=semantic,stems=stems,
                compiled=bool(list(base.rglob('*.pyc'))),cli_hash=digest(first[3]),lexical_verified=True,
                isolated_folds=len(cases)+len(longcases),extra_cases=len(extra))

def main():
    action=sys.argv[1]
    if action=='compare':value=compare()
    elif action=='timer':value=start(sys.argv[2])
    elif action=='profile':value=profile()
    else:raise ValueError(action)
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False))
if __name__=='__main__':main()
