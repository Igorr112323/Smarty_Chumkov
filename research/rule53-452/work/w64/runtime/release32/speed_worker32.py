"""Five predeclared, invented engineering workloads for R32. No project data."""
import sys,os,re,ast,time,statistics,json,hashlib
from pathlib import Path
def synthetic(k):
    def inventory(changed):
        return ''.join('На инвентаризации обнаружено %d ламп и %d шкафов. Комплект проверили в комнате %d. '%(
            360+i+(600 if changed else 0),20+i,50+i) for i in range(40))
    def repair(changed):
        return ''.join('Ремонт лифта занял %d часов. Бригада №%d заменила %d креплений и опломбировала датчик. '%(
            15+i,i+1,155+i+(350 if changed else 0)) for i in range(40))
    mini={'number':('Со склада вывезли 25 ламп.','Со склада вывезли 35 ламп.'),
          'negative':('Игорь не подписал документ.','Игорь подписал документ.'),
          'person':('Михаил подписал письмо.','Олег подписал письмо.'),
          'unit':('Ремонт длился 6 часов.','Ремонт длился 360 минут.')}
    if k in mini:return mini[k]
    if k=='inventory':return inventory(True)[:973],inventory(False)[:997]
    if k=='repair':return repair(True)[:1013],repair(False)[:1019]
    if k=='citation':return inventory(False)[:973],inventory(False)[:997]
    raise AssertionError(k)

LABELS=('inventory','repair','citation','unrelated','numeric')
def fixture(case):
    if case in LABELS[:3]:return synthetic(case)
    if case=='unrelated':
        answer=' '.join('В порту перестроили склад. Моряки отправились в длительный поход, а комиссия обсудила судьбу пристани.' for _ in range(11))
        document=' '.join('Сотрудники геологического общества вернулись из командировки. Образцы поступят в лабораторию в понедельник.' for _ in range(10))
        return answer[:1001],document[:1019]
    if case=='numeric':
        def text(n):
            first='Вместимость павильона '+str(n)+' мест. '
            return (first+'Для посетителей северного входа открыта комната для сдачи вещей. '*20)[:1010]
        return text(795),text(753)
    raise ValueError('Unknown case')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def identity(case):
    a,d=fixture(case)
    return dict(answer=len(a),document=len(d),a=digest(a.encode()),d=digest(d.encode()))
def worker():
    case,method=sys.argv[1:]
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    sys.path.insert(0,os.getcwd())
    answer,doc=fixture(case)
    assert all(not k.startswith('spanver') for k in sys.modules)
    before=time.perf_counter_ns()
    from spanver.module import verify as imported_for_parity
    parity=time.perf_counter_ns()
    assert 'spanver.product' not in sys.modules
    start=time.perf_counter_ns()
    from spanver.product import verify
    first=verify(answer,doc,backend='compact')
    end=time.perf_counter_ns()
    warm=[]
    results=[first]
    for _ in range(5):
        begin=time.perf_counter_ns()
        result=verify(answer,doc,backend='compact')
        done=time.perf_counter_ns()
        warm.append(done-begin)
        results.append(result)
    for value in results:value['meta'].pop('elapsed_ms')
    assert all(v==first for v in results)
    p=sys.modules['spanver.product']
    assert p.NAME=='TECH-'+method and Path(p.__file__).resolve()==Path.cwd()/'spanver/product.py'
    assert Path(p.__cached__).exists()
    factory=getattr(p,'_adjust_factory64',None) or getattr(sys.modules.get('spanver.plugin64'),'_adjust_factory64',None)
    linked=p._linked_plugin64()
    extra=getattr(linked,'_xu64',None) or getattr(linked,'_xx64',None)
    observed=dict(f29=bool(factory and factory.cache_info().currsize),extra=bool(extra and extra.cache_info().currsize))
    print(json.dumps(dict(case=case,python=sys.version.split()[0],name=p.NAME,input=identity(case),
         module_ns=parity-before,first_ns=end-start,including_module_ns=end-before,
         warm_ns=warm,median_ns=statistics.median(warm),max_ns=max(warm),n_spans=len(first['spans']),
         observed=observed,stable=True,result=digest(json.dumps(first,ensure_ascii=False,sort_keys=True,
             separators=(',',':'),allow_nan=False).encode('utf8')))))
if __name__=='__main__':worker()
