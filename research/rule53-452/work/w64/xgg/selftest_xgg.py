"""Isolated synthetic tests. The only real input is an allowed numeric XGD control."""
from pathlib import Path
import sys,json,hashlib,math
D=Path(__file__).resolve().parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgg')
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
sys.path.insert(0,str(D/'core'))
from spanver import xgg64 as gg
from spanver import xgd64 as gd

def cases():
    return [('В депо открыли выставку станков.','В павильоне можно увидеть деревообрабатывающие станки. Мастер провёл отдельное занятие.'),
      ('Пекарь замесил тесто на воде и приготовил хлеб.','Основные стадии производства хлеба.\nСначала замес, затем выпекание.'),
      ('Букет составили из семи ромашек.','Флористы предпочитают орхидеи, а работники сада — цветы у воды.'),
      ('Вдали шёл пароход.','Вдали шёл пароход.'),
      ('Библиотекарь собрал группу читателей.','Летняя встреча закончилась чтением вслух. На следующий день читатели вернутся в зал.'),
      ('Ветер усилился ночью. В городе открыли мастерскую реставрации.','Ветер усилился.\nЗатем начался ливень. Небольшую выставку рисунков посвятили мастерам.')]
def main():
    assert len(gg.menu64())==7231
    lab=D.parent/'xgd';p=lab/'models/v70.json'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==json.loads((lab/'training.json').read_bytes())['folds']['v70']['sha256']
    model=json.loads(p.read_bytes())
    model['gg']=[[800]*32,[1800]*32,
       [[[((j*13+k*5+h*7)%17-8)/200 for j in range(32)] for h in range(3)] for k in range(10)]]
    menu=gg.menu64()
    allcalls=direct=0
    assert gd.menu64()[523]==gg.GD
    for d,a in cases():
        storage=gg.prep64(d,a)
        seq,op=gg.generate64(a,storage,model)
        prof,op2=gd.generate64(a,storage,model)
        assert op2==op
        for i in (*range(8),523):
            assert gd.decide64(prof,op,gd.menu64()[i])==gg.decide64(seq,op,menu[9 if i==523 else i])
        for j,rule in enumerate(menu):
            pred=gg.decide64(seq,op,rule)
            assert all(0<=u<=v<len(a) for u,v in pred)
            if j<31 or j%127==0 or j==len(menu)-1:
                reduced=gg.active_model(model,rule)
                assert 'gg' not in reduced and 'teacher' not in reduced
                out,ch=gg.infer_features64(d,a,reduced)
                assert len(ch)==len(a.split()) and out==pred==gg.infer64(d,a,reduced)
                assert all(len(z)==5 and all(math.isfinite(v) for v in z) for z in ch)
                direct+=1
            allcalls+=1
    for d,a in [('x'*65537,'a'),('м','ы'*4097)]:
        try:gg.infer64(d,a,{})
        except ValueError as exc:assert 'E2' in str(exc)
        else:raise AssertionError('Expected explicit E2 route')
    assert not any(t in sys.modules for t in ('numpy','torch','scipy','sklearn'))
    print('XGG isolated synthetic',sys.version.split()[0],allcalls,'decisions',direct,'direct + channels',flush=True)
if __name__=='__main__':main()
