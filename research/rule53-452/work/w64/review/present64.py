"""Aggregate-only HTML and CSV presentation. Handles approved reports, never a corpus."""
from pathlib import Path
import sys,os,re,json,itertools
D=Path(__file__).resolve().parent;W=D.parent
sys.path[:0]=[str(D),str(W)]
from flow64 import *
import all64,interval64 as ci
OUTPUT=Path(os.environ['OUT64'])
def valid(folder):
    assert folder.resolve()==folder and folder.is_relative_to(OUTPUT)
    return folder
def main(tag,out,receipt=None):
    assert re.fullmatch('round[0-9]+[a-z]?',tag) and re.fullmatch('[a-z0-9-]+',out)
    folder=D/tag
    report=valid(OUTPUT/out)
    template=D/'panel64.template.html'
    standing=D/'standings'/tag/'order.json'
    z=read(standing);r=read(folder/'receipt.json')
    assert z['review']==tag and z['receipt']==sha(folder/'receipt.json')
    assert r['replay']==sha(folder/'recount.json') and r['counts']==sha(folder/'open-counts.csv')
    assert r['gaps']==sha(folder/'open-gaps.csv')
    assert sha(standing.with_name('order.csv'))==z['csv']
    assert z['policy']==sha(D/'plan.md') and z['base']==sha(W/'plan.md')
    pins={'План открытой разработки':z['base'],'Правила сопоставления методов':z['policy'],'План квалификации':z['qualification'],
       'Квитанция сверки исходных счётчиков':z['receipt'],'Порядок по общему критерию':sha(standing),'Сводка сравниваемых методов':r['replay'],
       'Счётчики в open-counts.csv':r['counts'],'Проверка порогов в open-gaps.csv':r['gaps'],'Порядок в order.csv':z['csv']}
    methods=read(folder/'recount.json')['methods']
    ci_table={};files={}
    def dataset(sc,file,expected):
        assert sha(file)==expected
        q=read(file)
        assert sc==q['scope'] and q['n']==20000 and q['raw_coordinates'] is False
        result={k:q[k] for k in ['methods','scheme','groups','n','seed','multiplicities','order_statistics']}
        ci_table.setdefault(sc,{})[q['scheme']]=result
        files['ci/'+file.name]=file
    for name,h in r['ci'].items():dataset(name.split('-')[0],folder/'ci'/name,h)
    t={n:{s:u['folds']+[u['total']] for s,u in record['scopes'].items()} for n,record in methods.items()}
    order={q:[name for name in methods if methods[name]['kind']==q] for q in ('reference','diagnostic')}
    order['fixed']=z['ordered']['fixed_C'];order['nested']=z['ordered']['nested_T']
    refs=z['recommendation'];main=refs['primary'];other=refs['comparison']
    champion=z['ordered']['fixed_T'][0];inner=z['ordered']['nested_T'][0]
    links=[['По выбору C · '+main,'fixed',main,'v7.T'],['По итогу T · '+champion,'fixed',champion,'v7.T'],
           ['Вложенный · '+inner,'nested',inner,'v7.T'],['Сравнить с rule53','reference','ref61-rule53','v7.T'],
           ['Сравнить с Q','reference','Q-18651','v7.T']]
    if other and other!=champion:links.insert(2,['По §11 · '+other,'fixed',other,'v7.T'])
    for m in dict.fromkeys([main,champion,other]):
        if m:
            d=z['families'][m.split('-')[0]]
            pins['Модель '+m]=d['models'][m]['sha256']
            pins['Блокировка '+m]=d['selection']
    entry=['fixed',main,'v7.T']
    line='Сверено '+str(len(t))+' вариантов и контролей на 551 ответе из 533 групп документов. Выбор по C — '+main+'. На общей сводке T выше всех '+champion+'.'
    if receipt is not None:
        val=W/'qualification/open150/complete.json'
        assert sha(val)==receipt and read(val)['release']==sha(W/'qualification/release-lock.json')
        actual=read(val);candidates={};l=[]
        for n,q in actual['products'].items():
            key='val · '+n
            assert q['pairs']==150 and q['total'][0]+q['total'][2]==49
            t[key]={'val':[q['total']]};candidates[n]=key
            l.append(dict(method=n,scheme='public',part='val',fold='micro',values=q['total']))
        order['open']=sorted(candidates.values(),key=lambda k:(k!='val · '+main,k!='val · '+str(other),k))
        for n,h in actual['intervals'].items():
            dataset('val',val.parent/'ci'/n,h)
        for kind,u in ci_table.get('val',{}).items():
            u['methods']={candidates[n]:s for n,s in u['methods'].items()}
        for n in [other,main]:
            if n in candidates:links.insert(0,['val · '+n,'open',candidates[n],'val'])
        if main in candidates:entry=['open',candidates[main],'val']
        line+=' Дополнительно показаны доступные счётчики открытой проверки val на 150 парах.'
        pins['Запись открытой проверки']=receipt
        pins['Зафиксированные конфигурации']=actual['release']
        if l:
            pins['Val в val-counts.csv']=write_counts(report/'val-counts.csv',l)
            pins['Пороги в val-gaps.csv']=all64.export(report/'val-gaps.csv',({'method':z0['method'],**r0} for z0 in l for r0 in ci.targets(z0['values'])))
    assert set(itertools.chain.from_iterable(order.values()))==set(t)
    assert sum(len(q) for q in order.values())==len(t)
    counted=0
    for name,scopes in t.items():
        for s,records in scopes.items():
            assert len(records)==(1 if s=='val' else 6)
            if s!='val':
                assert list(map(sum,zip(*records[:-1],strict=True)))==records[-1]
                assert records[-1][16]+records[-1][18]==195
            for rec in records:
                assert len(rec)==25
                all64.checks(rec);counted+=1
            for stats in ci_table.get(s,{}).values():
                out=stats['methods'][name]
                for obs in ci.targets(records[-1]):
                    assert out['metrics'][obs['metric']]['point']==obs['value']
    files.update({'open-counts.csv':folder/'open-counts.csv','open-gaps.csv':folder/'open-gaps.csv',
       'order.csv':standing.with_name('order.csv'),'order.json':standing,'protocol-counts.json':folder/'receipt.json'})
    data=dict(utc=r['utc'] if not receipt else actual['utc'],headline=line,order=order,entry=entry,shortcuts=links,
              table=t,ci=ci_table,pins=pins)
    safe=jbytes(data).decode().replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    assert json.loads(safe)==data
    text=template.read_text(encoding='utf8')
    assert text.count('@@DATA@@')==1 and '<script src' not in text and 'http://' not in text and 'https://' not in text
    app=text.replace('@@DATA@@',safe)
    assert '<script src' not in app and 'document_text' not in app and 'model_output' not in app and 'pair_id' not in app
    for name,path in files.items():
        assert save_bytes(valid(report/name),path.read_bytes())==sha(path)
    h=save_bytes(report/'index.html',app.encode('utf8'))
    hashes={q.relative_to(report).as_posix():sha(q) for q in sorted(report.rglob('*')) if q.is_file() and q.name!='manifest.json'}
    sw=write_json(report/'manifest.json',dict(script=sha(Path(__file__)),source=r['replay'],template=sha(template),standing=sha(standing),
                    validation=receipt,methods=len(t),rows=counted,files=hashes))
    print('Aggregate presentation',h,sw,'methods',len(t),'slices',counted,'bytes',len(app.encode()))
if __name__=='__main__':
    assert len(sys.argv) in [3,4]
    main(*sys.argv[1:])
