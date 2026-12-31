"""Own fixtures, independent of all evaluation batteries. Test only selected functions from the technical ZIP."""
import os,sys,hashlib,json,importlib.util
from pathlib import Path
D=Path(__file__).resolve().parent
U=D.parent
BOX=U/'lazy2/l2/copy-1'
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def load(name):
    path=D/(name+'.py')
    spec=importlib.util.spec_from_file_location('spanver.'+name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module
def fixtures():
    main='Галерея выдаёт пропуск'
    endings=['только при предъявлении заявки','лишь при личном визите','при наличии приглашения',
             'при условии предварительной записи','в случае одобрения','за исключением понедельника','кроме воскресенья',
             'только если охранник одобрил заявку']
    intro=['При наличии приглашения','Если посетитель записался','Только если получена заявка',
             'В случае согласия','При условии предварительной записи']
    base=['Если запись одобрена, то '+main.lower()+'.',main+', если запись одобрена.']
    base+=[main+' '+x+'.' for x in endings]
    base+=[x+', '+main.lower()+'.'for x in intro]
    for doc in base:
        for key in (main+'.',main.upper(),main.replace('ё','е')+'!',main.replace(' ','  ')):
            for before in ('','🟧 Витраж установлен.\n'):
                a=before+key
                yield ('drop',a,before+doc,None,((len(before),len(a)-1,'omission'),))
                yield ('quote',a,before+doc,[],((len(before),len(a)-1,'omission'),))
                yield ('actual',a,before+doc+' '+key,[],())
            yield ('ambiguous',key,doc+' '+main+' только при наличии письма.',[],())
    for doc in [main+' без ограничений.',main+' в октябре.',main+' только сегодня.',
                main+' только при наличии письма или кода.',main+' если захочет.',main+' только если бы окна были открыты.',
                'Возможно, '+main.lower()+' при наличии приглашения.',main+' только при наличии письма?']:
        yield ('no strong claim',main,doc,[],())
    for suffix in ['Метеорологи измерили температуру.', 'Авиаторы вылетели утром!', 'Грузовой терминал закрыт.',
                   'Скрипачи играют сонату.', 'Водолазы нашли клад.', 'Туристы отправились домой.']:
        doc='В цехе изготовили сувенир.'
        for sep in (' ','\n','\n\t'):
            a=doc+sep+suffix
            yield ('addition',a,doc,None,((len(doc+sep),len(a)-1,'unsupported_addition'),))
            a=suffix+sep+doc
            yield ('addition-first',a,doc,None,((0,len(suffix)-1,'unsupported_addition'),))
    for suffix in ['Первые попытки.', 'Нет информации о марках.', 'В цехе заработали станки.',
                   'Сапёры обследовали площадку?', 'Вероятно, самолёт вылетел.']:
        doc='В цехе изготовили сувенир.'
        yield ('decline',doc+' '+suffix,doc,None,None)
    a='Сотрудники приняли 18 заявок. Дежурство заняло 7 часов.'
    d='Сотрудники приняли 12 заявок. Дежурство заняло 4 часа.'
    yield ('two facts',a,d,None,((a.index('18'),a.index('18')+1,'number'),(a.index('7'),a.index('7'),'number')))
    x='Группа № 5 приступила к разметке.'
    yield ('direct not lost',x,'Группа № 7 приступила к разметке.',[(x.index('5'),x.index('5'),'number')],((x.index('5'),x.index('5'),'number'),))
    yield ('units','Высота опоры равна 2 м.','Высота опоры равна 200 см.',None,())
    yield ('bounded',main+'.','Слова. '*4200,None,None)
    yield ('empty','',main,None,None)
    yield ('empty',main,'',None,None)
    doc='В цехе изготовили сувенир.'
    for phrase in ('Солнце взошло.', 'Туристы пришли в лагерь.', 'Орёл улетел домой.',
                   'Чайки летели низко.', 'Ласточка прилетела весной.', 'Вдали шумела роща.',
                   'В лесу горел костёр.', 'Ремонтники осмотрели кабину.', 'Студенты сидели рядом.',
                   'Машинист прошёл проверку.', 'Поезда ушли.', 'Группа перешла реку.'):
        yield ('additional past',doc+' '+phrase,doc,None,((len(doc)+1,len(doc)+len(phrase),'unsupported_addition'),))
    for phrase in ('Новые модели.', 'Зимние метели.', 'Морские мели.', 'Цветные качели.',
                   'Долгий обмен.', 'Проверка стен.', 'Сувенир прибыл вовремя.', 'Утром в цехе горели свечи.'):
        yield ('no assertion',doc+' '+phrase,doc,None,None)
    for part in ('только при','при наличии','кроме'):
        yield ('unfinished condition','Галерея выдаёт пропуск','Галерея выдаёт пропуск '+part+'.',[],())
def main():
    assert D==Path('F:/Smarty_Chumkov_work/work/w65/meaning') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert Path(os.environ['TEMP']).drive=='F:' and sys.version.split()[0] in ('3.10.11','3.12.14')
    assert sh(BOX.parent/'complete.json')=='bd05a0f1a87756515642f38de53b8e780f926f6b28023680c58f1e0d2d7ada08'
    note=read(BOX.parent/'complete.json')['receipt']
    assert sh(BOX/'members.json')==note['members']
    for n,h in read(BOX/'members.json').items():assert sh(BOX/'expanded'/n)==h
    sys.path.insert(0,str(BOX/'expanded'))
    assert sh(D/'facts65.py')=='d128965c65f0c3f03107ef008a8dd47ba31bd9ca38e375e05b55476342eb2c0f'
    load('facts65')
    m=load('faith65b')
    assert Path(m.ev.__file__).resolve()==BOX/'expanded/spanver/evidence34.py'
    errors=[];values=[];counts={}
    for i,(group,a,d,direct,expected) in enumerate(fixtures()):
        early=None if direct is None else [m.ev.span(l,h,.95,t)for l,h,t in direct]
        val=m.decide(a,d,early)
        if direct is not None:assert val==m.after_direct(early,a,d)
        actual=None if val is None else tuple((s['start'],s['end'],s['type'])for s in val)
        if val is not None:assert all(0<=t['start']<=t['end']<len(a)and t['risk']==t['confidence'] in (.90,.95)for t in val)
        if actual!=expected:errors.append((i,group,actual,expected))
        counts[group]=counts.get(group,0)+1;values.append(val)
    print(json.dumps(dict(version=sys.version.split()[0],cases=len(values),counts=counts,sha=hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest(),errors=len(errors),first=errors[:8]),ensure_ascii=False))
    assert not errors
if __name__=='__main__':main()
