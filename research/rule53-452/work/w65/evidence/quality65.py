"""Pure post-processing of signed aggregate tables. No corpus, predictors, fits or cutoff search."""
from evidence65 import *
DIR=D
LEVELS=('coverage','one','iou','tokens','answers','audit')
METHOD='rule53-vessel-2'
NESTED='rule53-vessel-nested'
COMPARATOR='rule53'
ADR=U/'qualification/open/only'
OUT=O/'quality'
SCRIPT=Path(__file__).resolve()
TRAIN_SHA='ab0a139ff83d8f1065a444727b708540586496062efdb3e06224ecef7b4db925'
HIST=F/'outputs/wave63/tables/history-results.csv'
HIST_SHA='6da82ea7068d8e743892eba0129b60a2df6cde05f23cfdd66a981f74298c4d31'
BASE=F/'work/w64/controls/control.json'
BASE_SHA='a29c9487bbc730c8488cd71e46de24c7f1d0f3e64970a91cd5340f048bab4da3'
DIAG=(('D1','D1.1','D1.IoU','D2','D3',''),('','','','D4','D5','D6'))
PROTOCOL=(('','','M1','M2','M3',''),('','','','M4','M5','M6'))
D={'D1':Q(1,2),'D1.1':Q(1,2),'D1.IoU':Q(1,2),'D2':Q(1,2),'D3':Q(1,2),'D4':Q(2,5),'D5':Q(2,5),'D6':Q(2,5)}
M=dict(zip(['M1','M2','M3','M4','M5','M6'],map(Q,('11/20','29/50','13/20','7/20','3/10','1/5')),strict=True))
def q(n,d):return Q(n,d) if d else Q(0)
def calc(w):
    t,f,n,b=w
    return dict(precision=(t,t+f),recall=(t,t+n),F1=(2*t,2*t+f+n),FPR=((f,f+b)if b is not None else None))
def rows(method,scope,fold,source,level,w,targets=True):
    i=LEVELS.index(level)
    assert len(w)==4 and (w[3] is None)==(i<3) and all(type(x)is int and x>=0 for x in w[:3])
    assert i<3 or type(w[3])is int and w[3]>=0
    metrics=calc(w)
    result=dict(method=method,scope=scope,fold=fold,level=level,TP=w[0],FP=w[1],FN=w[2],TN=w[3],
           **{n:str(q(*pair))if pair else '' for n,pair in metrics.items()},source_sha256=source)
    comparisons=[]
    if targets:
        for on,label in enumerate(['F1','FPR']):
            for key,scale in [(DIAG[on][i],D),(PROTOCOL[on][i],M)]:
                if not key:continue
                n,d=metrics[label];observed=q(n,d);limit=scale[key]
                gap=(limit-observed)if on else (observed-limit)
                deficit=max(0,w[1]-math.floor(limit*d))if on else max(0,math.ceil(limit*d/2)-w[0])
                assert (gap>=0)==(deficit==0) or not d
                comparisons.append(dict(method=method,scope=scope,fold=fold,rule=key,level=level,measure=label,
                  TP=w[0],FP=w[1],FN=w[2],TN=w[3],numerator=n,denominator=d,value=str(observed),
                  operator='<='if on else '>=',target=str(limit),margin=str(gap),passed=gap>=0,
                  missing_tp_fixed_denominator=None if on else deficit,excess_fp=None if not on else deficit,source_sha256=source))
    return result,comparisons
def process(series,scope,fold,source,record,measure=True):
    x=record['total'];n=record['pairs'];assert len(x)==25 and sum(x[16:20])==n
    assert all(type(y)is int and y>=0 for y in x)
    assert x[0]+x[2]==x[4]+x[6]==x[8]+x[10] and x[3]==x[7]==x[11]==0
    assert x[4]+x[5]==x[8]+x[9]
    assert record.get('predicted',x[8]+x[9])==x[8]+x[9]
    if 'type_correct'in record:assert 0<=record['type_correct']<=record['type_denominator']==x[8]
    raw=[];checks=[]
    for i,level in enumerate(LEVELS):
        a=x[4*i:4*i+4]
        if i<3:a[3]=None
        obs,c=rows(series,scope,fold,source,level,a,measure)
        raw.append(obs);checks+=c
    detail=dict(method=series,scope=scope,fold=fold,pairs=n,gold=x[0]+x[2],predictions=x[8]+x[9],
        outside=x[24],type_correct=record.get('type_correct'),strict_tp=x[8],
        type_fraction=str(q(record['type_correct'],x[8])) if 'type_correct' in record and x[8] else '',source_sha256=source)
    if measure:
        statuses={y['rule']:y['passed']for y in checks}
        assert len(checks)==len(statuses)==14
        common=all(statuses['D'+str(i)]for i in range(2,7))
        passed=dict(pass_D=common and statuses['D1'],pass_if_one=common and statuses['D1.1'],
              pass_if_iou=common and statuses['D1.IoU'],pass_M1_M6=all(statuses[k]for k in M))
        if 'accept' in record:assert {k:record['accept'][k]for k in passed}==passed
        detail.update(passed)
        for k in ('D','M'):
            detail['failed_'+k]=','.join(k+str(i)for i in range(1,7)if not statuses[k+str(i)])
    else:
        detail.update(pass_D=None,pass_if_one=None,pass_if_iou=None,pass_M1_M6=None,failed_D=None,failed_M=None)
    return raw,checks,detail
def uncertainty(scope,obj,items,source):
    x=obj['methods'];out=[]
    assert x['schema']=='w65.bootstrap.1' and x['base']==COMPARATOR and all(x['checks'].values())
    assert x['totals']=={n:v['total'] for n,v in items.items()}
    for name,r in items.items():
        t=r['total']
        for i,key in enumerate(x['metrics']):
            at=(i if i<5 else i-2)*4
            label='F1' if i<5 else 'FPR'
            frac=x['points'][name][key];n,d=calc(t[at:at+4])[label]
            assert (n,d)==(frac['numerator'],frac['denominator'])
            assert q(n,d)==Q(frac['fraction'])
            for control in x['bases']:
                delta=Q(x['deltas'][control][name][key])
                assert delta==q(n,d)-Q(x['points'][control][key]['fraction'])
                for unit,seed in [('component',20261204),('pair',20261203)]:
                    row=x[unit]
                    assert row['draws']==20000 and row['seed']==seed
                    low,high=row['ci'][name][key];l,h=row['paired'][control][name][key]
                    assert 0<=low<=high<=1 and -1<=l<=h<=1
                    out.append(dict(scope=scope,method=name,metric=key,units=unit,n=row['units'],
                         draws=row['draws'],seed=seed,point=str(q(n,d)),lo=repr(low),hi=repr(high),control=control,
                         delta=str(delta),delta_lo=repr(l),delta_hi=repr(h),empty=row['zero'][name][key],source_sha256=source))
    return out
class Evidence:
    def __init__(self,name):
        self.folder=OUT/name
        self.name=name
        self.items=[];self.checks=[];self.gates=[];self.intervals=[]
    def add(self,*args):
        a,b,d=process(*args);self.items+=a;self.checks+=b;self.gates.append(d)
    def finish(self,meta):
        files={}
        for name,rows1 in [('counts',self.items),('targets',self.checks),('gates',self.gates),('intervals',self.intervals)]:
            if rows1:files[name+'.csv']=save(self.folder/(name+'.csv'),table(rows1))
        doc=dict(name=self.name,files=files,registration=REG,proofs=meta,script=sha(SCRIPT),
            tools=sha(DIR/'evidence65.py'),levels=len(self.items),comparisons=len(self.checks),
            groups=len(self.gates),intervals=len(self.intervals),final_access=False)
        print(self.name,len(self.items),len(self.checks),len(self.gates),len(self.intervals),save(self.folder/'proof.json',encoded(doc)+b'\n'))
def prior():
    h=Evidence('history')
    past=list(csv.DictReader(check(HIST,HIST_SHA).read_text(encoding='utf-8-sig').splitlines()))
    assert len(past)==116 and len(set((r['release'],r['model'])for r in past))==21 and len({r['source']for r in past})==20
    for r in past:
        name=r['release']+'/'+r['model']
        vals=[int(r[n]) if r[n] else None for n in ['TP','FP','FN','TN']]
        z,c=rows(name,'old-evaluation-aggregate','micro',HIST_SHA,r['level'],vals)
        for n in ('precision','recall','F1','FPR'):
            assert (not z[n] and not r[n.lower()]) or Q(z[n])==Q(r[n.lower()])
        h.items.append(z);h.checks+=c
    old=read(BASE,BASE_SHA)['historical_val_counts']
    for name,values in old.items():
        h.add(name,'historical-val-selection-inflated','micro',BASE_SHA,dict(pairs=150,total=values))
    h.finish(dict(evaluation_records=21,aggregate_sources=20,calculated_from=HIST_SHA,
             previous_val=BASE_SHA,historical_held_53='published aggregates only',no_current_measurement=True))
def train(family,key):
    assert family in ('vessel','extend')
    p=U/family/'a1';stat=read(p/'complete.json',key)
    assert stat['selection']==sha(p/'choice.json') and stat['train_only'] and stat['method']==family
    for a,s in stat['files'].items():check(O/family/'a1'/a,s)
    basekey=validate()['inputs']['refplay/complete.json']
    base=read(U/'refplay/complete.json',basekey)
    current=stat['methods']
    assert current[COMPARATOR]==base['methods']['ref61-rule53']
    h=Evidence('training' if family=='vessel' else 'core')
    if family=='vessel':
        assert stat['selection']=='9aa4cdfd6978cf7f1c5762ba1cc39c5d7ec35989b01ba856ad834e08c362f224'
        assert set(current)=={COMPARATOR,'rule53-vessel-1',METHOD,'rule53-vessel-before',NESTED}
    else:assert key=='dc1e8697de9b189bf2e43d6058693c58655b311111f2d483b6315d46d267d02d'
    scores=dict(current,**{'ref61-raw':base['methods']['ref61-raw']})
    for scope in ('v7.C','gkf.C','v7.T','gkf.T'):
        for name,tables in scores.items():
            item=tables[scope]
            assert [r['total']for r in item['details']]==item['folds']
            assert len(item['folds'])==5 and list(map(sum,zip(*item['folds'],strict=True)))==item['total']
            assert sum(r['pairs']for r in item['details'])==item['pairs']==551
            assert item['total'][0]+item['total'][2]==213 and item['total'][12]+item['total'][14]==7498
            assert item['total'][13]+item['total'][15]==13338
            assert item['total'][16]+item['total'][18]==195
            for i,c in [*enumerate(item['details']),('micro',item)]:
                h.add(name,scope,i,key if name in current else basekey,c)
            assert sum(x['pass_D']for x in h.gates[-6:-1])==item['passed_folds']
        if family=='vessel' and scope.endswith('.T'):
            s=scope.split('.')[0];pin=stat['bootstrap'][s]
            raw=read(p/('intervals-'+s+'.json'),pin)
            assert raw['scheme']==s and raw['part']=='T' and raw['issued']==stat['selection']
            h.intervals+=uncertainty(scope,raw,{n:v[scope]for n,v in scores.items()},pin)
    h.finish(dict(family=family,run=key,decision=stat['selection'],initial=basekey,
        training=sha(check(O/'training/verified.json',TRAIN_SHA)),bootstrap=stat.get('bootstrap',{})))
def additional(locked,entry):
    package=read(U/'qualification/release.json',locked)
    signed=read(ADR/'complete.json',entry)
    assert signed['decision']==locked and not signed['held'] and package['method']==METHOD
    assert signed['begin']==sha(ADR/'begin.json')
    h=Evidence('public')
    meta=dict(approval=signed['approval'],public_report=entry,decision=locked,
         authorized=signed['roles'],phases=signed['proofs'],issues=signed['issues'])
    if 'val'in signed['roles'] and (ADR/'val-report.json').is_file():
        pin=signed['proofs']['val']
        a=read(ADR/'val-report.json',pin)['report']
        assert a['official'] and a['pairs']==150
        items={}
        for name,d in a['methods'].items():
            assert name in (METHOD,COMPARATOR)
            item=read(ADR/('aggregate-'+name+'.json'),d['aggregate'])
            assert item['official'] and item['summary']==d['summary']
            items[name]=d['summary']
            h.add(name,'val','micro',d['aggregate'],d['summary'])
        if 'intervals'in a:
            t=read(ADR/'intervals.json',a['intervals'])
            assert t['official'] and t['part']=='val'
            h.intervals+=uncertainty('val',t,items,a['intervals'])
            meta['intervals']=a['intervals']
    if 'M7'in signed['roles'] and (ADR/'M7-report.json').is_file():
        a=read(ADR/'M7-report.json',signed['proofs']['M7'])['report']
        assert a['official'] and a['target']==32
        meta['semantic']=a['counts']
        h.add(METHOD,'M7','micro',signed['proofs']['M7'],a['summary'],False)
    if 'M8'in signed['roles'] and (ADR/'M8-report.json').is_file():
        a=read(ADR/'M8-report.json',signed['proofs']['M8'])['report']
        assert a['official'] and a['account']['pairs']==330
        meta['mixtures']={s:x['total']for s,x in a['result']['mechanical'].items()}
    h.finish(meta)
def demo():
    p=U/'qualification/open/rehearse1'
    s=read(p/'complete.json','22f10c53e4e982a08ff65525749765f55c262fa2b3c4a2e93f942ab2dedf44c0')
    assert s['fiction_only']
    z=s['test']
    items={name:x['summary']for name,x in z['methods'].items()}
    raw=read(p/'intervals.json',z['intervals'])
    assert not raw['official']
    assert len(uncertainty('mock',raw,items,z['intervals']))==32
    for n,d in items.items():assert len(process(n,'demo','micro',z['intervals'],d)[0])==6
    print('Rehearsal passed, no validation access')
if __name__=='__main__':
    validate()
    opt=sys.argv[1:]
    if opt==['history']:prior()
    elif opt==['core']:train('extend','dc1e8697de9b189bf2e43d6058693c58655b311111f2d483b6315d46d267d02d')
    elif opt==['demo']:demo()
    elif opt[0]=='training'and len(opt)==2:train('vessel',opt[1])
    elif opt[0]=='public'and len(opt)==3:additional(opt[1],opt[2])
    else:raise RuntimeError('expected a specific receipt')
