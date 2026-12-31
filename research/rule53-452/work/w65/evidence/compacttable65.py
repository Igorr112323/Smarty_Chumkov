"""Create a compact fold table, preserving all counts, thresholds and fractions in adjacent evidence."""
from evidence65 import *
import scorecard65 as card
TITLE={'coverage':'Покрытие','one':'Покрытие 1 к 1','iou':'IoU','tokens':'Токены','answers':'Ответы','audit':'Кандидаты'}
def lines(obj,method,scope,folds):
    out=[]
    for fold in folds:
        m=method,scope,fold
        gate=obj['gates'][m]
        info={'набор':scope,'фолд':fold,'метод':method,'пар':gate['pairs'],'эталонов':gate['gold'],'выдач':gate['predictions']}
        for level,name in TITLE.items():
            v=obj['counts'][m+(level,)]
            info[name+' TP FP FN TN']=' '.join(v[t]or'—'for t in ('TP','FP','FN','TN'))
            info[name+' F1']=v['F1']
            if v['FPR']:info[name+' FPR']=v['FPR']
        info.update({'вне списка':gate['outside'],'тип верно':gate['type_correct'],'сопоставлено IoU':gate['strict_tp'],
                    'ошибки D':gate['failed_D']or'нет','ошибки M1–M6':gate['failed_M']or'нет',
                    'порог 1:1':obj['checks'][m+('D1.1',)]['passed'],'порог IoU 1/2':obj['checks'][m+('D1.IoU',)]['passed'],
                    'источник SHA-256':gate['source_sha256']})
        out.append(info)
    if len(folds)>1:
        assert len(folds)==6 and folds[-1]=='micro'
        assert int(out[-1]['пар'])==sum(int(i['пар'])for i in out[:-1])==551
        for name in TITLE.values():
            c=name+' TP FP FN TN'
            v=lambda s:[0 if y=='—'else int(y)for y in s[c].split()]
            assert v(out[-1])==list(map(sum,zip(*(v(i)for i in out[:-1]),strict=True)))
    return out
def main(*args):
    validate()
    check(D/'scorecard65.py','a45b83b7d7b18c5af8417f8c4f794f730f6f7ba0b9ea9dc41205031114aafe48')
    h=card.PINS['training']
    obj=card.pack('training',h)
    val=card.pack('public',args[0]) if args else None
    folder=O/'quality'/('final-view'if args else'train-view')
    entries={}
    for k,method in [('folds','rule53-vessel-2'),('reference','rule53'),('nested','rule53-vessel-nested')]:
        rows=[]
        for scope in ('v7.T','gkf.T'):rows.extend(lines(obj,method,scope,['0','1','2','3','4','micro']))
        if val and (method,'val','micro') in val['gates']:rows.extend(lines(val,method,'val',['micro']))
        entries[k]=dict(rows=len(rows),sha256=save(folder/(k+'.csv'),table(rows)))
    report=dict(input=h,optional_public=args[0]if args else None,files=entries,script=sha(Path(__file__).resolve()),
                item_order=['TP','FP','FN','TN'],aggregate_only=True)
    print('Saved',save(folder/'folds.json',encoded(report)+b'\n'),entries['folds'])
if __name__=='__main__':main(*sys.argv[1:])
