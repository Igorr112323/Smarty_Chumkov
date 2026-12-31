"""Assemble a local interactive report from frozen tables. No corpus or model is opened."""
from pathlib import Path
from fractions import Fraction as Q
from decimal import Decimal as D
from html import escape
import csv,hashlib,sys,io,json,math,os,re
BASE=Path(__file__).resolve().parent
F=BASE.parents[2]
Z=F/'outputs/wave67'
T=F/'outputs/wave66'
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
assert BASE==Path('F:/Smarty_Chumkov_work/work/w67/report')and F==Path('F:/Smarty_Chumkov_work')
PUBLISHED='193388e28fd5d89e373497008f678a4646e3df037c9a76ba6fac1557cb7761d9'
TRAINED='78195c549e86af31984f306cb1683d9ec4fdce3ebb18b95560c1e5b2ea377c70'
TEMP='5c4abc261f3fbc4f4d4869396bc20c7744d413af417556fcaf6ff29a100930f7'
CONFIRM='74d1867214d9e5ed75da03c2a2fa796dfae26df06b8b5b1c4382141d232867d3'
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,sig):
    assert p.resolve(strict=True)==p and p.is_file()and p.stat().st_nlink==1
    assert BASE in p.parents or Z in p.parents or T in p.parents
    b=p.read_bytes()
    assert re.fullmatch('[0-9a-f]{64}',sig)and sha(b)==sig,p.name
    return b
def out(p,b):
    assert Z in p.parents and not p.exists()and p.resolve()==p
    with p.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
    assert checked(p,sha(b))==b
    return sha(b)
def rows(home,name,d):
    p=home/(name+'.csv')
    b=p.read_bytes()
    assert len(b)<30000000 and sha(b)in json.dumps(d)
    return list(csv.DictReader(io.StringIO(checked(p,sha(b)).decode('utf-8-sig'))))
def public():
    home=Z/'public1'
    d=json.loads(checked(home/'complete.json',PUBLISHED))
    assert d['completed']and not d['issues']and not d['held']and d['source']==CONFIRM
    return {n:rows(home,n,d)for n in ['folds','counts','targets','M7','M8','bootstrap']}
def train():
    home=T/'ordered/e1'
    d=json.loads(checked(home/'complete.json',TRAINED))
    return {n:rows(home,n,d)for n in ['folds','counts','targets']}
methods={'rule53-ordered-452':'452','fixed-all':'452','rule53':'rule53','nested-all':'nested',
             'fixed-statement':'statement','rule53-vessel-2':'vessel','raw':'raw'}
labels={'452':'452','rule53':'rule53','nested':'Вложенный выбор','statement':'statement-1','vessel':'vessel-2','raw':'До правила'}
cols=('coverage','one','iou','tokens','answers','tokens_fpr','answers_fpr','audit_fpr')
display=('Покрытие F1','1 к 1 F1','IoU F1','Токены F1','Ответы F1','Токены FPR','Ответы FPR','Кандидаты FPR')
gates='D1 1:1 IoU D2 D3 D4 D5 D6'.split()+['M'+str(i)for i in range(1,7)]
limits=[Q(1,2)]*5+[Q(2,5)]*3+[Q(11,20),Q(29,50),Q(13,20),Q(7,20),Q(3,10),Q(1,5)]
def ratio(n,d):return Q(n,d)if d else Q()
def merge(data,role):
    def ident(r):return (r['part'],r['scheme'],r['fold'],r['method'])
    c={(*ident(r),r['unit']):r for r in data['counts']}
    g={(*ident(r),r['criterion']):r for r in data['targets']}
    assert len(c)==len(data['counts']) and len(g)==len(data['targets'])
    for r in data['folds']:
        if r['part']!=role or r['method']not in methods:continue
        part=r['scheme']if role=='T'else'val'
        fold=r['fold'];name=methods[r['method']]
        unit=ident(r)
        assert part in ('v7','gkf','val')
        if role=='val':assert fold=='sum'and name in ('452','rule53') and r['pairs']=='150'
        passed={'D':0,'A':0,'M':0}
        for j,(criterion,threshold)in enumerate(zip(gates,limits,strict=True)):
            i=j if j<8 else j-6
            metric=cols[i]
            rr=g[unit+(criterion,)]
            counts=c[unit+(metric.removesuffix('_fpr'),)]
            assert rr['unit']==metric and Q(rr['threshold'])==threshold
            tp,fp,fn,tn=(int(counts[x]or'0')for x in ['TP','FP','FN','TN'])
            assert (counts['TN']=='')==(i<3)
            assert ratio(tp,tp+fp)==Q(counts['precision'])and ratio(tp,tp+fn)==Q(counts['recall'])
            n,d=(2*tp,2*tp+fp+fn)if i<5 else (fp,fp+tn)
            val=ratio(n,d);margin=val-threshold if i<5 else threshold-val
            assert val==Q(rr['value'])==Q(r[metric]) and margin==Q(rr['margin'])
            assert Q(counts['f1'if i<5 else'fpr'])==val
            need=max(0,math.ceil(d*threshold/2)-tp if i<5 else fp-math.floor(d*threshold))
            assert int(rr['passed'])==int(margin>=0)
            assert int(rr['numerator'])==n and int(rr['denominator'])==d and int(rr['needed_at_same_denominator'])==need
            typ=criterion[0]if criterion[0]in ('D','M')else'A'
            passed[typ]+=int(margin>=0)
            yield dict(part=part,fold=fold,method=name,setting=r['choice'],pairs=r['pairs'],group=typ,
                       id=criterion,metric=metric,unit=counts['unit'],condition='min'if i<5 else'max',limit=str(threshold),
                       TP=tp,FP=fp,FN=fn,TN=counts['TN'],precision=counts['precision'],recall=counts['recall'],
                       exact=str(val),numerator=n,denominator=d,pass_limit=int(margin>=0),margin=str(margin),missing=need,
                       change='add_TP'if i<5 else'remove_FP',origin='public1'if role=='val'else'../wave66/ordered/e1')
        assert passed['D']==int(r['D']) and passed['M']==int(r['M'])
def joined(pub):
    result=list(merge(pub,'val'))+list(merge(train(),'T'))
    sortkey=lambda r: (('val','v7','gkf').index(r['part']),('sum','0','1','2','3','4').index(r['fold']),list(labels).index(r['method']),gates.index(r['id']))
    result.sort(key=sortkey)
    assert len(result)==74*14 and len({sortkey(r)for r in result})==len(result)
    for method in labels:
        for scheme in ('v7','gkf'):
            for rule in gates:
                rows=[r for r in result if r['part']==scheme and r['method']==method and r['id']==rule]
                assert len(rows)==6 and rows[0]['fold']=='sum'
                for field in ['TP','FP','FN','TN','pairs']:
                    assert int(rows[0][field]or'0')==sum(int(x[field]or'0')for x in rows[1:])
    return result
def csvdata(results):
    f=io.StringIO()
    w=csv.DictWriter(f,list(results[0]),lineterminator='\n')
    w.writeheader();w.writerows(results)
    return f.getvalue().encode('utf-8-sig')
def cell(x,css=''):
    return ('<td class="'+css+'">'if css else'<td>')+escape(str(x))+'</td>'
def simple(cells):return '<tr>'+''.join(cell(x)for x in cells)+'</tr>'
def render(rows):
    for r in rows:
        part,fold,name=r['part'],r['fold'],r['method']
        metric=display[cols.index(r['metric'])]
        ident=part if part=='val'else part+(' · сумма'if fold=='sum'else ' · T'+fold)
        limit=('≥ 'if r['condition']=='min'else'≤ ')+r['limit']
        ok=r['pass_limit']
        state='good'if ok else'fail'
        change=('+'if r['condition']=='min'else'−')+str(r['missing'])+(' TP'if r['condition']=='min'else' FP')
        rule=r['id']+' · '+metric if r['group']!='A'else metric
        cells=[ident,labels[name],r['pairs'],rule,limit,r['TP'],r['FP'],r['FN'],r['TN']or'—',r['precision'],r['recall'],r['exact']]
        yield ('<tr data-part="'+part+'" data-fold="'+fold+'" data-method="'+name+'" data-group="'+r['group']+'" data-pass="'+str(ok)+'"'+
              (''if part=='val' and name=='452'else' hidden')+'>'+''.join(cell(x)for x in cells)+cell('Да'if ok else'Нет',state)+
              cell('—'if ok else change)+'</tr>')
def extra(public):
    m=public['M7'][0]
    assert (m['passed'],m['schema'],m['semantic'],m['clean_ok'],m['positive_ok'])==('14','32','14','7','7')
    assert [r['D']for r in public['folds']if r['part']=='val']==['6','6']
    assert {r['method']:r['M']for r in public['folds']if r['part']=='val'}=={'rule53':'4','rule53-ordered-452':'2'}
    table=[]
    for r in public['counts']:
        if r['part']!='M7':continue
        tag=dict(zip(('coverage','one','iou','tokens','answers','audit'),('Покрытие','1 к 1','IoU','Токены','Ответы','Кандидаты'),strict=True))
        table.append(simple([tag[r['unit']],'/'.join(r[k]or'—'for k in ['TP','FP','FN','TN']),str(Q(r['f1'])),str(Q(r['fpr'])) if r['fpr']else'—']))
    assert len(table)==6
    cal=[]
    terms={'validation':'Контроль','leave_one_mixture_out':'Без одной смеси','leave_one_source_group_out':'Без одной группы'}
    totals={r['profile']:r for r in public['M8']if r['level']=='all'and r['scope']=='mechanical'}
    for name,label in terms.items():
        r=totals[name]
        assert Q(r['maximum'])==(Q(1,20)if name=='validation'else Q()) and int(r['above'])==0
        cal.append(simple([label,r['n'],r['maximum'],r['mae'],r['above']]))
    ref={r['method']:r for r in public['folds']if r['part']=='val'}
    ranges={r['metric']:r for r in public['bootstrap']if r['method']=='rule53-ordered-452'and r['kind']=='component'}
    ci=[]
    for j,name in enumerate(cols):
        r=ranges[name];a,b=map(D,[r['delta_lower'],r['delta_upper']])
        assert int(r['draws'])==20000 and a<=0<=b
        x,y=Q(ref['rule53'][name]),Q(ref['rule53-ordered-452'][name])
        assert y-x==Q(r['delta'])
        ci.append(simple([display[j],x,y,y-x,('['+format(a,'.4f')+' … '+format(b,'.4f')+']').replace('.',','),'20 000']))
    return dict(CI=''.join(ci),SEM=''.join(table),CAL=''.join(cal))
def qa(proof):
    root=T/'engineering/h2'
    d=json.loads(checked(root/'complete.json',proof))
    checks={r['item']:r for r in rows(root,'checks',d)}
    entries=[]
    def line(title,target,actual,passed):
        entries.append('<tr>'+cell(title)+cell(target)+cell(actual)+cell('Пройдено'if passed else'Не пройдено','good'if passed else'fail')+'</tr>')
    for k,label,target in [
        ('zip_bytes','ZIP','≤ 600 000 байт'),('exe_bytes','EXE','≤ 9 000 000 байт'),
        ('clients','Клиенты ZIP и EXE','467/467'),('windows','Регрессия Windows','70/70'),
        ('cli','Дополнительные вызовы CLI','4/4'),('posix','Регрессия Linux','70/70'),
        ('abi_public','Python 3.10–3.15','288/288 + 96/96'),('carry','Перенос и откат','6/6 + 5/5')]:
        line(label,target,checks[k]['detail'],checks[k]['ok']=='1')
    log=[r for r in rows(root,'timings',d)if r['series'].startswith('compact-')]
    assert len(log)==92
    for unit,cap in [(1000,'0.03'),(50000,'1'),(2000000,'60')]:
        for part,label in [('1','§9'),('0','Доп.')]:
            for key,phase in [('first','первый'),('warm','прогретый')]:
                r=[x for x in log if int(x['max_chars'])==unit and x['phase']==key and x['section9']==part]
                if not r:continue
                t=max(D(x['seconds'])for x in r)
                assert all(D(x['limit'])==D(cap)for x in r)and (t<=D(cap))==all(x['passed']=='True'for x in r)
                line(f'{label} · {unit:,} · {phase}'.replace(',',' '),'≤ '+cap.replace('.',',')+' с',format(t,'f').replace('.',',')+' с',t<=D(cap))
    return ''.join(entries)
def create(proof=None):
    pub=public()
    r=joined(pub)
    data=csvdata(r)
    content=checked(BASE/'board.html',TEMP).decode()
    entries=extra(pub)
    choices=''.join('<option value="'+n+'">'+escape(k)+'</option>'for n,k in [*labels.items(),('all','Все методы')])
    entries.update(CONTENT=''.join(render(r)),CONF=CONFIRM,OPTIONS=choices,QA=qa(proof)if proof else'')
    for key,item in entries.items():
        token='@@'+key+'@@'
        assert content.count(token)==1,token
        content=content.replace(token,item)
    assert '@@'not in content and content.count('<tr data-part=')==len(r)
    return data,content.encode('utf-8')
def run(job,proof=None):
    assert job in ('draft','write','check')and ((not proof)==(job=='draft'))
    data,rendered=create(proof)
    if job=='write':
        out(Z/'ALL.csv',data)
        out(Z/'index.html',rendered)
    if job=='check':
        assert checked(Z/'ALL.csv',sha(data))==data
        assert checked(Z/'index.html',sha(rendered))==rendered
    print(job,sha(data),sha(rendered),len(rendered))
if __name__=='__main__':run(*sys.argv[1:])
