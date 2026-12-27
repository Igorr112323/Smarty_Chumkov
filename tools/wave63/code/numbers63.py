"""Render the technical review from verified kit records. Read-only inputs. Russian editorial copy."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import *
from timecheck63 import ARMS,LABELS,timing
from decimal import Decimal
def table(header,rows,right=()):
    def one(arr):
        assert len(arr)==len(header)
        return '| '+' | '.join(str(x if x is not None else '—').replace('|','\\|').replace('\n',' ') for x in arr)+' |'
    lines=[one(header),one(['---:' if i in right else '---' for i in range(len(header))])]
    lines.extend(map(one,rows))
    return '\n'.join(lines)
def number(x):return f'{x:,}'.replace(',',' ')
def bit(x):return 'Да' if x else 'Нет'
def yes(x):return {'True':'Да','False':'Нет',True:'Да',False:'Нет',None:'—','':'—'}[x]
def as_time(y):
    if y is None or y=='':return '—'
    return str(Decimal(str(y))).replace('.',',')
def rational(x):
    return str(x.numerator) if x.denominator==1 else str(x)
def signed(x):
    return ('+' if x>0 else '')+rational(x)
def up(x):return 'Да' if x else '**Нет**'
L={'coverage':'Покрытие','one':'Покрытие 1:1','iou':'Строгий IoU','tokens':'Токены','answers':'Ответы','audit':'Кандидаты'}
SHORT=['coverage','tokens','answers','tokens','answers','audit','one','iou']
METHODS=['f1']*3+['fpr']*3+['f1']*2
DTEXT=['F1 ≥ 1/2','F1 ≥ 1/2','F1 ≥ 1/2','FPR ≤ 2/5','FPR ≤ 2/5','FPR ≤ 2/5','F1 ≥ 1/2','F1 ≥ 1/2']
MEANS=['Покрытие F1','Токены F1','Ответы F1','Токены FPR','Ответы FPR','Кандидаты FPR','1:1 F1','IoU F1']
def divide(vals):
    parts=four(vals)
    return [counts(parts[level])[m] for level,m in zip(SHORT,METHODS)]
def six(vals):
    return [string(z) for z in divide(vals)[:6]]
def record(vals,level):return '/'.join('—' if j is None else str(j) for j in four(vals)[level])
def blocks(title,vals,origin):
    x=fractions(vals)
    def output(level):
        v=four(vals)[level]
        measures=[string(z) for z in counts(v).values()]
        def gate(tag):
            if level in ('one','iou'):
                return ('Да¹' if x[level+'.f1']>=Fr(1,2) else '**Нет**¹') if tag=='f1' else '—'
            gap=deviation(level+'.'+tag,x)
            return up(gap>=0) if gap is not None else '—'
        return [L[level],*v,*measures,gate('f1'),gate('fpr')]
    rows=table(['Уровень','TP','FP','FN','TN','P','R','F1','FPR','F1 ≥ 1/2','FPR ≤ 2/5'],[output(s) for s in NAMES],range(1,9))
    return f'### {title}\n\n{rows}\n\n'+origin
def differences(a,b):
    return [signed(ratio(x)-ratio(y)) for x,y in zip(divide(a),divide(b))]
def data(base):
    e=base/'evidence'
    f=read(e/'frozen.json')
    now=read(e/'function/operations/identity.json')
    slate=read(e/'slate.json')
    table_=tab.procedure(e,slate['plan_stage_order'],read(e/'validation/complete.json'),True)[0]
    return e,f,now,slate,table_
def old(ev,release,name,outside=None):
    q={r['level']:r for r in tab.get_history(ev/'history.csv') if r['release']==release and r['model']==name}
    vals=[]
    for level in NAMES:
        vals.extend(int(q[level][h]) if q[level][h] else 0 for h in ('TP','FP','FN','TN'))
    # Four requires a 25-slot vector. An absent last field is padding only.
    # It does not enter precision/recall, F1, FPR or any decision.
    vals.append(outside if outside is not None else 0)
    if outside is not None:assert check_totals(vals,351)
    else:
        assert sum(four(vals)['answers'])==351
        assert vals[0]+vals[2]==vals[4]+vals[6]==vals[8]+vals[10]==248
    return vals
def sheet(base,name):
    return list(csv.DictReader((base/'tables'/name).read_text('utf-8-sig').splitlines()))
def indicators(stats,primary,history):
    rows=[]
    labels=['v7.T','gkf.T','val']
    for scope in labels:
        meta,vals=stats[primary,scope,5]
        for ix,q in enumerate(divide(vals)):
            r=ratio(q)
            d=Fr(2,5)-r if METHODS[ix]=='fpr' else r-Fr(1,2)
            rows.append([scope,MEANS[ix],DTEXT[ix],record(vals,SHORT[ix]),string(q),signed(d),up(d>=0)])
    for scope,vals in history.items():
        for ix,q in enumerate(divide(vals)):
            r=ratio(q)
            d=Fr(2,5)-r if METHODS[ix]=='fpr' else r-Fr(1,2)
            rows.append([scope,MEANS[ix],DTEXT[ix],record(vals,SHORT[ix]),string(q),signed(d),up(d>=0)])
    return table(['Данные','Измерение','Порог','TP/FP/FN/TN','Дробь','Запас','Выполнено'],rows,(4,5))
def folds(stats,names):
    rows=[]
    for method in names:
        for sc in ('v7.T','gkf.T'):
            for i in range(6):
                meta,v=stats[method,sc,i]
                rows.append([method,sc,i if i<5 else 'Все',meta['option'] if i<5 else '—',meta['pairs'],*six(v),up(ok(v))])
    return table(['Вариант','Схема','Фолд','Выбор','Пар',*MEANS[:6],'D'],rows,range(2,11))
def selected_numbers(base):
    ev,f,info,slate,stat=data(base)
    main=f['primary']
    combined=f['open']['rows']
    assert combined[0]==combined[1]
    p53=old(ev,'53','rule53',19)
    p52=old(ev,'52b','rule52')
    d=['# Подсчёт по первичным матрицам',
    '''Таблицы сформированы из агрегатов в каталоге `evidence`. Исходники проверок находятся в `source/code`. Сопоставление по покрытию использует порог 2I ≥ |g| для каждого эталона g и хотя бы одного предсказания с пересечением длины I. Повторное покрытие допускается. Однозначное покрытие 1:1 и строгий IoU 1:1 — отдельные проверки чувствительности. Сведения об отрицательных кандидатах относятся к audit-candidates-v1. Вся методика со страницами приведена в [карте договора](REQUIREMENTS.md).

По каждому уровню P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN), FPR = FP/(FP+TN). При нулевом знаменателе используем нулевое значение штатного evaluator. Отсутствующее множество отрицательных объектов обозначено прочерком. Подставлять вместо TN число пар нельзя. Дроби не сокращены там, где важно показать исходные знаменатели. Для точного запаса от результата F1 вычитается порог, для FPR из порога вычитается результат. Нулевой запас проходит.

D означает три F1 по основному правилу ≥ 1/2 и три FPR ≤ 2/5. Для кандидатов в D входит FPR. Если дополнительно потребовать F1 ≥ 1/2 на этом ином множестве, выбранный вариант не пройдёт. Для P и R самостоятельных численных порогов в характеристиках 5–6 нет. Знак ¹ отмечает сопоставления для анализа чувствительности.''',
    '## Матрица исполнения',
    'Для нового варианта на отложенной части все шесть результатов отсутствуют. Строки v7.T и gkf.T относятся к открытому ядру, val — к открытому набору выбора. Строки с пометкой «архив» взяты из предыдущих отчётов. Они не описывают новую сборку.',
    indicators(stat,main,{'rule53, архив':p53,'52b · rule52, архив':p52}),
    '## Точность, полнота и знаменатели']
    for i,sc in enumerate(('v7.T','gkf.T','val')):
        meta,vals=stat[main,sc,5]
        ref=meta['reference']
        d.append(blocks(main+' · '+sc+' · '+str(meta['pairs'])+' пар',vals,
            f'Вне множества кандидатов {vals[24]}. Источник [агрегат](evidence/{ref}).'))
    d.extend(['## Контрольные варианты на тех же открытых парах',
        'Для 150 пар использованы ранее полученные координаты реальных ZIP, подтверждённые повторным подсчётом. Для T применены те же A, C и T, включая повторное обучение контроля. Наименование ref61-rule53 относится к контролю с повторным обучением на активных источниках. Равенства его весов с исторической поставкой 0.2.3 нет.'])
    for sc in ('val','v7.T','gkf.T'):
        for ref in (tab.VAL if sc=='val' else tab.REFS).values():
            meta,vals=stat[ref,sc,5]
            d.append(blocks(ref+' · '+sc+' · '+str(meta['pairs'])+' пар',vals,
                f'Вне множества кандидатов {vals[24]}. Источник [агрегат](evidence/{meta["reference"]}).'))
    d.extend(['## Прошлые измерения по 351 паре',blocks('Поставка с внешним rule53',p53,
       'Вне множества кандидатов 19 по прежнему отчёту. [Сырые счётчики](tables/history.csv), выпуск 53.'),
       blocks('Прежний вариант rule52',p52,
       'Выпуск 52b. [Сырые счётчики](tables/history.csv). Число вне множества в этих агрегатах не указано.'),
       'Арифметика проверена для всех 116 исторических строк. Перечень конфигураций, даты, исходные отчёты и дроби приведены в [истории](tables/history-results.csv). Состав прежних строк неоднороден. Отсутствующие уровни не восстановлены догадкой.',
       '## Каждый открытый фолд',
       '''Числа ниже — дроби с исходными знаменателями. Для всех строк полные матрицы, P, R, F1, FPR и число вне множества доступны в [таблице сравнений](tables/comparison.csv). В строке «Все» сначала складываются TP, FP, FN, TN, затем заново вычисляются величины. v7 и gkf состоят из тех же 551 пары. Одни и те же документы не увеличивают объём наблюдений при повторном разбиении.'''])
    for title,models in [('Фиксированная конфигурация',[main]),('Выбор на C своего фолда',[f['item']['stage']+'-nested','cross-family']),
                ('Контроли внутри фолдов',['ref61-rule53','D-P-25858','ref61-raw','ref61-p5_N'])]:
        d.extend(['### '+title,folds(stat,models)])
    d.extend(['## Внутренние M1–M6',
      'В M1 учитывается строгий IoU, в M2 и M3 — F1 токенов и ответов. Три последних строки проверяют FPR токенов, ответов и кандидатов. Набор M имеет самостоятельные пороги из протокола проекта. Порядок подбора S сохраняет D как основное чтение.'])
    rows=[]
    for sc in ('v7.T','gkf.T','val'):
        _,v=stat[main,sc,5];x=fractions(v)
        for i,(key,(op,cut)) in enumerate(TARGETS['M'].items(),1):
            level,label=key.split('.')
            actual=string(counts(four(v)[level])[label])
            gap=deviation(key,x,'M')
            rows.append([sc,'M'+str(i),L[level],op+' '+str(cut),record(v,level),actual,signed(gap),up(gap>=0)])
    d.append(table(['Данные','Пункт','Уровень','Порог','TP/FP/FN/TN','Дробь','Запас','Зачёт'],rows,(5,6)))
    d.extend(['## Синтетические испытания',
      'Однократный M7 прошли 29 из 32 пар. 32/32 соответствует полному прохождению внутреннего испытания. Положительные примеры и чистые ответы проверяются штатным предикатом. Успех по отдельной агрегированной метрике не даёт зачёт за пример. Тип в вспомогательной разметке M7 не служит критерием приёмки.'])
    m7=read(ev/'function/m7.json')
    probes=read(ev/'function/own/releases'/(main+'.json'))['metrics']['all']
    d.append(blocks('M7 · 32 пары',m7['counters'],'Источник [M7](evidence/function/m7.json). Вне множества '+str(m7['counters'][24])+'.'))
    d.append(blocks('Дополнительная диагностика · 56 пар',probes['total'],'Источник [все группы](tables/probes.csv). Вне множества '+str(probes['total'][24])+'.'))
    d.append('Полный машиночитаемый набор включает [все открытые фолды](tables/metrics.csv), [сравнение по уровням](tables/differences.csv), [процедуры выбора](tables/families.csv) и [все результаты лидеров](tables/leaders.csv). Зафиксированные сетки C доступны через `tools/exact63.py` без текста пар.')
    return '\n\n'.join(d)+'\n'
def speed(base):
    ev=base/'evidence'
    raw_rows,summary=timing(ev,base/'source')
    d=['# Быстродействие и границы применимости',
       '''Характеристика 7 пункта 4.1 приложения № 3 задаёт три ограничения. Для интерпретации с первой парой и после прогрева результаты разделены. Основным считается ZIP с режимом compact на Python 3.10.11. При проверке требования учитываем также изменённые тексты. Отдельно показываем более строгие показатели §9 проектного протокола.

Все испытания проведены последовательно на одном компьютере. На каждую пару и версию запускался новый локальный дочерний процесс. Лимиты на процесс — 220 с и 8 ГиБ. Для штатного compact таймер стартует после загрузки spanver.module и создания строк, перед импортом product и первым verify. Для rule53 в каждом вызове добавлено внешнее преобразование. У model первая загрузка включает модель. Первый вызов не включает запуск интерпретатора и подготовку строк. Системный файловый кеш не очищался. Полное время процесса со всеми повторами, пиковая память, хеши и все отдельные времена есть в [timing.csv](tables/timing.csv).

При длине 2 млн выполнялся один повтор, в остальных случаях пять. Берётся максимум прогретых вызовов. Секунды сохранены в точности в записи таймера, без округления при сравнении. Длина — максимум двух полей, каждое ограничено двумя миллионами знаков. Случай 10 000 не имеет отдельного лимита для общей длительности. Дополнительный пересчёт на 1 000 равен 1 000t / max(длина ответа, длина документа). Он приведён в виде дроби в timing.csv. Его нельзя использовать вместо прямых ограничений на 50 000 и 2 000 000. Ни один случай с тайм-аутом не засчитывается как пройденный. Испытания скорости и испытания CLI разделены.''',
       '## Сводка',
       'Обозначение «прошло» показывает число уложившихся из применимых. Последняя колонка считает тот же максимум прогретых на штатных сценариях §9 с пределами 25 мс, 0,8 с и 45 с. Дополнительный пересчёт 50 000 на 1 000 показан в исходной таблице для каждого такого вызова.']
    rows=[]
    for arm,name in zip(ARMS,LABELS,strict=True):
        def group(label,mode):return next(a for a in summary if a['group']==label and a['arm']==arm and a['timing']==mode)
        def gate(mode,tag='all'):
            x=group(tag,mode)
            return str(x['passed'])+'/'+str(x['applicable'])
        all_=group('all','cold')
        rows.append([name,str(all_['complete'])+'/'+str(all_['attempts']),gate('cold'),gate('warm'),all_['unknown'],gate('legacy','protocol6')])
    d.append(table(['Сборка','Измерено','Первый, прошло','Прогрев, прошло','Не измерено¹','§9'],rows,range(1,6)))
    d.append('¹ Только применимые сценарии с числовым пределом. Все сравнения со старой поставкой и дополнительными режимами выполнены на тех же строках по SHA-256. У дополнительных режимов шесть сценариев, у основных и прежних поставок одиннадцать. Испытания CLI и обновления выполнены дополнительно и сюда не входят.')
    for arm,name in zip(ARMS,LABELS,strict=True):
        d.append('## '+name)
        a=[r for r in raw_rows if r['arm']==arm]
        rows=[]
        for r in a:
            key=r['scenario']
            kind='§9' if r['section9'] else 'Изменённые' if r['kind']=='varied' else 'Доп.'
            flag='—' if r['limit'] is None else (yes(r['cold_pass'])+' / '+yes(r['warm_pass']) if r['valid'] else 'Нет данных')
            status='Измерено' if r['valid'] else r['validation_issue'] or r['status']
            rows.append([kind,number(r['answer_chars']),number(r['document_chars']),as_time(r['limit']),as_time(r['cold_s']),
                as_time(r['warm_median_s']),as_time(r['warm_max_s']),flag,status])
        d.append(table(['Группа','Ответ','Документ','Лимит, с','Первый, с','Медиана, с','Максимум, с','Зачёт перв. / прогрев','Состояние'],rows,range(1,7)))
        failures=[]
        for r in a:
            if r['limit'] is None:continue
            for part,col in [('Первый','cold_s'),('Максимум','warm_max_s')]:
                z=r[col]
                if z is not None and z<=r['limit']:continue
                text='Не определено' if z is None else as_time(Decimal(str(z))-Decimal(str(r['limit'])))
                failures.append([r['scenario'],part,as_time(z),as_time(r['limit']),text,r['status']])
        if failures:
            d.append('Непрошедшие и неподтверждённые строки приведены с величиной превышения в секундах.')
            d.append(table(['Идентификатор','Вызов','Время','Лимит','Превышение','Процесс'],failures,(2,3,4)))
    d.extend(['## Отдельный инженерный выбор',
        '''Сравнение base, E1 и E2 проводилось на других строках после окончательного выбора модели. Сумма медиан пяти повторов, делённых на большую длину поля в каждом из шести случаев, обозначена T. Допустимые варианты должны уменьшить T на 5% и более, сохранить побитовые результаты и не увеличить наибольшую медиану на двух коротких изменённых парах. Из допустимых вариантов берётся минимум T. Все правила закреплены до испытаний в [плане runtime](source/plans/runtime/plan.md).'''])
    scores=read(ev/'function/engineering/comparison.json')
    rows=[]
    for name in ('base','E1','E2'):
        r=scores['scores'][name]
        gain=Fr(r['relative_gain'])
        rows.append([name,r['bytes'],r['worst_short_median_ns'],f'{100*float(gain):.4f}'.replace('.',','),bit(r['equal_train'] and r['equal_dev']),
                     bit(r['qualifies']) if name!='base' else 'Точка отсчёта'])
    d.append(table(['Вариант','ZIP, байт','Короткие, нс','Выигрыш T, %','Паритет','Допуск'],rows,(1,2,3)))
    d.append('Сохранены [точные дроби и решение](evidence/function/engineering/comparison.json), [все вызовы](tables/engineering.csv) и [сверка полей и токенов](tables/engine-parity.csv). Эту серию нельзя суммировать с замерами §9. Выбор E2 не сопровождался повтором val.')
    return '\n\n'.join(d)+'\n'

