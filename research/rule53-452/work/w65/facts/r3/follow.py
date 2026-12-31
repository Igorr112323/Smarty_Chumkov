"""Independent checks of the support supplied by explicit units."""
from pathlib import Path
import hashlib
import json
import os
import sys
ROOT=Path(__file__).resolve().parent
assert ROOT==Path('F:/Smarty_Chumkov_work/work/w65/facts/r3')
assert Path(os.environ['TEMP']).resolve()==ROOT/'scratch'
assert sys.flags.isolated and sys.flags.utf8_mode and sys.flags.dont_write_bytecode and sys.flags.no_site and not sys.flags.optimize
assert len(sys.argv)==3 and all(t.isalnum() for t in sys.argv[1:])
ABI=sys.version.split()[0]
assert ABI in ('3.10.11','3.12.14')
edition,tag=sys.argv[1:]
def cases():
    anchor='Осмотр завершили вечером.'
    for act,quantity,unit,scale,other in (
        ('Отмерили','девять','метров','м','см'),
        ('Налили','одиннадцать','литров','л','мл'),
        ('Взвесили','семь','граммов','г','мг'),
        ('Выждали','двадцать пять','минут','мин','сек'),
        ('Оплатили','пятнадцать','рублей','₽','€'),
        ('Перевезли','пять','тонн','т','кг'),
    ):
        one = act+' '+quantity+' '+unit+'.'
        two = act+' 12 '+scale+'.'
        low = len(act)+1
        high = low+len(quantity)-1
        for sep in (' ','\n'):
            for pre,post in [(anchor+sep,''),('',sep+anchor)]:
                yield 'paired',pre+one+post,pre+two+post,((low+len(pre),high+len(pre),'number'),)
        yield 'one',one,two,None
        yield 'other_unit',anchor+' '+one,anchor+' '+act+' 12 '+other+'.',None
        yield 'absent_unit',anchor+' '+one,anchor+' '+act+' 12.',None
        yield 'no_units',anchor+' '+act+' '+quantity+'.',anchor+' '+act+' 12.',None
        yield 'different',anchor+' '+one,anchor+' Продали 12 '+scale+'.',None
        yield 'no_context',anchor+' '+one,'Плавание возобновят летом. '+two,None
        yield 'repeat',one+' '+one,two+' '+two,None
        yield 'weak','Объём 8 л. '+one,'Объём 8 л. '+two,None
        yield 'counterpart',anchor+' '+one,anchor+' '+two+' '+one,None
def digest(b):
    return hashlib.sha256(b).hexdigest()
def main():
    reg=(ROOT/edition/'registration.json').read_bytes()
    conf=json.loads(reg)
    assert conf['sha']['follow.py']==digest(Path(__file__).read_bytes())
    src=(ROOT/edition/'facts65.py').read_bytes()
    assert conf['sha'][edition+'/facts65.py']==digest(src)
    space={'__name__':'facts65'}
    exec(compile(src,'facts65.py','exec'),space)
    errors=[]
    expected=[]
    observed=[]
    for i,(test,a,d,want) in enumerate(cases()):
        expected.append((test,want))
        try:
            got=space['evidence'](a,d)
            assert got==space['evidence'](a,d)
            observed.append((test,got))
            if got!=want:errors.append((i,test,want,got))
        except Exception as e:errors.append((i,test,type(e).__name__,str(e)))
    def canon(x):
        return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf8')
    report=dict(count=len(expected),match=len(expected)-len(errors),source=digest(src),
                input=digest(reg),failures=errors,expected=digest(canon(expected)),
                actual=digest(canon(observed)),synthetic=True)
    data=canon(report)+b'\n'
    with (ROOT/'runs'/tag/ABI/'additional.json').open('xb')as f:
        f.write(data)
    print('follow',ABI,digest(data),len(expected),len(errors),errors[:3])
    return int(bool(errors))
if __name__=='__main__':raise SystemExit(main())
