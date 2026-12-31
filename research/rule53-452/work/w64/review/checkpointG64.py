"""Local checkpoint including exact rank verifications, deployment artifacts and unsuccessful starts."""
from pathlib import Path
import sys,os,json,hashlib,datetime,collections,csv,re,io
L=Path(__file__).resolve().parent;W=L.parent;D=W/'qualification'
assert W==Path(os.environ['WORK64']) and W.drive=='F:' and __debug__
sys.path[:0]=[str(L),str(D)]
from checkpointF64 import sha,read,create,references,OUT,F
import quality_refs64 as quality
assert sha(L/'checkpointF64.py')=='d2e72890f6bd8c8066f48b5eeadd45890230211cd9dd079b2eb71d40c2b450c2'
assert sha(D/'quality_refs64.py')=='7fe279990d13adeb544f8c179a5be507232cf1e97213876cda9ec03e8182f46c'
LEVELS=['coverage','one','iou','tokens','answers','audit']
def same(pins):
    for n,h in pins.items():
        p=F/n
        assert p.resolve(strict=True)==p and F in p.parents and not p.is_symlink() and sha(p)==h,n
def mark(pins,p):quality.include(pins,p)
def linkage(tag,method):
    origin,code=method.split('-')
    r=read(W/origin.lower()/'results.json')['metrics']
    named=[a for a in csv.DictReader(io.StringIO((L/tag/'open-counts.csv').read_text(encoding='utf-8-sig'))) if a['method']==method]
    vals={(a['scheme']+'.'+a['part'],a['fold'],a['level']):a for a in named}
    assert len(vals)==len(named)==144
    compact={}
    for label in ['v7.C','gkf.C','v7.T','gkf.T']:
        v=r[label][code]
        assert len(v['folds'])==5
        assert v['total']==[sum(x) for x in zip(*v['folds'],strict=True)]
        for fold,raw in [*enumerate(v['folds']),('micro',v['total'])]:
            for i,level in enumerate(LEVELS):
                data=vals[label,str(fold),level]
                signed=[int(data[t] or 0) for t in ('TP','FP','FN','TN')]
                assert signed==raw[4*i:4*i+4]
                if i<3:assert data['TN']==data['fpr']==''
                if i==5:assert int(data['outside'])==raw[24]
        compact[label]=[vals[label,'micro',k]['f1'] for k in LEVELS[:5]]+[vals[label,'micro',k]['fpr'] for k in LEVELS[3:]]+[data['pass_D'],data['pass_M1_M6']]
    return compact
def snapshot(tag,panel,qa,preview,extensions):
    assert not (D/'release-lock.json').exists()
    data=references(tag,panel,qa,preview)
    pins=data['pins']
    extra=quality.collect(pins,tag,extensions)
    order=read(L/'standings'/tag/'order.json')
    assert not order['contract_held_confirmed']
    leading=order['recommendation'];method=leading['primary']
    stats=linkage(tag,method)
    after=sorted(set(data['complete'])-set(order['families']))
    for p in [Path(__file__).resolve(),L/'checkpointF64.py',L/'CONTINUE-301450.md',L/'CONTINUE-301607.md',D/'speed47/input.json',
              D/'names/plan.md',D/'names/registration.json',D/'names/initial.json',L/'retrain47/README.md']:
        mark(pins,p)
    for directory in [D/'names',D/'speed47',D/'port44',D/'port46',D/'port46b',D/'port47',L/'retrain',L/'retrain47',L/'exact']:
        for p in directory.rglob('*'):
            if p.is_file() and p.suffix in {'.py','.md','.json','.z'}:mark(pins,p)
    for d in ('light43','light44','light46','light47','release40','release45'):
        x=W/'runtime'/d
        for p in list(x.glob('*.py'))+list(x.glob('*.md'))+list(x.glob('control-*/*.json'))+list(x.glob('control-*/inputs/*.json'))+list(x.glob('*/summary.json'))+list(x.glob('edges/edge.json'))+list(x.glob('compliance/envelopes.json')):
            mark(pins,p)
    for p in (D/'freeze').glob('*.json'):mark(pins,p)
    for path in (D/'portable').glob('techg*/start.json'):
        mark(pins,path)
        item=read(path)
        for key,h in item['files'].items():
            if key.endswith('.zip') and h==item['info']['zip_sha256']:
                file=F/key
                assert sha(file)==h
                mark(pins,file)
    for fam in order['families']:
        c=W/fam.lower()
        for p in list(c.glob('*.md'))+list(c.glob('standalone*.json'))+list(c.glob('*.csv'))+list(c.glob('local/C_*.i4'))+list(c.glob('local/nestedC_*.i4')):
            mark(pins,p)
    same(pins)
    data.update(after=after,comparisons=extra,extensions=extensions,method=method,stats=stats,decisions=leading,
        frontier=order['protocol']['v7']['strict'],disjoint_reports=True,held_authorized=False,aggregate_only=True)
    return data
def table(v):
    return '\n'.join('| '+' | '.join([k]+v[k][:-2]+[('да' if x=='True' else 'нет') for x in v[k][-2:]])+' |' for k in ('v7.C','gkf.C','v7.T','gkf.T'))
def desc(data,digest,label):
    m=data['method'];q=data['comparisons'];e=q['quality_selection'];g=data['frontier'];tag=data['round'];panel=data['panel']
    after=', '.join(data['after']) or 'нет'
    active=', '.join(data['working']) or 'нет'
    return f"""# Открытая проверка на F. Промежуточное состояние

Снимок {data['utc']}. [Сводная таблица фолдов]({panel}/index.html) · [Счётчики CSV](../../work/w64/review/{tag}/open-counts.csv) · [Отбор и контрольные суммы](../../work/w64/review/standings/{tag}/order.json) · [Состояние при восстановлении](../../work/w64/review/CONTINUE-301607.md).

Среди завершённых и пересчитанных {q['family_count']} серий по двум C лидирует **{m}**. Увеличивать качество по лидерам T, подтверждениям, функциональным испытаниям или времени запрещено. Сравнительная процедура по v7.T — {g['name']}, F1 IoU {g['score']}, FPR токенов {g['token_FPR']}, фиксированное применение {g['fixed']}. Решение о сравнительном архиве — {data['decisions']['comparison'] or 'отдельный архив не требуется'}. Незавершённые серии по регистрации — {active}. Завершённые за пределами данного пересчёта — {after}.

| {m} | Покрытие | 1:1 | IoU | Токены | Ответы | FPR токенов | FPR ответов | FPR кандидатов | D | M1–M6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
{table(data['stats'])}

Каждый показатель качества до трёх FPR — F1. Схемы и роли C (выбор), T (проверка) повторно используют открытые 551 пару, каждую строку читать отдельно. Выбранный номер фиксирован по полным C, в T наблюдается зависимость от прежнего отбора. Вложенные M и S отдельно в панели. Все 144 строки выбранной модели проверены по 25 исходным числам десяти фолдов и микросумм. TN и FPR у произвольных фрагментов не определены.

Проверено {e['alternatives']} пунктов меню, {e['eligible']} допущенных внутри семейств и {e['examined']} решений точными дробями, расхождений {e['discrepancies']}. Включены {e['exact_ties']} выборов с совпавшими критериями. Проверено по {q['per_abi']} решений на двух Python без учёта исследовательской XH. Включая XH, прежняя F29 и текущая F41 каждая проверялась по {q['edits']['total']['decisions']} решениям с нулём изменений на train. Время, M7 и M8 этим не подтверждаются.

Сохранены текущие и неудачные технические попытки, в том числе проверки имён и сравнения JSON. Прежде всего проверить состояние qualification/release-lock.json и отдельных start.json перед возобновлением. Любую допустимую открытую проверку val и M7 делать только после заморозки и только один раз. Финальную выборку, хеши и журналы не открывать, CI не запускать, сторонние службы не использовать. Данные остаются на F. Не менять исходную поставку и рабочее дерево, не сбрасывать файлы. Ветка research/wave63-ac-checkpoint-20261227 хранит более раннее исследование. Подтверждения исполнения договора нет.

Число файлов в локальном перечне SHA-256 — {len(data['pins'])}. Сумма {label}.json — {digest}. Проверка не обращается к закрытой выборке.

~~~powershell
. F:/Smarty_Chumkov_work/work/w64/review/Session64.ps1
& $py -B review/checkpointG64.py {label} verify {digest}
~~~
"""
def main():
    label=sys.argv[1]
    assert re.fullmatch('checkpoint[0-9]+[a-z]?',label)
    file=OUT/(label+'.json')
    if sys.argv[2]=='verify':
        if len(sys.argv)==4:assert sha(file)==sys.argv[3]
        data=read(file);same(data['pins'])
        assert desc(data,sha(file),label)==file.with_suffix('.md').read_text('utf-8')
        print('Checkpoint verified',label,len(data['pins']),sha(file));return
    tag,panel,qa,preview,*extensions=sys.argv[2:]
    assert all(re.fullmatch('[a-z0-9]+',t) for t in sys.argv[2:])
    obj=snapshot(tag,panel,qa,preview,extensions)
    digest=create(file,json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    text=desc(read(file),digest,label)
    doc=create(file.with_suffix('.md'),text)
    print(label,len(obj['pins']),obj['method'],digest,doc)
if __name__=='__main__':main()
