"""Own fixtures, independent of all evaluation batteries. Test only selected functions from the technical ZIP."""
import math,re,copy,collections,os,sys,hashlib,json,importlib.util
from pathlib import Path
D=Path(__file__).resolve().parent
U=D.parent
BOX=U/'lazy2/l2/copy-1'
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def load(name):
    path=D/(name+'.py')
    spec=importlib.util.spec_from_file_location('spanver.'+name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module
def fixtures():
    main='Галерея выдаёт пропуск'
    endings=['только при предъявлении заявки','лишь при личном визите','при наличии приглашения',
             'при условии предварительной записи','в случае одобрения','за исключением понедельника','кроме воскресенья',
             'только если охранник одобрил заявку']
    intro=['При наличии приглашения','Если посетитель записался','Только если получена заявка',
             'В случае согласия','При условии предварительной записи']
    base=['Если запись одобрена, то '+main.lower()+'.',main+', если запись одобрена.']
    base+=[main+' '+x+'.' for x in endings]
    base+=[x+', '+main.lower()+'.'for x in intro]
    for doc in base:
        for key in (main+'.',main.upper(),main.replace('ё','е')+'!',main.replace(' ','  ')):
            for before in ('','🟧 Витраж установлен.\n'):
                a=before+key
                yield ('drop',a,before+doc,None,((len(before),len(a)-1,'omission'),))
                yield ('quote',a,before+doc,[],((len(before),len(a)-1,'omission'),))
                yield ('actual',a,before+doc+' '+key,[],())
            yield ('ambiguous',key,doc+' '+main+' только при наличии письма.',[],())
    for doc in [main+' без ограничений.',main+' в октябре.',main+' только сегодня.',
                main+' только при наличии письма или кода.',main+' если захочет.',main+' только если бы окна были открыты.',
                'Возможно, '+main.lower()+' при наличии приглашения.',main+' только при наличии письма?']:
        yield ('no strong claim',main,doc,[],())
    for suffix in ['Метеорологи измерили температуру.', 'Авиаторы вылетели утром!', 'Грузовой терминал закрыт.',
                   'Скрипачи играют сонату.', 'Водолазы нашли клад.', 'Туристы отправились домой.']:
        doc='В цехе изготовили сувенир.'
        for sep in (' ','\n','\n\t'):
            a=doc+sep+suffix
            yield ('addition',a,doc,None,((len(doc+sep),len(a)-1,'unsupported_addition'),))
            a=suffix+sep+doc
            yield ('addition-first',a,doc,None,((0,len(suffix)-1,'unsupported_addition'),))
    for suffix in ['Первые попытки.', 'Нет информации о марках.', 'В цехе заработали станки.',
                   'Сапёры обследовали площадку?', 'Вероятно, самолёт вылетел.']:
        doc='В цехе изготовили сувенир.'
        yield ('decline',doc+' '+suffix,doc,None,None)
    a='Сотрудники приняли 18 заявок. Дежурство заняло 7 часов.'
    d='Сотрудники приняли 12 заявок. Дежурство заняло 4 часа.'
    yield ('two facts',a,d,None,((a.index('18'),a.index('18')+1,'number'),(a.index('7'),a.index('7'),'number')))
    x='Группа № 5 приступила к разметке.'
    yield ('direct not lost',x,'Группа № 7 приступила к разметке.',[(x.index('5'),x.index('5'),'number')],((x.index('5'),x.index('5'),'number'),))
    yield ('units','Высота опоры равна 2 м.','Высота опоры равна 200 см.',None,())
    yield ('bounded',main+'.','Слова. '*4200,None,None)
    yield ('empty','',main,None,None)
    yield ('empty',main,'',None,None)
    doc='В цехе изготовили сувенир.'
    for phrase in ('Солнце взошло.', 'Туристы пришли в лагерь.', 'Орёл улетел домой.',
                   'Чайки летели низко.', 'Ласточка прилетела весной.', 'Вдали шумела роща.',
                   'В лесу горел костёр.', 'Ремонтники осмотрели кабину.', 'Студенты сидели рядом.',
                   'Машинист прошёл проверку.', 'Поезда ушли.', 'Группа перешла реку.'):
        yield ('additional past',doc+' '+phrase,doc,None,((len(doc)+1,len(doc)+len(phrase),'unsupported_addition'),))
    for phrase in ('Новые модели.', 'Зимние метели.', 'Морские мели.', 'Цветные качели.',
                   'Долгий обмен.', 'Проверка стен.', 'Сувенир прибыл вовремя.', 'Утром в цехе горели свечи.'):
        yield ('no assertion',doc+' '+phrase,doc,None,None)
    for part in ('только при','при наличии','кроме'):
        yield ('unfinished condition','Галерея выдаёт пропуск','Галерея выдаёт пропуск '+part+'.',[],())
def more():
    for verb in ('принимает','доставляет','выдаёт'):
        a='Мастер '+verb+' детали.'
        for qualifier in ('При подтверждении оплаты, ','При представлении документа, '):
            yield 'leading',a,qualifier+a.lower(),[],((0,len(a)-1,'omission'),)
        yield 'separate',a,a+' '+a[:-1]+' только при оплате.',[],()
    for s,k,u in [('Вход открыт','всем','только взрослым'),('Бассейн доступен','всем','лишь зарегистрированным')]:
        a=s+' '+k+' посетителям.'
        d=s+' '+u+' посетителям.'
        yield 'scope',a,d,None,((len(s)+1,len(s)+len(k),'scope'),)
    for a,d in [('Вишню хозяйство отправило на рынок.','Хозяйство отправило на рынок вишню.'),
                ('Город пригласил дизайнера.','Дизайнер пригласил город.'),
                ('Друзья никогда не встречали учителя.','Учителя никогда не встречали друзья.'),
                ('Вокалист получил грамоту.','Вокалист вручил грамоту.'),
                ('Проект завершен позже срока.','Проект завершен до срока.')]:
        yield 'order guard',a,d,None,None
    for a,d in [('Нина написала отчёт.','Отчёт написан Ниной.'),
               ('Команду жюри отметило отдельно.','Жюри отметило отдельно команду.')]:
        yield 'order',a,d,None,()
    for add in ('Фонарь погас.', 'Почтальон принёс бандероль.', 'Туман исчез.'):
        d='Мост открыли.'
        a=d+' '+add
        yield 'append',a,d,None,((len(d)+1,len(a)-1,'unsupported_addition'),)
    for add in ('Светлый зал.', 'Справочных сведений нет.', 'Молочный шоколад.', 'Информация о посылке отсутствует.', 'Мост восстановят?'):
        d='Мост открыли.'
        a=d+' '+add
        yield 'defer',a,d,None,None
    for minus in ('−','-'):
        a='Термометр показывает '+minus+'19 °C.'
        i=a.index(minus)
        yield 'signed',a,a.replace(minus,''),[],((i,i+2,'number'),)
    a='Оператор принял 43 заявки. Терминал открыт.'
    d='Оператор принял 42 заявки. Терминал открыт при наличии ключа.'
    i=a.index('43')
    yield 'join',a,d,[(i,i+1,'number')],((i,i+1,'number'),(a.index('Терминал'),len(a)-1,'omission'))

    for a,d in [('Нина описала картину.','Картину описала Нина.'),
                ('Никто не проверял мотор.','Мотор проверял техник.'),
                ('Всех пригласили на сцену.','Некоторых попросили на сцену.')]:
        yield 'order risk',a,d,None,None
    for who,inst in [('Ника','Никой'),('Нина','Ниной'),('Лада','Ладой')]:
        yield 'agent',who+' подписала приказ.','Приказ подписан '+inst+'.',None,()
    body='Библиотека выдаёт книги'
    for pre in ('При наличии','При условии','При подтверждении','При предъявлении','При наличии,'):
        yield 'unfinished',body,body+' '+pre,[],()
    for pre in ('При оформлении абонемента','При получении разрешения','При заполнении заявления'):
        yield 'silent intro',body,pre+' '+body.lower()+'.',[],((0,len(body)-1,'omission'),)
        yield 'standalone',body,pre+' '+body.lower()+'. '+body+'.',[],()
    for pre in ('При школе','При тёплой погоде','На празднике','При оформлении или отмене','При получении не всех справок'):
        yield 'not enough',body,pre+' '+body.lower()+'.',[],()
    for t in ('Школьники вернули тележку.','Корабль свернул налево.','Участники прыгнули в бассейн.'):
        d='Высота дерева равна 100 см.'
        main='Высота дерева равна 1 м.'
        a=main+' '+t
        yield 'converted addition',a,d,None,((len(main)+1,len(a)-1,'unsupported_addition'),)
TYPES = ('number','temporal','entity','contradiction','scope','omission','unsupported_addition')
def normalized(answer, result):
    if result is None:
        return None
    assert type(result) is list
    normalized=[]
    last=-1
    for s in result:
        assert type(s)is dict and set(s)=={'start','end','risk','confidence','type'}
        i,k,t=s['start'],s['end'],s['type']
        assert type(i) is type(k) is int and last<i<=k<len(answer)
        assert t in TYPES and type(s['risk']) in (int,float)
        assert math.isfinite(s['risk']) and 0<=s['risk']<=1 and s['risk']==s['confidence']
        last=k
        normalized.append([i,k,t])
    return normalized


def score(expected, actual):
    exact = expected==actual
    if expected is None:
        status='defer_ok' if exact else ('ambiguous_marked' if actual else 'ambiguous_supported')
    elif not expected:
        status='support_ok' if exact else ('support_deferred' if actual is None else 'false_mark')
    elif actual is None:
        status='error_deferred'
    elif not actual:
        status='error_supported'
    elif exact:
        status='error_exact'
    elif len(expected)!=len(actual):
        status='count'
    else:
        type_equal=all(x[2]==y[2] for x,y in zip(expected,actual))
        loc_equal=all(x[:2]==y[:2] for x,y in zip(expected,actual))
        status='coordinates' if type_equal else ('label' if loc_equal else 'coordinates_and_label')
    cover=None
    if expected:
        cover=bool(actual and len(expected)==len(actual) and all(
            x[2]==y[2] and 2*max(0,min(x[1],y[1])-max(x[0],y[0])+1) >= x[1]-x[0]+1
            for x,y in zip(expected,actual)))
    return dict(exact=exact,half=cover,status=status)


def main():
    assert D==Path('F:/Smarty_Chumkov_work/work/w65/clauses') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert Path(os.environ['TEMP']).drive=='F:' and sys.version.split()[0] in ('3.10.11','3.12.14')
    assert sh(D/'registration.json')=='f85935bbf807031a98673b8110a75e0a7dcdf73e718c5d8fe21242ddba3cfdfc'
    assert sh(D/'plan.md')==read(D/'registration.json')['plan']
    for rel,h in read(D/'registration.json')['inputs'].items():assert sh(U/rel)==h
    note=read(BOX.parent/'complete.json')['receipt']
    assert sh(BOX/'members.json')==note['members']
    for n,h in read(BOX/'members.json').items():assert sh(BOX/'expanded'/n)==h
    sys.path.insert(0,str(BOX/'expanded'))
    from spanver import frame65 as frame,rule53 as early,evidence34 as ev
    facts=load('facts65')
    m=load('resolve65b')
    assert m.ev is ev
    errors=[];trace=[];counts=collections.Counter()
    for i,(group,a,d,direct,expected) in enumerate([*fixtures(),*more()]):
        first=None if direct is None else [ev.span(l,h,.95,t)for l,h,t in direct]
        val=m.decide(a,d,first)
        if first is not None:assert val==m.after_direct(first,a,d)
        actual=None if val is None else tuple(tuple(t)for t in normalized(a,val))
        if actual!=expected:errors.append((i,group,actual,expected))
        counts['old' if i<498 else 'new']+=1
        trace.append(val)
    stats=collections.defaultdict(collections.Counter)
    modes=[];bad=collections.defaultdict(list)
    rows=read(U/'factcheck/oracle.json')
    assert len(rows)==99
    for t in rows:
        a,d=t['answer'],t['document']
        hit=re.search(r'[^\W\d_]+',a)
        profiles=dict(empty=[],weak=[ev.span(0,len(a)-1,.57,'unsupported_addition')],
                  strong=[ev.span(hit.start(),hit.end()-1,.95,'entity')])
        e=ev.direct(a,d)
        if e:profiles['evdirect']=copy.deepcopy(e)
        for k,raw in profiles.items():
            prior=copy.deepcopy(raw)
            direct=frame.distinct(raw,a,d)
            early_out=early._direct(raw,a,d)
            value=m.decide(a,d,direct)
            assert early_out is None or early_out==direct
            if early_out is not None:assert value==m.after_direct(early_out,a,d)
            assert prior==raw
            actual=normalized(a,value)
            state=score(t['expected'],actual)
            if not state['exact']:bad[k].append((t['id'],state['status']))
            v=stats[k]
            v['n']+=1;v['exact']+=int(state['exact'])
            v['half']+=int(bool(state['half']))
            v['pos']+=int(bool(t['expected']))
            v['early']+=int(early_out is not None)
            v['types_exact']+=int(bool(t['expected']) and state['exact'])
            v['changed']+=int(value!=direct)
            modes.append((t['id'],k,value))
    summary=dict(counts=counts,errors=len(errors),first=errors[:12],independent_now_dev=stats,misses=bad)
    print(json.dumps(dict(summary,version=sys.version.split()[0],sha=hashlib.sha256(json.dumps([trace,modes],sort_keys=True).encode()).hexdigest()),ensure_ascii=False))
    assert counts['old']==498 and counts['new']>20
    assert all(stats[k]['n']==99 for k in ['empty','weak','strong'])and stats['evdirect']['n']==45
    assert not errors
if __name__=='__main__':main()
