"""No timers. Report a digest of the complete stable response and exact fixture replays."""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys,zlib
def frozen(row):
    return tuple(map(frozen,row)) if type(row) is list else row
def checks(a,b):
    assert type(a)is type(b)
    count=1
    if isinstance(a,(tuple,list)):
        assert len(a)==len(b)
        for x,y in zip(a,b,strict=True):count+=checks(x,y)
    elif type(a)is dict:
        assert list(a)==list(b)
        for k in a:count+=checks(a[k],b[k])
    elif type(a)is float:assert a.hex()==b.hex()
    else:assert a==b
    return count
def examples():
    def fill(n,s):return (s*(n//len(s)+1))[:n]
    fixed=[
        ('Часы стоят на камине.','Часы стоят на камине.'),
        ('Медная фигура осталась на берегу и появилась миска с чаем.','В коридоре установлен керамический изолятор.'),
        ('Сроки не обсуждали.','Сроки обсуждали.'),
        ('Первая партия числом 43 отправлена к причалу.','Первая партия числом 42 отправлена к причалу.'),
        ('Фонарь стоил 105 рублей. Вдали шумел лес.','## 1\nФонарь стоил 190 рублей. Вечер наступил.'),
        ('🚎  На площади 24 стенда. В театр привезли 205 афиш.\r\nФонд закрыт.','🚎  На площади 10 стендов. В театр привезли 81 афишу.\r\nФонд открыт.'),
        ('На старте тридцать один участник, двое из них ушли домой.','## Ф-1\nНа старте 31 участник. Лес покрыт инеем.'),
        ('Общая сумма составила 4 219,50 рубля. Стоимость не повысилась.','Смета выросла до 5 191,50 рубля. Стоимость повысилась.'),
        ('Склад открыт круглый год, рядом находится заправка и небольшой парк.','Склад закрыт на май.'),
        ('Студенты разобрали две темы. Занятия продолжились позже.','Студенты разобрали три темы. Занятия отменили на неделю.')]
    for n,m in ((1000,1000),(4096,700),(4097,700),(30,65536),(30,65537),(110,65553),(4140,4100)):
        fixed.append((fill(n,'Звонкий сигнал пронёсся над озером. '),fill(m,'В библиотеке остались новые книги. ')))
    fixed.append((fill(4400,'🗃ĀéТест '),fill(4400,'🗃ĀéТест ')))
    return fixed
def check(app,version,cached,baseline):
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    assert sys.version.split()[0]==version
    app=app.resolve()
    root=app/'spanver'
    sys.path.insert(0,str(app))
    seen=[]
    def audit(event,args):
        if event.startswith('socket.')and event!='socket.__new__':raise AssertionError('Network')
        if event=='compile' and str(args[1]) in (str(root/'product.py'),str(root/'plugin64.py')):seen.append(Path(args[1]).name)
    sys.addaudithook(audit)
    from spanver import product as p
    assert Path(p.__file__)==root/'product.py'
    assert seen==([]if cached else ['product.py'])
    if cached:
        pyc=Path(p.__cached__).read_bytes()
        assert pyc[:8]==importlib.util.MAGIC_NUMBER+b'\x03\0\0\0'
        assert pyc[8:16]==importlib.util.source_hash((root/'product.py').read_bytes())
    assert 'spanver.plugin64'not in sys.modules and 'spanver.entry63'not in sys.modules
    data=zlib.decompress((root/'runtime64.z').read_bytes())
    end=4+int.from_bytes(data[:4],'little')
    values,keys,bind=json.loads(data[4:end])
    for i in (3,23,35,36,37,46,47,48,49,50,51,52,53,54,55,79,80,81,117,119,120,121,130):values[i]=tuple(values[i])
    for i in (30,42,43,44,110,111,113,114,116,118,122,129):values[i]=tuple(map(tuple,values[i]))
    for i in (33,38,39,40,41,45,112):values[i]=frozen(values[i])
    const=checks((tuple(values),keys,bind,data[end:]),(p._L64,p._keys64,p._binds64,p._words64))
    expected_cfg=json.loads(zlib.decompress((root/'model64.json.z').read_bytes()))
    expected_cfg['_mixture']=json.loads((root/'share_calibration.json').read_bytes())
    assets=checks(expected_cfg,p._resources())
    raw=[]
    nlong=0
    for i,(a,d) in enumerate(examples()):
        large=len(a)>4096 or len(d)>65536
        result=p.verify(a,d)
        result['meta'].pop('elapsed_ms')
        assert result['meta']['path'].startswith('E2-')==large
        if large:nlong+=1
        assert ('spanver.entry63'in sys.modules)==bool(nlong),(i,nlong)
        raw.append(result)
        if not baseline:assert 'spanver.plugin64'not in sys.modules and 'plugin64.py'not in seen
    if baseline:assert 'spanver.plugin64'in sys.modules
    else:assert p._runtime48.cache_info().currsize==1
    seen_before=seen[:]
    from spanver import plugin64 as adapter
    for a,d in examples()[:6]:
        assert adapter.infer64(d,a,expected_cfg['model'])==p._linked_plugin64().infer64(d,a,expected_cfg['model'])
    cfg=checks(expected_cfg,p._resources())
    assert cfg==assets
    def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()).hexdigest()
    return dict(python=version,cached=cached,baseline=baseline,compiler=seen_before,after_compat=seen,
        constants=const,resources=assets,cases=len(raw),long=nlong,digest=digest(raw),stable=[digest(x) for x in raw])
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1]),sys.argv[2],sys.argv[3]=='cache',sys.argv[4]=='old')))
