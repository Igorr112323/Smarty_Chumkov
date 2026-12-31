def extra_logic(actual,original,model,source,mode,predict):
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
        assert actual.infer64(d,a,model)==predict(d,a,source)
        assert ent._seg_request.get() is None
        assert ent._shape_cache.get() is None
        checked+=1
        total+=len(alt.docs)
    if mode in ('W1','W2','W3'):assert guards>0
    from fastverify64 import projected
    details=projected(actual,original,model,source,predict,events)
    return dict(cases=checked,contexts=total,literal_matches=labels,comparisons=counts,forms=guards,projection=details)


def headers():
    mini='Панель №35 прошла проверку.'
    short=[
        (mini,'## XT-481\nПанель №23 прошла проверку.'),
        (mini,'## ZX-76\r\nПанель №35 прошла проверку.'),
        ('Фонтан включили в 16 часов.','  ## q-7  \r\nФонтан включили в 15 часов.'),
        ('Номер рейса 143.','## 92\n## Mu-32\nНомер рейса 134.'),
        ('Число станков 19.','## Z-1\n'),
        ('Осмотр 29 закрыт.','## ١٤\nОсмотр 23 закрыт.'),
        ('Поступило 16 деталей.','## XY-20 — пометка\nПоступило 17 деталей.'),
        ('Игорь подписал письмо.','## Q-007\nИгорь не подписал письмо.'),
        ('Нарушений не выявлено.','## YZ-65\nПроверены документы.\n## U-7\nНарушений не выявлено.'),
        ('Вход разрешён.','## X-1\n'+'Вход запрещён. '.ljust(65536-len('## X-1\n')))]
    long=[
        ('Рейс №8 согласован.',('## X-8\n'+'Рейс №9 согласован. '*4000)[:65537]),
        (('Рейс 8 согласован. '*250)[:4097],'## X-8\nРейс №9 согласован.')]
    assert len(short[-1][1])==65536 and len(long[0][1])==65537 and len(long[1][0])==4097
    return short,long


def histogram(actual,original,model):
    import math
    def exact(x):return tuple(v.hex() if type(v) is float else v for v in x)
    total=decision=intervals=surfaces=rank_pairs=singletons=duals=explicit=0
    task=original.MODES[97]
    assert task==(2,.5,.3,(1.2,.3,.25),True)
    lookup=original.support._passages('В цехе на складе три лампы. Со склада выдали 8 ламп. Позже приняли 7 новых.')
    ent=actual._bindings64()[0]
    source=dict(model,location={'freq':model['location']['freq']})
    for size in (1,2,3,6,11,12,13,16,17,23,32,35):
        for varied in (False,True):
            a='     '
            bounds=[]
            for j in range(size):
                part=('Выдали %d ламп.'%(70+j)) if not varied else ('Мастер '*((j%3)+1))+'принял %d новых ламп и %d ящиков.'%(j,j+1)
                bounds.append((j,j+1,len(a),len(a)+len(part)-1,False))
                a+=part+('\n' if j%2 else ' ')
            units,rows=original._surface(a,{'bounds':bounds},lookup)
            assert units==actual._units64(bounds)
            assert len(rows)==(len(units) if len(units)>1 else 0)
            surfaces+=1
            if rows:
                base=original._rank(model['location'],rows,2)
                assert exact(base)==exact(original._rank(model['location'],[None]*len(rows),2))
                assert exact(base)==exact(actual._prob64(source['location'],len(units)))
                ls=sorted(range(len(base)),key=lambda i:-base[i])[:2]
                rank_pairs+=int(abs(ls[1]-ls[0])>=2 and base[ls[1]]>=.65*base[ls[0]])
            elif len(units)==1:singletons+=1
            else:raise AssertionError('Unexpected empty feature set')
            local=tuple(((j+1)%7)/7. for j in range(size))
            loc=tuple(((j+2)%8)/8. for j in range(size))
            width=bounds[-1][3]+1-bounds[0][2]
            raw=[(l,r,'=',4) if j%5==1 else (l,r,'number',3) if j%5==2 else (l,r,'',0)
                 for j,(_,_,l,r,_) in enumerate(bounds)]
            for events in ([],raw):
                m=ent._lib_resolve.data(events,bounds)
                state=(bounds,m,(),local,(loc,),events,(),())
                smaller=(bounds,m,local,loc,events)
                whole=original.xm._whole(state)
                assert whole==actual._whole(smaller)
                dist=original.xm._distribution(state,model['hist'],True)
                assert dist==actual._distribution(smaller,model['hist'],True)
                intervals+=len(dist)
                for on in [(units[0],)]+([(units[0],units[-1])] if len(units)>1 else []):
                    if len(on)==2:duals+=1
                    if events:explicit+=1
                    for interval in [(units[0][0],units[-1][1]),*units,*[g for g,p in dist]]:
                        ref=original._payoff(on,interval,width)
                        assert exact(ref)==exact(actual._payoff(on,interval,width))
                        total+=1
                    for x in ((0,)*103,tuple(i*401-5000 for i in range(103))):
                        expected=original._ranked((state,.7,x),model,on,units,rows,(task,))[0]
                        chosen=actual._rank_one64((smaller,.7,x),source,on)
                        assert expected==chosen,(size,varied,bool(events),len(on))
                        decision+=1
    assert surfaces==24 and singletons==2 and rank_pairs and duals and explicit
    return dict(surfaces=surfaces,intervals=intervals,vectors=total,decisions=decision,compound=duals,
        dual_guards=rank_pairs,singletons=singletons,with_events=explicit)
