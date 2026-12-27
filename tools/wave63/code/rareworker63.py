"""Structural tests of numerical and regex equivalences on new synthetic inputs only."""
import random,json,hashlib,sys,os,math,struct
from pathlib import Path
sys.path.insert(0,os.getcwd())
from spanver import entry63 as runtime
assert sys.flags.isolated and sys.flags.no_site
ground=runtime._lib_ground
proof=runtime._lib_proof
scope=runtime._lib_scope
dual=runtime._lib_dual
facts=runtime._lib_facts
def clean(x):
    if isinstance(x,(tuple,list)):return tuple(map(clean,x))
    if isinstance(x,(set,frozenset)):return tuple(sorted(map(clean,x)))
    if isinstance(x,dict):return sorted((k,clean(v)) for k,v in x.items())
    return x
def packet(a):
    return json.dumps(clean(a),sort_keys=True,allow_nan=False,separators=(',',':'),ensure_ascii=False).encode('utf8')
def sentences(rng):
    options=('зарегистрирован в РФ','из-за 30 случаев','только если','не требуются','при условии','после проверки','рф',
       'увеличится','рядом с музеем','составил 10 тыс. рублей','1003 м','от 3 до 8 секунд','за вычетом','из-за отказа',
       'завершил работу','не всегда','Книга передана','выдан 10 марта','до 2023 года','после продления','дважды','г. Киров',
       'с начала июля','не может передавать','США','СПб','1\u202f200 рублей','ё','² м','произошло 90 проверок',
       'в 3 раза','требуется сдача','Поезд','может жить', 'Документ №34','не обязан','летом перешли','Раздел 43','ООН',
       '1.02.2037','\u1c80ечером','для калибровки','из-за ремонта','привело к','планируют','запрещено','без обязанности',
       'в результате','закончил','измерение 0','в следующем месяце','Санкт-Петербург','не более 8 к\u00a0м','открыли 3','срок станет больше')
    for i in range(850):
        text=rng.choice(('', '1. ', '34) ','○ ','25/11/2012 ', 'Раздел 15. '))+rng.choice((' ', ', ', ' — ', '\n')).join(rng.choices(options,k=rng.randint(1,7)))
        for v in range(5):
            s=''.join(rng.choice('0123456789') if '0'<=c<='9' else c for c in text)
            yield s
def main():
    h=hashlib.sha256()
    rng=random.Random(6395001)
    cache={}
    if hasattr(runtime,'_shape_cache'):session=runtime._shape_cache.set((set(),set(),{}))
    suite=0
    for s in sentences(rng):
        a=(scope.quantity(s),proof.flags(s),scope.directional(s,cache),facts.parse(s,cache))
        suite+=1;h.update(packet(a))
    if hasattr(runtime,'_shape_cache'):runtime._shape_cache.reset(session)
    grammar=h.hexdigest()
    s=hashlib.sha256()
    for i in range(75):
        word=['Пример','мая','.', '!...','»)', 'г.','Н.','—','сентябрь..','☀','...','™','с.','«Часы»','которая»',']', 'летом?\\','Ёлки»','...ʼ','галерея...\\','января','во!]',"и…'»","приём.'",'"','?..', '«кто?»', 'этаж.','счёт?.']
        sentence=''.join(rng.choice(word)+rng.choice((' ','   ','\n','\t','\r','\r\n','\x0b','\x1c','\u00a0','\u202f')) for _ in range(639))
        arr=list(ground._segments(sentence))
        s.update(packet(arr))
    units=hashlib.sha256()
    tails=('','ь','ы','а','ов','ок','я','е','у','ах','ам','ами','ой','и','ек','ей','ом','ях','ем','ю','у','ка','ки','на','ыы','уу','XYZ')
    words=sorted(set(scope._MONTHS)|set(scope._ABBR)|set(u for z in scope._UNITS for u in z[:2]))
    for t in words:
        for u in tails:units.update(packet((scope.month(t+u),scope.unit(t+u))))
    x=hashlib.sha256()
    count=0
    for size in (0,1,2,3,10,256,32768,281000):
        for loop in range(8):
            n=256
            p=[rng.uniform(-4.,4.) for i in range(10)]
            q=[rng.uniform(-3.,3.) for i in range(10)]
            lines=[]
            for j in range(n):
                b=tuple(rng.randrange(20) if rng.random()<.65 else 0 for _ in range(4))
                z=tuple(rng.randrange(d+1) for d in (size,*b))
                lines.append((size,*b,*z,rng.random()))
            vals=ground.channels(lines,p)
            scores=dual.ratio(lines,(q,p))
            assert len(vals)==len(scores)==n
            count+=len(vals)
            for v,r in zip(vals,scores,strict=True):x.update(struct.pack('<6d',*v,r))
    print(json.dumps(dict(version=sys.version.split()[0],sentences=suite,terms=len(words)*len(tails),
         segments=75,events=count,grammar=grammar,bounds=s.hexdigest(),units=units.hexdigest(),signals=x.hexdigest())))
if __name__=='__main__':main()
