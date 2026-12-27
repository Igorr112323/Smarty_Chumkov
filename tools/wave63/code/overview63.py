"""Prepare a deterministic numeric table from exported aggregates. Does not write a workbook."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from timecheck63 import *
def make_inputs(ev,prototype=False):
    slate=read(ev/'slate.json')
    f=read(ev/'frozen.json')
    val=read(ev/'validation/complete.json')
    stat=tab.procedure(ev,slate['plan_stage_order'],val,True)[0]
    primary=f['primary']
    dataset=[];views=[];con=[];times=[];checks=[]
    def rawrow(m,s,fold,level,data,extra,ref,total=False):
        dataset.append(dict(m=m,s=s,fold=fold,level=level,raw=data,out=extra,source=ref,sum=total))
    def append(m,scopes):
        for s in scopes:
            ids=(5,) if s=='val' else range(6)
            for i in ids:
                h,z=stat[m,s,i]
                views.append(dict(m=m,s=s,fold='Все' if i==5 else str(i),passed=ok(z)))
            for level in NAMES:
                for i in ids:
                    h,z=stat[m,s,i]
                    ref=h['reference']
                    if ref.startswith('validation/receipts/'):ref=ref.replace('validation/receipts/','validation/…/')
                    rawrow(m,s,'Все' if i==5 else str(i),level,four(z)[level],z[24] if level=='audit' else None,ref,i==5 and s!='val')
    O=('v7.T','gkf.T')
    append(primary,(*O,'val'))
    for name in (f['item']['stage']+'-nested','cross-family','ref61-rule53','D-P-25858'):
        append(name,O)
    for name,label in zip(('compact','rule53','D-P-25858'),('0.2.3','0.2.3 + rule53','0.3.0')):
        append(tab.VAL[name],['val'])
        con.append(dict(m=tab.VAL[name],s='val',label=label,n=150))
    con.append(dict(m=primary,s='val',label='0.4.0 · '+primary,n=150))
    history=tab.get_history(ev/'history.csv')
    for release,method in (('52b','rule52'),('53','rule53')):
        records={q['level']:q for q in history if q['release']==release and q['model']==method}
        m=method+' · архив'
        assert len(records)==6
        for level in NAMES:
            q=records[level]
            v=[int(q[n]) if q[n] else None for n in ('TP','FP','FN','TN')]
            rawrow(m,'351','Все',level,v,None,'history.csv · '+release+' · '+method)
        con.append(dict(m=m,s='351',label=m,n=351))
    assert len(con)==6
    def test(label,actual,source,bound=None,sign=None,unit=None,fmt=None,expr=None):
        if sign is None:result=actual
        else:
            assert sign in ('≤','≥','=') and actual is not None
            ok1={'≤':actual<=bound,'≥':actual>=bound,'=':actual==bound}[sign]
            result='Да' if ok1 else 'Нет'
        checks.append(dict(label=label,actual=actual,source=source,bound=bound,sign=sign,unit=unit,fmt=fmt,result=result,**{'from':expr}))
    test('Отложенная проверка','Нет данных','Разрешения нет. Проверка не проводилась.')
    for label,s in [('D на v7','v7.T'),('D на GroupKFold','gkf.T'),('D на val','val')]:
        pos=next(i for i,v in enumerate(views) if v['m']==primary and v['s']==s and v['fold']=='Все')
        test(label,'Да' if views[pos]['passed'] else 'Нет','Микроитог по листу «Фолды»',expr="='Фолды'!M"+str(pos+8))
    if not prototype:
        timed_results,_=timing(ev,ev.parent/'source')
        for j,x in enumerate(timed_results):
            kind='Вариации' if x['kind']=='varied' else 'Протокол' if x['section9'] else '50 тыс.'
            status='Измерено' if x['valid'] else 'Тайм-аут' if x['status']=='timeout' else 'Ошибка'
            times.append(dict(caption=x['label'],kind=kind,a=x['answer_chars'],d=x['document_chars'],limit=x['limit'],
                cold=x['cold_s'],median=x['warm_median_s'],warm=x['warm_max_s'],runs=x['repeats'],status=status))
        for col,key,label in [('J','cold_pass','Скорость, первый вызов'),('K','warm_pass','Скорость, прогрев')]:
            eligible=[r for r in timed_results if r['arm']=='compact310' and r['limit'] is not None]
            test(label,sum(1 for row in eligible if row[key]),'Лист «Скорость», лимиты ТЗ',len(eligible),'=','проверок','0',
                 f"""=COUNTIFS('Скорость'!{col}8:{col}18,"Да")""")
        product_tests(ev,test)
    else:
        for arm,label in zip(ARMS,LABELS):
            for n in range(6 if arm in ('model','lexical') else 11):
                times.append(dict(caption=label,kind='Макет',a=None,d=None,limit=None,cold=None,median=None,warm=None,runs=None,status='Без данных'))
    for n,label in (('regression','Регрессия, Python 3.10'),('children','Дочерние процессы'),('runtime','Тесты среды Python 3.12')):
        rec=read(ev/'unit'/(n+'.json'))['summary']
        test(label,rec['passed'],'unit/'+n+'.json',rec['tests'],'=','тестов','0')
    test('Минимальная комплектация','Частично','Одна машина Windows 11, не Windows 10 с 4 ГБ.')
    test('Автоматическая сборка CI','Нет данных','Локальные сборки. Workflow отключён.')
    test('Разметка и объём корпуса','Частично','audit/annotation.json и audit/open.json')
    test('Приёмка и оригинальность','Нет данных','Без обращения в Фонд или внешние сервисы.')
    return dict(main=primary,samples=dataset,views=views,contrast=con,timing=times,tests=checks)
def product_tests(ev,test):
    area=ev/'function'; op=area/'operations'
    m7=read(area/'m7.json');m8=read(area/'calibration.json')
    run=read(op/'identity.json')
    tests=m7['counts']
    test('M7, семантика',tests['passed'],'function/m7.json',tests['rows'],'=','случаев','0')
    for k,label in [('validation','M8, контрольные смеси'),('leave_one_mixture_out','M8, исключение смеси'),
                    ('leave_one_source_group_out','Исключение источника')]:
        test(label,float(Fr(m8['M8'][k]['maximum'])),'function/calibration.json',float(Fr(m8['threshold'])),'≤','ошибка','0.0000')
    vec=read(ev/'validation/receipts'/run['method']/'verified.json')['features_max']
    assert read(ev/'certificates/packages/Q.json')['checks'][run['method']]['tokens5']
    test('Пять сигналов на токен',len(vec)-1,'certificates/packages/Q.json',5,'=','сигналов','0')
    test('Вход по каждому полю',read(op/'service/exe.json')['cli']['max_chars'],'operations/service/exe.json',2000000,'≥','знаков','#,##0')
    for key,label,cut in [('zip_bytes','ZIP, применение E2',600000),('exe_bytes','EXE, применение E2',9000000),
        ('base_all_bytes','Хранение без весов',100000000),('plus_optional','С дополнительными весами',1500000000)]:
        test(label,run[key],'operations/identity.json',cut,'≤','байт','#,##0')
    test('Повторяемость EXE','Да' if run['identical'] else 'Нет','operations/unpacked040.json')
    test('ZIP и EXE, CLI и HTTP','Да' if all(read(op/'service/complete.json')['same'].values()) else 'Нет','operations/service/complete.json')
    page=read(op/'browser/complete.json')
    test('Веб-интерфейс',sum(o['no_overflow'] and o['request']==200 for o in page['observations']),
         'operations/browser/complete.json',2,'=','размера','0')
    test('Дополнительные веса','Да' if read(op/'optional/completed.json')['calls']['all_except_elapsed'] else 'Нет',
         'operations/optional/completed.json')
    test('Обновление и откат','Да' if read(op/'updates/completed.json')['all_verified'] else 'Нет','operations/updates/completed.json')

if __name__=='__main__':
    test=sys.argv[1:]==['layout']
    assert __debug__ and (test or sys.argv[1:]==['actual'])
    ev=Path(os.environ['KIT63'])/'evidence'
    data=make_inputs(ev,test)
    out=Path(os.environ['WORK63'])/'publication/book'/('layout.json' if test else 'source.json')
    blob=json.dumps(data,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2).encode()+b'\n'
    if out.exists():assert out.read_bytes()==blob
    else:
        with out.open('xb') as fp:fp.write(blob)
    print(out.name,sha(blob),[(k,len(v)) for k,v in data.items()])

