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
def references():
    checks=[W/'registration.json',W/'plan.md',W/'flow64.py',W/'data64.py',Path(__file__).resolve(),
        W/'review/all64.py',W/'review/plan.md',W/'review/interval64.py',W/'review/population.json',
        W/'qualification/plan.md',W/'clients/manifest.json',W/'clients/HANDOFF.md',W/'calibration/HANDOFF.md',
        W/'calibration/m8_64.py',W/'headings/complete.json',W/'controls/control.json',W/'review/round4/receipt.json',
        W/'review/round4/recount.json',W/'review/round4/open-counts.csv',W/'review/round4/open-gaps.csv',
        W/'qualification/portable/techxm02/complete.json',W/'qualification/portable/techxp02/complete.json',
        W/'qualification/portable/techxp01/incident.json',W/'qualification/portable/techxn01/complete.json',
        W/'qualification/mock-techxm02/result.json',W/'xt/CHECKPOINT.json',W/'xt/HANDOFF.md',
        W/'xq/extract-start.json',W/'relations/r3/HANDOFF.md',W/'relations/r4/summary.json',
        W/'runtime/p3-artifacts/XP-2982/P3/standard/spanver-0.4.1.zip',
        W/'review/standings/round4/order.json',W/'review/standings/round4/order.csv',W/'review/standing64.py',F/'outputs/wave63/context.ps1']
    checks+=sorted((W/'qualification').glob('*.py'))
    checks+=sorted((W/'xq/local/prepare').glob('*.json'))+sorted((W/'xq/local/replay').glob('*.json'))
    completed=[]
    partial=[]
    for d in sorted(W.glob('x?')):
        if not (d/'plan.md').is_file():continue
        checks+=sorted(d.glob('*.py'))
        checks+=[p for name in ['plan.md','registration.json','start.json','lock.json','training.json','results.json','full.json','complete.json','rechecked.json'] if (p:=d/name).is_file()]
        if (d/'complete.json').is_file():
            if (d/'full.json').is_file():checks+=sorted((d/'models').glob('*.json'))
            completed.append(d.name.upper())
        else:partial.append(d.name.upper())
    paths={}
    for p in checks:
        assert p.is_file() and p.resolve()==p and F in p.parents,p
        paths[p.relative_to(F).as_posix()]=sha(p)
    return dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),complete=completed,working=partial,pins=paths)
def main():
    label=sys.argv[1]
    assert re.fullmatch(r'[a-z0-9]+',label)
    if len(sys.argv)==3:
        data=read(OUT/(label+'.json'))
        for n,h in data['pins'].items():assert sha(F/n)==h,n
        print('checkpoint verified',label,len(data['pins']));return
    data=references()
    digest=create(OUT/(label+'.json'),json.dumps(data,indent=2,sort_keys=True)+'\n')
    file=OUT/(label+'.md')
    text=f"""# Как продолжить этап 64

Состояние на {data['utc']}. Работа не завершена. Это промежуточная контрольная точка. Результата новой отложенной проверки нет. Допуск и выполнение договора не подтверждены.

Базовый проект в F:/Smarty_Chumkov_work/work/repo на 735172a0af234c1379d8635ccd96041cb58d3e12. Предыдущая ветка [research/wave63-ac-checkpoint-20261227](https://github.com/Igorr112323/Smarty_Chumkov/blob/3febb69691bd4c95cabd60c2d982a89d674b4648/CONTINUE_RESEARCH.md) фиксирует этап 63. Локальный пакет восстановления 63 имеет SHA-256 a934fc45fa70fecfba4387d5443227af8695ac283c0b19effc5cca886335fe42. Этап 64 хранится на F и на GitHub не отправлен. Изменения в исходном дереве не сбрасывать.

1. Установить состояние F:/Smarty_Chumkov_work/work/w64. Проверить существование более свежих итогов и qualification/release-lock.json. При наличии блокировки, start или begin не повторять подтверждения и не заменять результат новым запуском. Разрешено завершать только непроведённые процедуры соответствующего этапа. Любое новое исследование регистрировать заранее.
2. Прочитать plan.md, review/plan.md, qualification/plan.md и планы подкаталогов до любых действий. Проверить журнал SHA. Данные проекта остаются локальными. Для разработки доступен только data64.source_train(), выделенное ядро и исходный evaluator. Запрещены доступ к финальной выборке, частным контрольным случаям, её отпечаткам, изменение или запуск CI, отправка Фонду, публикация данных. Не запускать общий pytest, он может открыть контрольные случаи. Не изменять дизайн.
3. Исходные код и результаты по каждому семейству собраны в каталоге с его именем строчными буквами. На дату записи закончены {', '.join(data['complete'])}. Незавершены {', '.join(data['working']) or 'см. журналы'}. Журнал review/round4 фиксирует 156 сравнений на 17 семействах. Есть указатели на новые эксперименты, которые в этот промежуточный пересчёт ещё не входят. Системы C и T содержат те же документы в разных ролях, каждая пара входит в свою T один раз. По совокупному C среди этих 17 семейств лидирует XP-2982, на T при отдельном подсчёте лучше XM-3127. Ни один из этих результатов не доказывает прохождение отложенной проверки.
4. В квалификации ориентироваться на clients/HANDOFF.md, calibration/HANDOFF.md и программу qualification. Пакеты с названием TECH — технические. Не выдавать их за официальную поставку. Отдельно завершить перспективные опыты, пересчёт агрегатов и блокировку выбора, утверждение конкретной сборки и одну открытую проверку по плану. Процедура для закрытой части требует отдельного разрешения владельца.

5. Ограничения. Автоматическая проверка разрешений остановила запуск XT 27 декабря в 16:17:12 UTC, сославшись на прежнее указание владельца не начинать новых длительных серий после AC. XT не исполнялась. Не пытаться запускать её косвенно или в обход отказа. Контрольная запись xt/CHECKPOINT.json содержит только статическую подготовку. XR имеет отдельный план, проверка качества ещё не проводилась. В XQ продолжается начатое ранее автономное извлечение признаков на train и его сверка. Статусы на этом шаге не означают завершения новых опытов. Если есть процессы, не дублировать их и проверять наличие готовых квитанций. Ни подтверждения val, ни M7 с новыми весами пока не было.
6. Техническая P2 отказала на неполной глубине деревьев в отдельных фолдах. Инцидент воспроизведён. У исправленной P3 полное совпадение детектора на каждом из 4 408 проверенных вызовов. Проверять раздельно технические и окончательные сборки, холодное время и прогретое время. Не выдавать технические тайминги при фоновой нагрузке за квалификационные.

Проверка {len(data['pins'])} зафиксированных файлов, без запуска моделей и открытия данных. Исполнять в PowerShell.

~~~powershell
. F:/Smarty_Chumkov_work/outputs/wave63/context.ps1
$env:WORK64 = Join-Path $fbase 'work\\w64'
$env:OUT64 = Join-Path $fbase 'outputs\\wave64'
& $py -B "$env:WORK64\\review\\checkpointB64.py" {label} verify
~~~

Контрольная сумма {label}.json равна {digest}. Это список SHA-256 имеющихся файлов, а не отдельная копия исходного корпуса. Сведения в новых итогах имеют приоритет при совпадении проверенных хешей.
"""
    result=create(file,text)
    print(label,len(data['pins']),data['complete'],data['working'],digest,result)
if __name__=='__main__':main()
