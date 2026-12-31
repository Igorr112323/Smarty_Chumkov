"""No scoring data. Test 707 recipes and their compact projections on invented examples."""
import sys,json,hashlib,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
MASK=(
('Набережная готова к ремонту.','Движение на набережной ограничат на неделю. После ремонта откроется временный проезд.'),
('Поезд отправился утром.','Поезд отправился утром.'),
('В городе закончился фестиваль. Купили новые декорации.','Художник говорил о благоустройстве парка. Финансирование утвердили вчера.'),
('Библиотека пополнила фонды книгами о путешествиях.','В библиотеку поступили книги, журналы и карты. Стоимость закупки не раскрывается.'),
('В зале будет открытая лекция об искусстве. Организаторы приглашают всех.','Открытая лекция об искусстве пройдёт в новом здании. После лекции можно посетить мастерскую.'),
('За три года в саду зацвели яблони и груши.','Сад с яблонями появился три года назад. По подсчётам специалистов урожай будет рекордным.'),
('За январь отправили 400 книг.','За январь отправили 430 книг.'),
('Два участка дороги закроют весной. Проезд через соседнюю деревню открыт.','Шоссе закроют.'),
('Сертификаты выдадут всем участникам курсов, успешно сдавшим итоговый экзамен.','Сертификаты выдадут тем, кто сдал экзамен. Оплату вернут остальным. Документы вручат в субботу.'),
('Спрос на печатные карты снизился.','Спрос на печатные карты вырос. Ожидают выход атласа и сборника стихов.'))
def fabricated():
    p=HERE.parent/'xgj'
    assert hashlib.sha256((p/'training.json').read_bytes()).hexdigest()=='f3ccbca2f401028725b0bdb3c0c5714673d8baeb2b4a72721a27ce07d67150b3'
    path=p/'models/v70.json'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads((p/'training.json').read_bytes())['folds']['v70']['sha256']
    model=json.loads(path.read_bytes())
    base=model['tables'][1]
    model['novel']=[([max(-64,min(64,a+(i*7+k*17)%31-15)) for i,a in enumerate(base)],model['letters']) for k in range(12)]
    return model
def test():
    assert HERE==Path('F:/Smarty_Chumkov_work/work/w64/xgl') and __debug__
    assert sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
    sys.path.insert(0,str(HERE/'core'))
    from spanver import xgl64 as rt
    state=fabricated();menu=rt.menu64()
    assert len(menu)==len(set(menu))==707
    assert all(rt.position(t)==q for q,t in enumerate(menu))
    models=[rt.active_model(state,t) for t in menu]
    direct=legacy=probes=0
    matches=hashlib.sha256()
    for doc,answer in MASK:
        storage=rt.prep64(doc,answer)
        profiles,op=rt.generate64(answer,storage,state)
        previous,_=rt.j.generate64(answer,storage,state)
        (((pair,e),),_,(rec,)),code=storage
        sample,ch=rt.z.sample_channels(answer,pair,e,state)
        one=rt._compact(sample,pair,rec,op,code,state)
        for q,(t,m) in enumerate(zip(menu,models,strict=True)):
            a=rt.decide64(profiles,op,t)
            assert a==rt.xm.sem_apply(one(m),op)
            probes+=1
            if q<6 or q%71==17:
                assert a==rt.infer64(doc,answer,m)
                assert rt.infer_features64(doc,answer,m)==(a,tuple(ch));direct+=1
            if q<5 or t[0]==0 and not t[-1]:
                if q<5:old=t
                else:old=(1,2,rt.MIX[t[2]],(1,2)[t[3]],(2,1,3)[t[4]],0)
                assert rt.j.decide64(previous,op,old)==a
                legacy+=1
            matches.update(json.dumps(a).encode())
    assert probes==707*len(MASK) and legacy==23*len(MASK)
    for doc,answer in [('а'*65537,'Вопрос'),('Документ','б'*4097)]:
        try:rt.infer64(doc,answer,models[5])
        except ValueError as e:assert 'E2' in str(e)
        else:raise AssertionError('long route was not rejected')
    assert not set(sys.modules)&{'torch','numpy','sklearn','scipy'}
    print('XGL synthetic runtime',sys.version.split()[0],probes,legacy,direct,matches.hexdigest(),flush=True)
if __name__=='__main__':test()
