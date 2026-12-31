"""A point-in-time index for interrupted development. Never scans the data directory."""
from pathlib import Path
import json,os,hashlib,datetime,sys,re
W=Path(os.environ['WORK64'])
OUT=Path(os.environ['OUT64'])
F=OUT.parents[1]
assert F==Path('F:/Smarty_Chumkov_work')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def create(p,content):
    assert p.resolve()==p and OUT in p.parents
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('xb') as f:
        f.write(content.encode());f.flush();os.fsync(f.fileno())
    return sha(p)
def references(tag,panel,qa,preview):
    checks=[W/'registration.json',W/'plan.md',W/'flow64.py',W/'data64.py',Path(__file__).resolve(),
        W/'review/all64.py',W/'review/plan.md',W/'review/interval64.py',W/'review/population.json',
        W/'qualification/plan.md',W/'clients/manifest.json',W/'clients/HANDOFF.md',W/'calibration/HANDOFF.md',
        W/'calibration/m8_64.py',W/'headings/complete.json',W/'controls/control.json',W/'review'/tag/'receipt.json',
        W/'review'/tag/'recount.json',W/'review'/tag/'open-counts.csv',W/'review'/tag/'open-gaps.csv',
        W/'qualification/portable/techxm02/complete.json',W/'qualification/portable/techxp02/complete.json',
        W/'qualification/portable/techxp01/incident.json',W/'qualification/portable/techxn01/complete.json',
        W/'qualification/mock-techxm02/result.json',W/'xt/CHECKPOINT.json',W/'xt/HANDOFF.md',
        W/'xq/extract-start.json',W/'relations/r3/HANDOFF.md',W/'relations/r4/summary.json',
        W/'runtime/p3-artifacts/XP-2982/P3/standard/spanver-0.4.1.zip',
        W/'review/standings'/tag/'order.json',W/'review/standings'/tag/'order.csv',W/'review/standing64.py',F/'outputs/wave63/context.ps1']
    checks+=[W/p for p in ['posix/technical/complete.json','posix/pin.json','qualification/portable/techxx01/complete.json','qualification/portable/techxm04/complete.json','qualification/portable/techxu01/complete.json','runtime/light29/audit-a/summary.json','runtime/light31/audit-a/summary.json','edits/first20-complete.json','edits/third21-complete.json','edits/second24-complete.json','edits/adjust.py','edits/tested.json','runtime/release32/plan.md','runtime/release32/speed-input.json','runtime/release32/plan-speed.md']]
    checks+=[W/p for p in ['review/working-0290252.json','review/github-0290253.json','review/Session64.ps1','runtime/release32/engineering-speed/summary.json','runtime/release32/review-b/summary.json','runtime/release32/release32b.py','regression/manifest4.json','regression/admissions4.json','regression/HANDOFF4.md','edits/fourth30-complete.json','edits/fourth30-start.json','xgb/REPORT.md','xz/HANDOFF.md']]
    checks+=sorted((W/'qualification').glob('*.py'))
    checks+=sorted((W/'xq/local/prepare').glob('*.json'))+sorted((W/'xq/local/replay').glob('*.json'))
    checks+=[W/p for p in ['review/allnext64.py','review/panel-check64.cjs','review/panel-check/'+qa+'/complete.json',
        'review/present64.py','review/panel64.template.html','review/'+tag+'/input.json','review/QUANTILES.md',
        'qualification/portable/techxm03/complete.json','qualification/portable/techxp04/complete.json',
        'clientsnext/manifest.json','clientsnext/HANDOFF.md','calibration/code.json','runtime/RELEASE64.md',
        'regression/manifest3.json','regression/admissions3.json','regression/HANDOFF3.md','webcompat/web.py',
        'details/details64.py','details/HANDOFF.md','obligations/supplement.md','layerscheck/layers.md',
        'xtb/repair.md','xtb/repair.json','xtb/controls.json','xtb/isolation.json','xq/replay.json','xq/prepare.json']]
    checks+=sorted(p for p in (OUT/panel).rglob('*') if p.is_file())
    checks+=[W/k for k in ('qualification/freeze/R37-evidence.md','qualification/freeze/plan.md',
          'obligations/population1200.py','obligations/population1200.md','runtime/release37/README.md',
          'runtime/release37/TECHNICAL.md','runtime/release37/checks.json','runtime/release37/control-a/summary.json',
          'review/decompose/complete.json','review/decompose/README.md','qualification/port33/projections.json')]
    checks+=sorted((W/'edits').glob('*-complete.json'))+sorted((W/'edits').glob('*-start.json'))
    checks+=[p for p in (W/'regression').glob('manifest*.json') if p.name[8:-5].isdigit() and (p.parent/p.name.replace('manifest','admissions')).exists()]
    checks+=sorted((W/'regression').glob('HANDOFF*.md'))
    checks+=sorted((W/'regression').glob('admissions*.json'))
    checks+=sorted((W/'runtime/release37/control-a/inputs').glob('*.json'))
    checks+=sorted((W/'runtime/release37').glob('*.py'))
    checks+=sorted((W/'qualification/portable').glob('*/complete.json'))
    checks+=sorted((W/'qualification').glob('port*/projections.json'))
    report=W/'review'/'standings'/tag/'order.json'
    order=read(report)
    screen=read(W/'review'/'panel-check'/qa/'complete.json')
    assert screen['errors']==screen['external']==0 and screen['file']==sha(OUT/panel/'index.html')
    assert screen['metrics']['methods']==order['whole_analysis']
    if preview!='none':
        z=W/'qualification/freeze'/(preview+'.json')
        checks.append(z)
        res=read(z)
        assert res['state']=='preview' and res['mode']=='rehearsal' and res['review']==tag and res['selection']==sha(report)
        assert res['recommendation']==order['recommendation']
        for name,h in res['pinned'].items():
            assert F in (F/name).resolve().parents and sha(F/name)==h,name
            checks.append(F/name)
    for method,obj in read(W/'runtime/release37/control-a/summary.json')['methods'].items():
        info=obj['existing_zip'];dst=Path(info['path'])
        assert sha(dst)==info['sha256']
        checks.append(dst)
    for p in (W/'qualification/portable').glob('*/complete.json'):
        val=read(p)
        if val.get('rehearsal') or not val.get('n_calls_per_runtime'):continue
        assert sha(p.parent/'start.json')==val['begin']
        checks.append(p.parent/'start.json')
        for nm,d in val['reports'].items():
            f=p.parent/(nm+'.json');assert sha(f)==d;checks.append(f)
    completed=[]
    partial=[]
    for d in sorted(W.glob('x*')):
        if not (d/'plan.md').is_file():continue
        if not (d/'registration.json').is_file():continue
        checks+=sorted(d.glob('*.py'))
        checks+=[p for name in ['plan.md','registration.json','start.json','lock.json','training.json','results.json','full.json','complete.json','rechecked.json'] if (p:=d/name).is_file()]
        if (d/'complete.json').is_file():
            if (d/'full.json').is_file():checks+=sorted((d/'models').glob('*.json'))
            completed.append(d.name.upper())
        elif d.name!='xt':partial.append(d.name.upper())
    paths={}
    for p in checks:
        assert p.is_file() and p.resolve()==p and F in p.parents,p
        paths[p.relative_to(F).as_posix()]=sha(p)
    return dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),complete=completed,working=partial,pins=paths,round=tag,panel=panel,qa=qa,preview=preview)
def main():
    label=sys.argv[1]
    assert re.fullmatch(r'[a-z0-9]+',label)
    if len(sys.argv)==3:
        data=read(OUT/(label+'.json'))
        for n,h in data['pins'].items():assert sha(F/n)==h,n
        print('checkpoint verified',label,len(data['pins']));return
    assert len(sys.argv)==6
    tag,panel,qa,preview=sys.argv[2:6]
    assert all(re.fullmatch('[a-z0-9]+',n) for n in (tag,panel,qa,preview))
    assert not (W/'qualification/release-lock.json').exists()
    data=references(tag,panel,qa,preview)
    order=read(W/'review/standings'/tag/'order.json')
    metrics=read(W/'review/panel-check'/qa/'complete.json')['metrics']
    top=order['recommendation'];gate=order['threshold_0372']['primary_M_nested']
    n=len(order['families'])
    queued=sorted(set(data['complete'])-set(order['families']))
    tech=sorted(read(p)['source_model'] for p in (W/'qualification/portable').glob('*/complete.json') if 'source_model' in read(p) and not read(p).get('rehearsal') and read(p).get('n_calls_per_runtime')==2204)
    digest=create(OUT/(label+'.json'),json.dumps(data,indent=2,sort_keys=True)+'\n')
    file=OUT/(label+'.md')
    text=f"""# Как продолжить этап 64

Состояние на {data['utc']}. Работа не завершена. Это промежуточная контрольная точка. Результата новой отложенной проверки нет. Допуск и выполнение договора не подтверждены.

Базовый проект в F:/Smarty_Chumkov_work/work/repo на 735172a0af234c1379d8635ccd96041cb58d3e12. Предыдущая ветка [research/wave63-ac-checkpoint-20261227](https://github.com/Igorr112323/Smarty_Chumkov/blob/3febb69691bd4c95cabd60c2d982a89d674b4648/CONTINUE_RESEARCH.md) фиксирует этап 63. Локальный пакет восстановления 63 имеет SHA-256 a934fc45fa70fecfba4387d5443227af8695ac283c0b19effc5cca886335fe42. Этап 64 хранится на F и на GitHub не отправлен. Изменения в исходном дереве не сбрасывать.

1. Установить состояние F:/Smarty_Chumkov_work/work/w64. Проверить существование более свежих итогов и qualification/release-lock.json. При наличии блокировки, start или begin не повторять подтверждения и не заменять результат новым запуском. Разрешено завершать только непроведённые процедуры соответствующего этапа. Любое новое исследование регистрировать заранее.
2. Прочитать plan.md, review/plan.md, qualification/plan.md и планы подкаталогов до любых действий. Проверить журнал SHA. Данные проекта остаются локальными. Для разработки доступен только data64.source_train(), выделенное ядро и исходный evaluator. Запрещены доступ к финальной выборке, частным контрольным случаям, её отпечаткам, изменение или запуск CI, отправка Фонду, публикация данных. Не запускать общий pytest, он может открыть контрольные случаи. Не изменять дизайн.
3. Исходные код и результаты по каждому семейству собраны в каталоге с его именем строчными буквами. На дату записи закончены {', '.join(data['complete'])}. Незавершены {', '.join(data['working']) or 'см. журналы'}. Журнал review/{tag} фиксирует {order['whole_analysis']} вариантов, число семейств — {n}. Уже завершены за пределами этого подсчёта {', '.join(queued) or '—'}. Системы C и T содержат те же документы в разных ролях, каждая пара входит в свою T один раз для каждого разбиения. По C среди этих семейств лидирует {top['primary']}, на T при отдельном подсчёте фиксированных вариантов {order['ordered']['fixed_T'][0]}, среди вложенных {order['ordered']['nested_T'][0]}. По §11 дополнительный претендент {top['comparison'] or 'не требуется'}. Для основной группы при выборе M внутри фолдов v7 строгий F1 фрагментов равен {gate['score']}, FPR токенов равен {gate['fpr']}. Ни один из этих результатов не доказывает прохождение отложенной проверки.
4. В квалификации ориентироваться на clientsnext/HANDOFF.md, самую новую совместимую regression/HANDOFF*.md, runtime/release37/README.md или следующую подтверждённую инструкцию, calibration/HANDOFF.md и программу qualification. Пакеты с названием TECH — технические. Не выдавать их за официальную поставку. Отдельно завершить перспективные опыты, пересчёт агрегатов и блокировку выбора, утверждение конкретной сборки и одну открытую проверку по плану. Процедура для закрытой части требует отдельного разрешения владельца.

5. Первоначальный запуск XT остановила автоматическая проверка разрешений. 27 декабря в 16:47:14 UTC владелец явно разрешил длительные серии на открытом train. Запуск XT затем был допущен, но импорты остановили его до обучения. В XTB исправлен выбор функции изолированной копии и сохранён исходный план. XR, XTB и XQ завершены и сверены на двух интерпретаторах. XY, XZ и XGA–XGD также завершены в обеих версиях. 29 декабря в 03:27:54 UTC владелец после отказа автоматической проверки из-за прежнего объёма делегирования подтвердил локальные сборки и испытания новых ZIP и EXE на F. Для XGE-15 построены две совпавшие технические копии. Контроль R37 подтверждает состав, выпуск пока отсутствует. Продолжение — только зарегистрированные исследования с проверкой состояния журналов на диске. Не дублировать процессы. Полная история выше в каталогах. Разрешения на доступ к закрытой части нет.
6. Техническая P2 отказала на неполной глубине деревьев в отдельных фолдах. Инцидент воспроизведён. У исправленной P3 полное совпадение детектора на каждом из 4 408 проверенных вызовов. Проверять раздельно технические и окончательные сборки, холодное время и прогретое время. Не выдавать технические тайминги при фоновой нагрузке за квалификационные. Более новые P6 и M6 прошли переносимость на всех фолдах и обоих Python. Исторические unit-тесты технической P3 имели 64 успеха, 2 расхождения и 4 ошибки до вызова CLI. Не переносить эти выводы на полную сборку. L29, L30 и L31 проверены по координатам и сигналам на обеих версиях CPython. На Linux проверены отдельно четыре вызова CLI в изолированном госте с предыдущим P6. Правка F29 прошла синтетические проверки, её неизменность на train контролируется записями edits. Блокировка ещё не проводилась. См. также планы runtime/release32 и уже проведённый speed32 на технических сборках. Не повторять. Холодный вызов XX превышал 30 мс в 7 из 10 случаев при включении импорта продукта, прогретый в 0 из 50. Замеры основной процедуры ещё не проводились.
7. Открытые таблицы через outputs/wave64/{panel}/index.html и CSV. Проверены {metrics['rows']} срезов, {metrics['fractions']} дробей и {metrics['thresholds']} решений без сетевых запросов. Зафиксированные координаты и все планы остаются на F. До полной заморозки не открывать val или M7. Сначала сравнить все допущенные исследования и заново подготовить список SHA точных поставок.

Пакеты с переносом 2 × 2204 вызовов согласно qualification/portable, включая предыдущие технические итерации — {', '.join(tech)}. Номер предварительной ведомости {preview}. Для следующего пересчёта включить все завершённые группы, заново получить order, проверить открытый HTML и задокументировать фактическую блокировку. В каталоге qualification до этого не должно появляться release-lock.json. По документам см. obligations/population1200.md и obligations/supplement.md, по ранним контрольным замерам — layerscheck/layers.md.

Проверка {len(data['pins'])} зафиксированных файлов, без запуска моделей и открытия данных. Исполнять в PowerShell.

~~~powershell
. F:/Smarty_Chumkov_work/outputs/wave63/context.ps1
$env:WORK64 = Join-Path $fbase 'work\\w64'
$env:OUT64 = Join-Path $fbase 'outputs\\wave64'
& $py -B "$env:WORK64\\review\\checkpointF64.py" {label} verify
~~~

Контрольная сумма {label}.json равна {digest}. Это список SHA-256 имеющихся файлов, а не отдельная копия исходного корпуса. Сведения в новых итогах имеют приоритет при совпадении проверенных хешей.
"""
    result=create(file,text)
    print(label,len(data['pins']),data['complete'],data['working'],digest,result)
if __name__=='__main__':main()
