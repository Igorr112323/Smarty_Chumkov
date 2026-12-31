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
    loaded=imports.copy()
    assert 'elapsed_ms' not in result['meta']
    fingerprint=hashlib.sha256(json.dumps(result,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    # No stopwatch. Compare product structure with the original elected method.
    import importlib.util,project36 as spec
    def source(title,path,package=False):
        kw={'submodule_search_locations':[str(path.parent)]}if package else {}
        decl=importlib.util.spec_from_file_location(title,path,**kw)
        unit=importlib.util.module_from_spec(decl)
        sys.modules[title]=unit
        decl.loader.exec_module(unit)
        return unit
    source('oracle',spec.CORE['L36']/'__init__.py',True)
    from oracle import xge64 as xx, xm64 as xm
    full=json.loads(spec.FULL['L36'].read_bytes())
    raw=xx.infer64(doc,answer,full)
    agent=source('adjust',spec.EDITS)
    intervals,events=agent.adjust64(doc,answer,raw,())
    blocks=xm.lean.prepare(answer,xm.clean_document(doc))
    vectors=[v for b,w in blocks for v in xm.cost.base.channels(b['lm'],full['theta'])]
    import re
    coords=[(t.start(),t.end()-1)for t in re.finditer(r'\S+',answer)]
    risks=[p.token_risk(v)for v in vectors]
    assert len(vectors)==len(coords)
    spans=p._describe(answer,intervals,events,[x for x,y in coords],[y for x,y in coords],risks)
    assert spans==result['spans']
    assert result['meta']['tokens']==len(vectors)
    assert result['meta']['token_feature_means']==[round(sum(col)/len(vectors),10)for col in zip(*vectors)]
    assert round(sum(risks)/len(vectors),10)==result['meta']['mean_token_risk']
    share,meta=p.estimate(answer,doc,p._resources()['_mixture'])
    assert share==result['ai_share'] and all(result['meta'][k]==v for k,v in meta.items())
    print(json.dumps(dict(name=name,source_exact=True,size=[len(answer),len(doc)],raw=units,calls=calls,imports=loaded,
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
    older=json.loads(gate.b.read(HERE/'counts/work.json'))['reports']
    strip=lambda obj:[{k:v for k,v in q.items()if k!='imports'} for q in obj['L36']]
    assert strip(older)==strip(out)
    path=HERE/tag/'work.json'
    gate.b.write(path,gate.b.receipt(dict(plan=gate.b.shafile(HERE.parent/'light33/plan-operations.md'),code=gate.b.shafile(Path(__file__)),jobs=usage(),reports=out,bundles=groups)))
    print('Operations '+gate.b.shafile(path),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='run':worker(int(sys.argv[2]))
    else:
        import test36 as gate
        run(gate,sys.argv[1],gate.BUNDLES)
