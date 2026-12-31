"""Descriptive capacity test on one invented pair. No quality or selection criteria."""
from pathlib import Path
import sys,math,hashlib,json,time,statistics
if not __debug__ or not sys.flags.no_site or not sys.flags.isolated or not sys.dont_write_bytecode:
    raise RuntimeError('Use Python -I -S -B')
D=Path(__file__).resolve().parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xz')
sys.path.insert(0,str(D/'transport'))
from spanver import xz64 as rt
def exact(s):
    text=' '.join(s.split())
    assert len(text)==1000
    return text
DOC=exact("""
В небольшом музее у речного причала хранятся деревянные лодки и парусные модели.
Первую коллекцию собрал местный учитель, когда в старом эллинге заменяли крышу.
Он попросил мастеров отложить для выставки инструменты, которые раньше применяли
для обтёсывания бортов, а жители передали музею фотографии спуска на воду.
Летом посетителям предлагают рассмотреть настоящую лодку изнутри, после чего
проводят вдоль берега до места, где когда-то стояла мастерская. На её месте
устроен сад. За яблонями виден невысокий сарай. В нём команда реставраторов
подбирает подходящие способы пропитки древесины. Для сравнительных опытов
берут образцы сосны, ясеня и берёзы. На каждый образец наносят несколько
вариантов покрытия и записывают, как со временем изменяется цвет поверхности.
В дождливую погоду работы проводят под навесом. Осенью результаты помещают на
стенд в читальном зале. Учителя соседних школ готовят к этому времени рисунки
детей и небольшие заметки о ремёслах на реке. Праздник открывает оркестр.
""")
ANSWER=exact("""
Музей расположен рядом с причалом и рассказывает о том, как раньше строили суда
на берегу реки. Его история началась с инициативы школьного учителя. Когда
мастерскую ремонтировали, он договорился с плотниками о сохранении старых
инструментов. Коллекцию дополнили семейные фотографии и уменьшенные модели
парусных лодок. В тёплое время года экскурсия проходит и в помещениях, и
на открытом воздухе. Гости осматривают судно изнутри и затем идут по берегу
к фруктовому саду на месте прежней мастерской. Неподалёку от сада находится
небольшой домик, в котором специалисты следят за тем, как разные защитные покрытия
влияют на цвет дерева. Они сравнивают сосну, берёзу и ясень, каждый год публикуют
результаты своей работы в журнале и проводят осенние встречи с учителями.
На празднике можно увидеть детские рисунки и услышать выступление оркестра.
После концерта посетители выходят во двор и знакомятся с приёмами обработки древесины.
Школьники приносят домашние работы и показывают их знакомым мастерам.
""")

def read(p):return json.loads((D/p).read_bytes())
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def main():
    version=sys.version.split()[0]
    assert version in ('3.12.14','3.10.11')
    start=read('start.json')
    for path,h in start['inputs'].items():assert sha(D.parent/path)==h
    assert len(DOC)==len(ANSWER)==1000 and sha('menu.json')==start['menu']
    assert read('complete.json')['cross_version']
    lock=read('lock.json');full=read('full.json')
    assert full['lock']==sha('lock.json')
    names=[('XP',2),('XX',3),('M',lock['chosen']['M']),('preassigned',rt.menu64().index(rt.SPEED))]
    measurements=[]
    for alias,j in names:
        name='XZ-'+str(j)
        path='models/'+name+'.json'
        assert j in lock['frozen'] and sha(path)==full['models'][name]
        model=read(path)
        start_ns=time.perf_counter_ns()
        expected=rt.infer64(DOC,ANSWER,model)
        elapsed=time.perf_counter_ns()-start_ns
        for _ in range(5):assert rt.infer64(DOC,ANSWER,model)==expected
        raw=[]
        for _ in range(31):
            mark=time.perf_counter_ns()
            out=rt.infer64(DOC,ANSWER,model)
            raw.append(time.perf_counter_ns()-mark)
            assert out==expected
        assert min(raw)>0 and len(raw)==31
        row=dict(label=alias,index=j,sha256=sha(path),first_after_load_ns=elapsed,
                 warmup=5,raw_ns=raw,min_ns=min(raw),max_ns=max(raw),median_ns=statistics.median(raw),
                 sum_ns=sum(raw),count=len(raw),within_30ms=sum(t<=30000000 for t in raw))
        measurements.append(row)
        print('XZ synthetic timing',version,alias,j,'first',elapsed,'median',row['median_ns'],'max',row['max_ns'],'ns')
    result=dict(version=version,source=sha(Path(__file__)),complete=sha('complete.json'),
                scope='synthetic capacity only, shared system, not protocol timing or a selection criterion',
                chars=[len(DOC),len(ANSWER)],pair=hashlib.sha256((DOC+'\0'+ANSWER).encode()).hexdigest(),
                measurements=measurements)
    path=D/('timing-'+version+'.json')
    payload=json.dumps(result,allow_nan=False,sort_keys=True,separators=(',',':')).encode()+b'\n'
    with path.open('xb') as f:assert f.write(payload)==len(payload)
    assert path.read_bytes()==payload
if __name__=='__main__':main()
