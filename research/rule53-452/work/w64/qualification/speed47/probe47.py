"""Predeclared invented diagnostics for the L47 technical package. No project data."""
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
def earlier(case):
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
ORIGINAL=LABELS
LABELS+=('workshop','detail','circle')
PROFILE=('inventory','unrelated','numeric','workshop','detail')
def material(n,altered):
    words=[];length=0;i=0
    actors=('Мастера по дереву','Работники библиотеки','Участники выставки','Сотрудники мастерской','Архитекторы')
    items=('лестницы','книги','экспонаты','панели','чертежи')
    while length<n:
        k=i%5
        target=items[(k+int(altered and i%4==1))%len(items)]
        adverb='накануне ' if not altered or i%3 else 'в результате '
        t=f'{actors[k]} {adverb}представили {target}. Группа получила {9+3*i+int(altered and i%4==2)} заявок на новый сезон. '
        words.append(t);length+=len(t);i+=1
    return ''.join(words)[:n]
def fixture(case):
    if case in ORIGINAL:return earlier(case)
    assert case in LABELS
    return material(50000 if case=='circle' else 1000,True),material(1000 if case=='workshop' else 50000,False)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def identity(case):
    a,d=fixture(case)
    return dict(answer=len(a),document=len(d),a=digest(a.encode()),d=digest(d.encode()))
def hashed(item):
    return digest(json.dumps(item,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf8'))
def worker():
    case,mode=sys.argv[1:]
    assert case in LABELS and mode in ('profile','measure')
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    sys.path.insert(0,os.getcwd())
    a,d=fixture(case)
    if mode=='profile':
        import cProfile
        profiler=cProfile.Profile()
    assert not any(q.startswith('spanver') for q in sys.modules)
    before=time.perf_counter_ns()
    from spanver.module import verify as imported_for_parity
    parity=time.perf_counter_ns()
    assert 'spanver.product' not in sys.modules
    if mode=='profile':profiler.enable()
    start=time.perf_counter_ns()
    from spanver.product import verify
    first=verify(a,d,backend='compact')
    end=time.perf_counter_ns()
    if mode=='profile':profiler.disable()
    first_plugin='spanver.plugin64' in sys.modules
    results=[first]
    samples=[]
    if mode=='measure':
        for i in range(5):
            begin=time.perf_counter_ns()
            value=verify(a,d,backend='compact')
            done=time.perf_counter_ns()
            samples.append(done-begin);results.append(value)
    elapsed=[]
    for value in results:elapsed.append(value['meta'].pop('elapsed_ms'))
    assert all(hashed(v)==hashed(first) for v in results)
    p=sys.modules['spanver.product']
    assert p.NAME=='TECH-XGP-196' and Path(p.__file__).resolve()==Path.cwd()/'spanver/product.py'
    assert Path(p.__cached__).is_file()
    r=first['meta']
    assert r['method']==p.NAME and r['backend']=='compact'
    if case=='circle':assert r['path'].startswith('E2-')
    else:assert r['path']=='plugin64'
    obj=dict(python=sys.version.split()[0],case=case,mode=mode,method=p.NAME,path=r['path'],input=identity(case),
        cold=end-start,including_module=end-before,module_ns=parity-before,warm=samples,max_warm=max(samples,default=None),
        median_warm=statistics.median(samples) if samples else None,elapsed_ms=elapsed,plugin=first_plugin,
        stable=True,answer=hashed(first),spans=len(first['spans']),tokens=r['tokens'],cache=digest(Path(p.__cached__).read_bytes()))
    if mode=='profile':
        def label(code):
            if isinstance(code,str):return ['builtin',0,code.split(' at 0x')[0][:140]]
            return [Path(code.co_filename).name,code.co_firstlineno,code.co_name]
        obj['profile']=[dict(label=label(v.code),calls=v.callcount,recursive=v.reccallcount,
             total_ns=round(v.totaltime*1e9),self_ns=round(v.inlinetime*1e9)) for v in profiler.getstats()]
    print(json.dumps(obj,ensure_ascii=True,separators=(',',':'),allow_nan=False))
if __name__=='__main__':worker()
