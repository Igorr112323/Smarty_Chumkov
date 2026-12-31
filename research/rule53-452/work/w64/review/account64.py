"""Independent integer check of portable aggregate tables. No evaluator or corpus import."""
import sys,csv,collections,hashlib,json,re,itertools
from pathlib import Path
from fractions import Fraction as F
R=Path(__file__).resolve().parent;W=R.parent;BASE=W.parents[1]
assert __debug__ and W.name=='w64' and W.drive=='F:'
HIST=BASE/'outputs/wave63/tables/history-results.csv'
LEVELS=['coverage','one','iou','tokens','answers','audit']
GATES={'D1':(0,0,1,2),'D2':(3,0,1,2),'D3':(4,0,1,2),
       'D4':(3,1,2,5),'D5':(4,1,2,5),'D6':(5,1,2,5),
       'D1.1':(1,0,1,2),'D1.IoU':(2,0,1,2),
       'M1':(2,0,11,20),'M2':(3,0,29,50),'M3':(4,0,13,20),
       'M4':(3,1,7,20),'M5':(4,1,3,10),'M6':(5,1,1,5)}
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get(p):return json.loads(p.read_bytes())
def div(a,b):return F(a,b) if b else F(0)
def data(p):
    with p.open(encoding='utf-8-sig',newline='') as inp:yield from csv.DictReader(inp)
def levels(v,index):
    p,f,n,z=v[4*index:4*index+4]
    return dict(TP=p,FP=f,FN=n,TN=z if index>=3 else '',outside=v[24] if index==5 else '',
       precision=div(p,p+f),recall=div(p,p+n),f1=div(2*p,2*p+f+n),fpr=div(f,f+z) if index>=3 else '')
def score(v):
    assert len(v)==25 and all(type(i) is int and i>=0 for i in v) and not any(v[j] for j in [3,7,11])
    assert v[0]+v[2]==v[4]+v[6]==v[8]+v[10] and v[4]+v[5]==v[8]+v[9]==v[20]+v[21]+v[24]
    assert max(v[4],v[8])<=v[0] and v[1]<=min(v[5],v[9])
    rows={}
    for name,(i,cap,a,b) in GATES.items():
        p,f,n,z=v[4*i:4*i+4]
        num,den=(f,f+z) if cap else (2*p,2*p+f+n)
        assert den>0
        # Compare before conversion. A surplus of one count is a real violation.
        delta=(num*b-den*a)*(-1 if cap else 1)
        target=(den*a)//b if cap else (den*a+2*b-1)//(2*b)
        need=max(0,f-target if cap else target-p)
        assert (need==0)==(delta>=0)
        rows[name]=dict(metric=LEVELS[i]+('_FPR' if cap else '_F1'),op='<=' if cap else '>=',threshold=F(a,b),
            TP=p,FP=f,FN=n,TN=z if i>=3 else '',outside=v[24] if i==5 else '',numerator=num,denominator=den,
            value=F(num,den),gap=F(delta,b*den),passed=delta>=0,required_TP='' if cap else target,
            cap_FP=target if cap else '',missing_TP='' if cap else need,excess_FP=need if cap else '')
    return rows
def compact(rows):
    t=[rows['D'+str(j)]['gap'] for j in range(2,7)]
    z=[rows['M'+str(j)]['gap'] for j in range(1,7)]
    base=min(t+[rows['D1']['gap']])
    return dict(pass_D=base>=0,pass_if_one=min(t+[rows['D1.1']['gap']])>=0,
                pass_if_iou=min(t+[rows['D1.IoU']['gap']])>=0,pass_M1_M6=min(z)>=0,min_gap_D=base,min_gap_M=min(z))
def check(record,fields):
    for k,v in fields.items():assert record[k]==str(v),(record.get('method'),record.get('rule'),k,v,record[k])
def history():
    assert h(HIST)=='6da82ea7068d8e743892eba0129b60a2df6cde05f23cfdd66a981f74298c4d31'
    t=list(data(HIST))
    assert len(t)==116
    rule={}
    for r in t:
        p,f,n,z=(int(r[k] or 0) for k in ['TP','FP','FN','TN'])
        for name,d in [('precision',div(p,p+f)),('recall',div(p,p+n)),('f1',div(2*p,2*p+f+n)),('fpr',div(f,f+z))]:
            if r[name]:assert F(r[name])==d,(name,r['level'],r['model'])
        if r['model']=='rule53':
            assert r['release']=='53' and r['level'] not in rule
            rule[r['level']]=[p,f,n,z]
    assert set(rule)==set(LEVELS)
    # Historical CSV does not contain an outside count. Do not impute it.
    return dict(hash=h(HIST),rows=len(t),sources=len({r['source'] for r in t}),measurements=len({(r['model'],r['utc']) for r in t}),
        rule53=rule,not_a_new_measurement=True)
def verify(tag):
    assert re.fullmatch('round[0-9]+[a-z]?',tag)
    d=R/tag;z=R/'standings'/tag
    proof=get(d/'receipt.json')
    receipt=h(d/'receipt.json')
    order=get(z/'order.json')
    assert h(z/'order.csv')==order['csv'] and order['receipt']==receipt
    for file,k in [('recount.json','replay'),('open-counts.csv','counts'),('open-gaps.csv','gaps')]:
        assert h(d/file)==proof[k]
    r=get(d/'recount.json')
    assert r['n']==551 and r['groups']==533 and r['levels']==LEVELS
    assert len(r['methods'])==proof['methods']
    nc=ng=0
    counts=data(d/'open-counts.csv');gaps=data(d/'open-gaps.csv')
    micros={};panel={};byrole={}
    for method,entry in r['methods'].items():
        stages=entry['scopes']
        assert set(stages)=={'gkf.C','gkf.T','v7.C','v7.T'}
        for scope,u in stages.items():
            group,part=scope.split('.')
            for fold,vector in [*enumerate(u['folds']),('micro',u['total'])]:
                key=(method,group,part,str(fold))
                assert key not in panel
                panel[key]=(vector,entry['kind'])
            assert len(u['folds'])==5 and list(map(sum,zip(*u['folds'],strict=True)))==u['total']
            x=u['total']
            assert (x[0]+x[2],x[16]+x[18],x[17]+x[19],x[12]+x[14],x[13]+x[15])==(213,195,356,7498,13338)
    for _ in range(len(panel)):
        raw=[next(counts) for j in range(6)]
        key=tuple(raw[0][a] for a in ('method','scheme','part','fold'))
        v,kind=panel.pop(key)
        idx=dict(zip(('method','scheme','part','fold'),key))
        expected=score(v);flags=compact(expected)
        for j,(row,lvl) in enumerate(zip(raw,LEVELS,strict=True)):
            check(row,dict(**idx,level=lvl,**levels(v,j),**flags));nc+=1
        for gate,q in expected.items():
            check(next(gaps),dict(**idx,rule=gate,kind=kind,**q));ng+=1
        if key[-1]=='micro':
            m,group,part,_=key
            scope=group+'.'+part;micros.setdefault(m,{})[scope]=flags
            byrole[m]=kind
    assert not panel and next(counts,None) is None and next(gaps,None) is None
    assert nc*25==6*proof['values'] and ng==proof['targets']
    result={}
    for role in sorted(set(byrole.values()))+['all']:
        group=[rec for name,rec in micros.items() if role=='all' or byrole[name]==role]
        result[role]={'methods':len(group)}
        for mode in ['C','T','CT']:
            both=[q+'.'+p for p in mode for q in ['v7','gkf']]
            result[role][mode]={flag:sum(all(row[s][flag] for s in both) for row in group)
                  for flag in ['pass_D','pass_if_one','pass_if_iou','pass_M1_M6']}
    return dict(protocol_version='1.0.0',tag=tag,checker=h(Path(__file__)),selection=h(z/'order.json'),
        history=history(),proof=receipt,counts=nc,gaps=ng,raw_cells=proof['values'],cross_scheme=result,
        methods=proof['methods'],opened_confirmation_sets=False)
def main(tag,name):
    assert re.fullmatch('[a-z0-9-]+',name)
    p=R/'account'/(name+'.json')
    report=verify(tag)
    if not p.exists():
        p.parent.mkdir(exist_ok=True)
        with p.open('xb') as out:out.write((json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    assert get(p)==report
    print('Integer cross-check',h(p),report['counts'],report['gaps'],report['history']['measurements'],report['cross_scheme']['all'])
if __name__=='__main__':main(*sys.argv[1:])
