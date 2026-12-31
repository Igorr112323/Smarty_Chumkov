"""Numerical mock plugin only. No external data or formal scenarios."""
import sys,os,hashlib,json,re,ast,time,statistics
from pathlib import Path
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
assert sys.version.split()[0] in ('3.10.11','3.12.14')
base=Path.cwd().resolve()
assert base.parent.name in ('standard','portable') and base.name=='app'
mode=base.parent.parent.name
assert mode in ('M1','M2','M3')
linked=True
family=base.parent.parent.parent.name
assert family=='XD-251'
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
    return dict(case=case,mode=mode,python=sys.version.split()[0],answer_hash=fingerprint(json.dumps(without_elapsed(first),sort_keys=True)),lengths=[len(a),len(d)],input_sha256=[fingerprint(a),fingerprint(d)],
       cold_ns=cold,samples_ns=samples,cpu_cold_ns=cpu_cold,cpu_samples_ns=cpu_samples,max_ns=max(samples),median_ns=statistics.median(samples),
       cold_pass=cold<=30_000_000,warm_pass=max(samples)<=30_000_000,method=method,
       spans=len(first['spans']),tokens=first['meta']['tokens'],entry63_loaded='spanver.entry63' in sys.modules)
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



def verify_gate(plan,ref):
    """Small finite truth table, two sides of the unchanged 48-token gate."""
    count=0
    skipped=0
    for answer in ('а б в г','а.б.в.г'+(' д'*50)):
        positions=(0,2,4)
        family=tuple(tuple((j,j) for i,j in enumerate(positions) if bits&(1<<i)) for bits in range(8))
        recipe=['M','M',4,2,9]
        for ap in family:
            for cp in family:
                ignore=plan._no_q64(answer,ap,cp)
                for qp in family:
                    for op in [('keep',0,0),('add',2,3),('clear',0,0)]:
                        truth=ref.combine64(answer,(ap,cp,qp),op,recipe)
                        if op[0]=='clear':out=()
                        elif not cp:out=ref.finalize64((),op)
                        else:out=ref.combine64(answer,(ap,cp,() if ignore else qp),op,recipe)
                        assert truth==out
                        count+=1
                        skipped+=int(ignore or op[0]=='clear')
    return {'cases':count,'independent':skipped}


def independence(plan,ref,xa):
    from itertools import product
    answer='а б в'
    rows=[(2*i,2*i) for i in range(3)]
    packet={'coords':rows,'bounds':[(i,i+1,2*i,2*i,False) for i in range(3)]}
    evaluated=0
    for states in product(((True,False),(False,True),(False,False)),repeat=3):
        expected=plan._block_result64(packet,[(0.,)*6+st for st in states])
        actual,force=xa._propose(answer,packet,[(.5,*st) for st in states])
        if all(x[0] for x in states):assert expected==actual==() and not force
        elif all(x[1] for x in states):
            assert force and actual==(((0,3),),) and expected==((0,4),)
        else:assert expected is None
        evaluated+=1
    votes=0
    replaced=0
    for text in (answer,answer+' п'*50):
        family=tuple(tuple(rows[j] for j in range(3) if bits&(1<<j)) for bits in range(8))
        for ap,cp,qp in product(family,repeat=3):
            for op in [('add',0,3),('add',0,len(text)),('add',2,5)]:
                truth=ref.combine64(text,(ap,cp,qp),op,['M','M',4,2,9])
                if op[1]==0 and op[2]==len(text) or plan._replaced64(text,ap,cp,op):
                    assert truth==ref.finalize64((),op)
                    replaced+=1
                votes+=1
    for dims in range(1,7):
        head=[list(range(dims)),[[[0,1,2],[-1]+list(range(dims)),[-1]+list(range(7,dims+7))]]*4]
        for response in (0,1,2):
            assert plan._tree(head,[response])==xa._tree(head,[response])
            assert plan._first_tree64(head,[response])==xa._tree(head,[response])[0]
    return dict(units=evaluated,votes=votes,no_effect=replaced,tree_probes=18)


def semantic_check(original,built):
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

    for n in (1,2,7,8,9,16,33):
        rows=['При осмотре заменили %d ламп в зале.'%(130+i) for i in range(n)]
        block=' '.join(rows)
        shuffled=' '.join(reversed(rows))
        duplicate=(rows[0]+' ')*n
        i=n//2
        errors=rows[:i]+['При осмотре заменили 545 ламп в зале.']+rows[i+1:]
        extra.extend([(duplicate,duplicate),(block,shuffled),(shuffled,block),
            (' '.join(errors),block),(' '.join(errors),shuffled),(errors[i],block),
            (rows[-1],block),('При осмотре заменили 211 ламп в зале.',duplicate),
            ('В зале заменили 277 ламп.',block),('При осмотре заменили 130 ламп в зале. Что дальше?',block)])
    extra.extend([
        ('Курьер прибыл в 9 часов. Автобус выехал после проверки в 8 часов.',
         'Курьер прибыл в 10 часов. Автобус выехал после проверки в 11 часов.'),
        ('Ящик №42. Перечень товара №991. Ящик №13.','Ящик №43. Перечень товара №225. Ящик №14.'),
        ('Игорь привёз отчёт. Олег принял отчёт.','Олег привёз отчёт. Игорь принял отчёт.'),
        ('Игорь принял отчёт. Олег принял отчёт.','Игорь отклонил отчёт. Олег отклонил отчёт.'),
        ('Заявка одобрена.','Только если окончена проверка, заявка одобрена.'),
        ('В случае аварии вызовут инженера.','Инженера вызовут при наличии допуска.'),
        ('Лампа 𝟘🧪 установлена.','Лампа 𝟙🧪 установлена.'),
        ('Со склада вывезли 25 ламп. '+'с'*120+'.','Со склада вывезли 27 ламп.'),
        ('Курьер прибыл в 9 часов.','Курьер прибыл в 10 часов. '+'с'*120+'.'),
        ('Лампа '+('9'*120)+' установлена.','Лампа 10 установлена.'),
        ('При осмотре заменили 30 ламп в зале.','При осмотре заменили 20 ламп в зале.'),
        ('При осмотре заменили 30 ламп в зале.','При осмотре заменили 30 ламп в зале.'),
        ('При осмотре заменили 30 ламп в зале.','При осмотре заменили 20 ламп в зале.'),
    ])
    result={'keep':0,'add':0,'clear':0}
    for a,d in extra:
        op=original.inspect64(d,a)
        assert op==built.inspect64(d,a)
        result[op[0]]+=1
    assert all(result.values())
    tables={}
    if mode=='M2':
        tables=json.loads((base.parent/'receipt.json').read_bytes())['link']['semantic_tables']
        assert len(tables)==9
        for k,h in tables.items():
            for source in (original,built):
                pairs=list(getattr(source,k).items())
                check=fingerprint(json.dumps(pairs,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
                assert h==check
    return dict(cases=len(extra),operations=result,tables=tables)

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
    assert (not need_e2 or 'spanver.entry63' in sys.modules)
    assert ('spanver.plugin64' in sys.modules)!=linked
    if linked:linked_plugin=product._linked_plugin64()
    # Bind the pinned reference modules for comparison only, after all direct product calls.
    import importlib.util,spanver
    reference=Path(__file__).resolve().parent/'quick-artifacts/XD-251/D0/standard/app/spanver'
    known=json.loads((reference.parent.parent/'receipt.json').read_bytes())['plugin']
    for key in ('sem64','xa64','xc64','xs64','xd64'):
        path=reference/(key+'.py')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==known['spanver/'+key+'.py']
        spec=importlib.util.spec_from_file_location('spanver.'+key,path)
        ref=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=ref
        setattr(spanver,key,ref)
        spec.loader.exec_module(ref)
    from spanver import plugin64,entry63,share_calibration,api,xa64,xc64,xs64,xd64,sem64
    actual=linked_plugin if linked else plugin64
    assert (xc64._HDR.pattern,xc64._HDR.flags)==(xs64.BASE._HDR.pattern,xs64.BASE._HDR.flags)
    semantic=semantic_check(sem64,actual.sem64)
    gates=verify_gate(actual,xd64)
    auxiliary=independence(actual,xd64,xa64)
    branches={k:0 for k in ('clear_or_replaced','empty_xc','pair_determinate','literal','full_q')}
    observed={k:0 for k in ('keep','add','clear')}
    pairs=0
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
    packed=mode=='M3'
    if packed:
        import zlib
        raw=zlib.decompress(model_file)
        assert decoded==product._forest64(raw,True,True)
        alt=product._forest64(raw,False,True)
        for cfg in (alt,current):assert len(cfg['model']['a']['response'])==4
        ordinary=dict(decoded,_mixture=current['_mixture'])
        fold=dict(fold,model=dict(decoded['model'],theta=folded))
        for i,(a,d) in enumerate(cases):
            assert product._compact(a,d,ordinary)==product._compact(a,d,current)==product._compact(a,d,dict(alt,_mixture=current['_mixture']))
        current=ordinary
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
                assert spans==xd64.infer64(d,a,model)
                op=sem64.inspect64(d,a)
                assert op==actual.sem64.inspect64(d,a)
                observed[op[0]]+=1
                if linked:
                    assert actual.sem64.inspect64(d,a)==op
                    pred,annotation,vectors=actual.infer_channels64(d,a,model)
                    assert pred==spans and annotation==()
                    assert tuple(row[2] for row in target)==tuple(vectors)
                    ma=dict(model['a'],theta=model['theta'])
                    mc=dict(model['c'],theta=model['theta'])
                    rows=[]
                    for x,y,z in zip(xa64.prepare64(d,a),xc64.prepare64(d,a),actual.prepare64(d,a),strict=True):
                        v=actual._joint_design64(a,z,model['theta'])
                        get,features=v
                        assert get(True)==xc64.design64(a,y,model['theta'])
                        assert get(False)==xa64.design64(a,x,model['theta'])
                        rows.append(v)
                        pairs+=1
                    if linked:
                        faster=tuple(actual._lazy_blocks64(d,a,model['theta']))
                        assert actual._xa64(faster,ma)==actual._xa64(rows,ma)
                        assert actual._xc64(faster,mc)==actual._xc64(rows,mc)
                        assert tuple(v for _,block in faster for v in block)==tuple(vectors)
                    ap=actual._xa64(rows,ma)
                    cp=actual._xc64(rows,mc)
                    qp=actual._reference(d,a,model['theta'])
                    assert ap==xa64.infer64(d,a,ma) and cp==xc64.infer64(d,a,mc)
                    assert qp==xs64._reference(d,a,model['theta'])
                    assert xd64.combine64(a,(ap,cp,qp),op,model['recipe'])==spans
                    if op[0]=='clear' or op==('add',0,len(a)):label='clear_or_replaced'
                    elif not cp:label='empty_xc'
                    elif actual._no_q64(a,ap,cp) or actual._replaced64(a,ap,cp,op):label='pair_determinate'
                    elif a.strip() in xc64._HDR.sub('\n',d):label='literal'
                    else:label='full_q'
                    branches[label]+=1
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
    first_op=sem64.inspect64(cases[0][1],cases[0][0])
    assert len(calls)==int(first_op[0]=='clear' or first_op==('add',0,len(cases[0][0])))
    assert product._request64.get() is None
    for a,d in cases[3:9]:
        alternate=dict(current['model'],recipe=['M','M',0,0,0])
        assert plugin64.infer64(d,a,alternate)==xd64.infer64(d,a,alternate)
    h=fingerprint(json.dumps(evidence,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))
    return dict(aggregate=h,spans=total_spans,events=events,short=len(cases),long=len(longcases),
                ground_tokens=tokens,ground_signals=tokens*5,checked_api=len(cases)+len(longcases),
                linked=linked,mode=mode,python=sys.version.split()[0],family=family,gate=gates,semantic=semantic,auxiliary=auxiliary,branches=branches,portable_binary=packed,alternative_recipe=6,operations=observed,joint_pairs=pairs,
                compiled=bool(list(base.rglob('*.pyc'))),cli_hash=digest(first[3]),lexical_verified=True,
                isolated_folds=len(cases)+len(longcases),stream_calls=len(calls))

def main():
    action=sys.argv[1]
    if action=='compare':value=compare()
    elif action=='timer':value=start(sys.argv[2])
    elif action=='profile':value=profile()
    else:raise ValueError(action)
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False))
if __name__=='__main__':main()
