"""Numerical mock plugin only. No external data or formal scenarios."""
import sys,os,hashlib,json,re,ast,time,statistics
from pathlib import Path
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
assert sys.version.split()[0] in ('3.10.11','3.12.14')
base=Path.cwd().resolve()
assert base.parent.name in ('standard','portable') and base.name=='app'
mode=base.parent.parent.name
assert mode in ('P0','P1','P2')
linked=mode!='P0'
family=base.parent.parent.parent.name
assert family=='XP-2982'
method='TECH-'+family
need_e2=mode=='P0'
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
        assert 'spanver.xp64' not in sys.modules
        from spanver import product
        op=product._linked_plugin64().inspect64(product._linked_plugin64().clean_document(d),a)
        expected=need_e2 or not (op[0]=='clear' or op[0]=='add' and op[1]==0 and op[2]==len(a))
        if mode=='P2':
            assert 'spanver.entry63' not in sys.modules
            assert bool(product._entry64.cache_info().currsize)==expected
        else:
            assert ('spanver.entry63' in sys.modules)==expected
    return dict(case=case,mode=mode,python=sys.version.split()[0],answer_hash=fingerprint(json.dumps(without_elapsed(first),sort_keys=True)),lengths=[len(a),len(d)],input_sha256=[fingerprint(a),fingerprint(d)],
       cold_ns=cold,samples_ns=samples,cpu_cold_ns=cpu_cold,cpu_samples_ns=cpu_samples,max_ns=max(samples),median_ns=statistics.median(samples),
       cold_pass=cold<=30_000_000,warm_pass=max(samples)<=30_000_000,method=method,
       spans=len(first['spans']),tokens=first['meta']['tokens'],entry63_loaded='spanver.entry63' in sys.modules,embedded_e2_loaded=mode=='P2' and bool(product._entry64.cache_info().currsize))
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
    sys.path.insert(1,str(Path(__file__).resolve().parent))
    import xnprobeaux64 as aux
    header_cases,header_long=aux.headers()
    cases+=header_cases
    longcases+=header_long
    def cleared(z):
        m=dict(z['meta'])
        m.pop('elapsed_ms')
        return dict(z,meta=m)
    first=[cleared(product.verify(a,d)) for a,d in cases]
    assert ('spanver.plugin64' in sys.modules)!=linked
    if linked:assert 'spanver.xp64' not in sys.modules
    from spanver import plugin64,entry63,share_calibration,api
    actual=product._linked_plugin64() if linked else plugin64
    import importlib.util,spanver
    reference=Path(__file__).resolve().parent/'xp-artifacts/XP-2982/P0/standard/app/spanver'
    known=json.loads((reference.parent.parent/'receipt.json').read_bytes())['plugin']
    for key in ('sem64','dual64','proof64','cost64','xm64','xp64'):
        path=reference/(key+'.py')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==known['spanver/'+key+'.py']
        if 'spanver.'+key in sys.modules:continue
        spec=importlib.util.spec_from_file_location('spanver.'+key,path)
        ref=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=ref
        setattr(spanver,key,ref)
        spec.loader.exec_module(ref)
    from spanver import xm64,cost64,sem64,xp64
    orig=product.decode((reference/'model64.json.z').read_bytes())['model']
    assert orig['recipe']==[12,0,.70,3]
    assert xp64.MODES[0]==(0,0.) and 12 in xp64.GATES
    assert xm64.RANGES[12]==('mean',1.) and xm64.OPTIONS[5]==(True,.5,1.,.2,.2)
    assert xm64.AE==(1,5,.10,4,.70,1)
    assert xm64.proof.VARIANTS[1]==(0,2,.25)
    assert not any(x in sys.modules for x in ('numpy','torch','transformers','scipy'))
    class Local:
        backend='compact'
        head=product.HEAD_FILE
        weights=None
    current=product._resources()
    assert current['model']['theta']==current['theta']
    allowed=dict(orig,forest={'W':orig['forest']['W']}) if linked else orig
    assert current['model']==allowed
    assert list(current['model'])==list(orig)
    folded=[-0.3,0.2,-0.15,0.1,-0.1,0.3,0.2,0.7,-0.4,0.4]
    fold={k:v for k,v in current.items() if not k.startswith('_')}
    fold.update(theta=folded,name='TECH-FOLD',model=dict(current['model'],theta=folded))
    assert current['theta']!=fold['theta']
    if linked:
        try:actual.infer64('Документ','Ответ',dict(current['model'],recipe=[0,.70,0]))
        except ValueError:pass
        else:raise AssertionError('Another XP recipe must use the full interpreter')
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
    if linked:
        semantic=stress.semantic_check(sem64,actual)
        bound,_,_=actual._bindings64()
        assert (bound is entry63)==(mode!='P2')
        stems=stress.stems(entry63,bound)
        import fastverify64 as fverify
        logic=aux.extra_logic(actual,xm64,current['model'],orig,mode,xp64.infer64)
        logic['guard']=fverify.guarded(actual,sem64)
        logic['sre']=fverify.verify_sre(base)
        import xmprobeaux64 as older,xpverify64
        histogram=older.histogram(actual,xm64,orig)
        histogram['forest']=xpverify64.supplemental(actual,xp64,orig)
        if mode=='P2':
            import cutverify64
            logic['dictionary']=cutverify64.table_check(entry63,actual)
            logic['additional']=cutverify64.independence(actual,xm64,sem64,xp64,current['model'],orig)
    else:semantic=logic=stems=histogram=None
    stats0.update(ranked=0,forced=0,clipped=0,compared_x=0,histograms=0)
    def parity64(a,d,model):
        raw=dict(orig,theta=model['theta'],conditional=model['conditional'])
        x=xp64.infer64(d,a,raw)
        clean=xm64.clean_document(d)
        assert product._XM_HEADER.sub('\n',d)==clean
        storage,op=xm64.prep64(d,a)
        assert op==sem64.inspect64(clean,a)
        if linked:
            engine,statements,agree=actual._bindings64()
            assert engine is bound and actual.clean_document(d)==clean
            assert statements(a,clean)==xm64.proof.statements(a,clean)
            assert op==actual.inspect64(clean,a)
            fast=actual.decision64(d,a,model)[0] is None
            assert fast==bool(op[0]=='clear' or op[0]=='add' and op[1]==0 and op[2]==len(a))
            stats0['bypass']+=int(fast)
        stats0[op[0]]+=1
        stats0['multiple']+=int(len(storage)>1)
        spans=[]
        vectors=[]
        for pair,ev in storage:
            state,ch=cost64.inputs(a,*pair,ev,raw)
            sample=xm64.sample64(a,pair,ev,raw)
            original,margin,feature=sample
            assert original==state and len(feature)==103
            gate=xm64.gate64(sample,raw)[12]
            truth=xp64._action(sample,raw)
            assert xp64.decide64([xp64.profile64(sample,raw)],('keep',),raw['recipe'])==truth
            candidate=tuple(cost64.action(state,1,1,gate>=.70))
            if gate>=.70 and candidate:
                score=(xm64._logit(feature,raw['whole'])+xp64._eval(feature,raw['forest']['W']))*.5
                assert truth==xp64._new(sample,raw,xm64._whole(state),score,(7,))[0]
                stats0['ranked']+=1
            else:assert truth==candidate
            if linked:
                smaller,other,features,quant,testgate,selected=actual.part64(a,pair,ev,model)
                assert smaller==(state[0],state[1],state[3],state[4][0],state[5])
                assert margin.hex()==other.hex() and tuple(ch)==tuple(features)
                assert quant==feature and gate.hex()==testgate.hex() and selected==truth
                assert actual._eval64(quant,model['forest']['W']).hex()==xp64._eval(feature,raw['forest']['W']).hex()
                assert actual._distribution(smaller,model['hist'],True)==xm64._distribution(state,raw['hist'],True)
                for head in ('E','H','R'):
                    assert actual._logit(quant,model['heads'][head]).hex()==xm64._logit(feature,raw['heads'][head]).hex()
                assert actual._logit(quant,model['whole']).hex()==xm64._logit(feature,raw['whole']).hex()
                stats0['compared_x']+=103
                stats0['histograms']+=1
                shortcut,forced,channels=actual.effective64(a,pair,ev,model)
                assert forced==truth and tuple(ch)==tuple(channels)
                m=state[1]
                assert (shortcut=='forced')==bool(m[2] or m[1] and m[3])
                stats0['forced']+=int(shortcut=='forced')
                if shortcut=='bound':
                    raise AssertionError('Disabled margin guard taken')
                    stats0['clipped']+=1
                assert engine._seg_request.get() is None
            stats0['blocks']+=1
            stats0['active' if gate>=.70 else 'off']+=1
            spans.extend(truth)
            vectors.extend(ch)
        assert x==xm64.sem_apply(tuple(spans),op)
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
        blocks=list(g.prepare(a,xm64.clean_document(d) if index<len(cases) else d))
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
                linked=linked,mode=mode,python=sys.version.split()[0],family=family,xp=stats0,histogram=histogram,logic=logic,semantic=semantic,stems=stems,
                compiled=bool(list(base.rglob('*.pyc'))),cli_hash=digest(first[3]),lexical_verified=True,
                isolated_folds=len(cases)+len(longcases),extra_cases=len(extra),headers=len(header_cases)+len(header_long))

def main():
    action=sys.argv[1]
    if action=='compare':value=compare()
    elif action=='timer':value=start(sys.argv[2])
    elif action=='profile':value=profile()
    else:raise ValueError(action)
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False))
if __name__=='__main__':main()
