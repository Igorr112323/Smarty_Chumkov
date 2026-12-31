"""Pure operation counts of authored synthetic controls. No elapsed or profiling clocks."""
from pathlib import Path
import collections,sys,json,hashlib,random
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
def cases():
    def repeat(s,width=1000):return ((s+' ')*(width//len(s)+2))[:width]
    citation=repeat('Мастер провёл проверку на складе 🚤.\tЗатем сотрудник перекрыл воду и восстановил окна.')
    numeric=' '.join('Вагон %d вмещает %d контейнеров. Стойка исправна.'%(i,51+i) for i in range(18))
    changes=' '.join('Вагон %d вмещает %d контейнеров. Стойка исправна.'%(i,51+i+i%2) for i in range(18))
    far=repeat('Городской театр объявил конкурс для актёров нового состава. Конкурс открыт.')
    other=repeat('Синий светофор сопровождает пилота на середине разгона. Ищут место для посадки.')
    rng=random.Random(210824)
    def variable(lex):
        return ' '.join(' '.join(rng.choices(lex,k=9)).capitalize()+'.' for i in range(28))[:1000]
    alt=variable('самолёт сосед фанера схема дверь дом север тишина журнал душа стол книга вопросы'.split())
    words=variable('работа группа металл поиск товар сторож этаж малина протокол рельсы сад пальто'.split())
    mixed=repeat('Это 13 конструкций из дуба. Павел — мастер базы в поселке Вихревой.\nВыполнено за три месяца.')
    updated=repeat('Павел — мастер базы в поселке Вихревой.\nЭто 11 конструкций из дуба! Подпись поставил Игорь.')
    def gibberish():
        return variable([''.join(rng.choices('ёабвгдежзйкнорпшщхцчьюя',k=7))for i in range(300)])
    return [('copied',citation,citation),('revision',changes,numeric),('distinct',far,other),
         ('different',words,alt),('partial',updated,mixed),('chars',gibberish(),gibberish()),
         ('single','буква'*200,'слог'*250)]
def worker(i):
    import os
    root=Path.cwd().resolve()
    sys.path.insert(0,str(root))
    name,answer,doc=cases()[i]
    from spanver.module import verify as public
    units=collections.Counter()
    labels={}
    calls=collections.Counter()
    imports=collections.Counter()
    def tracer(frame,event,value):
        code=frame.f_code
        if event=='call':
            path=code.co_filename.replace('\\','/')
            if not (path.startswith('spanver/') or '/spanver/' in path):return
            label=path.split('/')[-1]+':'+code.co_name+'@'+str(code.co_firstlineno)
            calls[label]+=1
            frame.f_trace_opcodes=True
            frame.f_trace_lines=False
            labels[code]=label
            return tracer
        if event=='opcode':units[labels[code]]+=1
        return tracer
    def audit(event,args):
        if event.startswith('socket.') and event!='socket.__new__':raise AssertionError('Network attempt')
        if event=='import':imports[args[0]]+=1
    sys.addaudithook(audit)
    sys.settrace(tracer)
    from spanver import product as p
    p.validate(answer,doc)
    result=p._compact(answer,doc,p._resources())
    sys.settrace(None)
    assert 'elapsed_ms' not in result['meta']
    fingerprint=hashlib.sha256(json.dumps(result,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    print(json.dumps(dict(name=name,size=[len(answer),len(doc)],raw=units,calls=calls,imports=imports,
          counts=sum(units.values()),spans=result['meta']['n_spans'],hash=fingerprint)))
def run(gate,tag,groups,original=None):
    usage=gate.task_limits()
    out={}
    for key,(chain,sha) in groups.items():
        parts=json.loads(gate.b.read(HERE/chain/key/'selected.json'))
        assert parts['sha256']==sha
        area=HERE/parts['path']
        receipt=gate.exe.validate(area,sha)
        rows=[]
        for i in range(len(cases())):
            r=gate.run(gate.b.CPYTHONS['3.10.11'],area/'app',[str(Path(__file__).resolve()),'run',str(i)])
            name=r['name']
            assert name==cases()[i][0]
            if original:
                assert r['hash']==original[key][i]['hash']
            print(key,name,r['counts'],r['spans'],list(r['imports']),collections.Counter(r['raw']).most_common(4),flush=True)
            rows.append(r)
        out[key]=rows
    path=HERE/tag/'work.json'
    gate.b.write(path,gate.b.receipt(dict(plan=gate.b.shafile(HERE/'plan-operations.md'),code=gate.b.shafile(Path(__file__)),jobs=usage(),reports=out,bundles=groups)))
    print('Operations '+gate.b.shafile(path),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='run':worker(int(sys.argv[2]))
    else:
        import test as gate
        run(gate,sys.argv[1],gate.BUNDLES)
