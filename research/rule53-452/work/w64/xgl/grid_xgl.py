"""Fixed 707 entries and paired teacher contrasts on the two calibration panels only."""
from guard import *
import base_xgl as base
r=base.gl
MENU=r.menu64()
N=len(MENU)
assert N==707 and len(set(MENU))==707 and all(r.position(t)==q for q,t in enumerate(MENU))
assert MENU[5]==(0,0,0,0,0,0) and len(r.REGIMES)==13
CONTROL=(('xx',1208),('xga',159),('xgd',523),('xz',2901),('xge',15),('xgj',799))
COUNTERS=[s+'_'+k for s in ('coverage','one','iou','tokens','answers','audit') for k in ('tp','fp','fn','tn')]+['outside']
METER=['coverage_f1','one_f1','iou_f1','tokens_f1','answers_f1','tokens_fpr','answers_fpr','audit_fpr']
SCHEMES=('v7','gkf')
def numbers(v):
    cov,t,a,qt,qa,qc,iou,one=scores(unvec(v))
    return cov,one,iou,t,a,qt,qa,qc
def old_index(q):
    k,h,b,p,d,c=MENU[q]
    assert k==0 and not c
    return r.j.menu64().index((1,2,r.MIX[b],(1,2)[p],(2,1,3)[d],0))
BASELINE_EQUIVALENTS=[(q,old_index(q)) for q in range(5,59) if MENU[q][-1]==0]
assert len(BASELINE_EQUIVALENTS)==18 and BASELINE_EQUIVALENTS[0]==(5,799)
def optimized(prof,op,code):
    controls,raw,coding,head,shifts,regions=prof
    def encode(span):return code(r.xm.sem_apply(span,op))
    no=encode(())
    result=list(map(encode,controls));lookup={}
    for j,(coeff,actions) in enumerate(zip(shifts,regions,strict=True)):
        block=tuple(map(encode,actions))
        for m,p,d in itertools.product(range(3),range(2),range(3)):
            g=raw[0]+r.BIAS[d]+r.POWER[p]*coeff[m]
            if g not in lookup:lookup[g]=r.j._choose(1,g,raw,coding,head)
            result.extend(block if lookup[g] else (no,no,no))
    assert len(result)==N
    return np.asarray(result,dtype=np.int32)
def panel(g,view,indices):
    out=np.zeros((N,25),dtype=np.int32)
    for i in indices:
        profiles,op=view[i];assert len(profiles)==1
        code,mat=table(g[i])
        ids=optimized(profiles[0],op,code)
        for k in itertools.chain(range(6),range(6+i%47,N,47)):
            assert ids[k]==code(r.decide64(profiles,op,MENU[k]))
        out+=mat()[ids]
    assert np.all(out[5:,16:20].reshape(-1,3,4)==out[5::3,16:20,None].transpose(0,2,1))
    return out
def confirm_parent(grids):
    files={}
    anchor=read(J/'lock.json')
    for s,a in grids.items():
        p=J/'local'/('C_'+s+'.i4')
        assert filehash(p)==anchor['grid'][s]
        original=np.fromfile(p,dtype='<i4').reshape(5,1364,25)
        for q,j in list(enumerate(range(5)))+BASELINE_EQUIVALENTS:
            assert np.array_equal(a[:,q],original[:,j]),(s,q,j)
        files[s]=filehash(p)
    return dict(grids=files,extra=BASELINE_EQUIVALENTS,verified=230)
def summaries(grids):
    assert set(grids)==set(SCHEMES)
    totals=[grids[s].sum(0,dtype=np.int64) for s in SCHEMES]
    raw={s:t.tolist() for s,t in zip(SCHEMES,totals,strict=True)}
    rates={s:[numbers(v) for v in a] for s,a in raw.items()}
    return totals,raw,rates
def ctrl(i,mode=0):return r.position(r.without(MENU[i],mode))
def improved(a,b):
    return a[2]>b[2] and a[4]>b[4] and all(x<=y for x,y in zip(a[5:],b[5:],strict=True))
def target(a):return a[4]>=F(13,20) and a[6]<=F(3,10)
def diagnostics(grids):
    totals,raw,rates=summaries(grids)
    sub={f+str(m):[j] for j,(f,m) in enumerate(CONTROL)}
    for j,(k,h) in enumerate(r.REGIMES):
        first=5+j*54
        sub['fixed_'+str(j)]=[first]
        sub['table_'+str(j)]=list(range(first,first+54))
    relevant=range(5,N)
    for name,col,width in [('mix',2,3),('amount',3,2),('drift',4,3),('geometry',5,3)]:
        for c in range(width):sub[name+'_'+str(c)]=[i for i in relevant if MENU[i][col]==c]
    ctx=sub['context']=[i for i in relevant if MENU[i][0]>=3]
    sub['pretrained']=[i for i in relevant if MENU[i][0]>=2]
    sub['context_M3_M5']=[i for i in ctx if all(target(rates[s][i]) for s in SCHEMES)]
    sub['context_strict']=[i for i in ctx if all(improved(rates[s][i],rates[s][ctrl(i)]) for s in SCHEMES)]
    expected={p:choose(totals,range(N),p) for p in ('M','S','W')}
    expected['filtered']=choose(totals,range(N),'S',True)
    best=dict(expected,context=choose(totals,ctx))
    controls={}
    for key,i in best.items():
        if i is None:continue
        controls[key]={'main':i}
        for k in range(3):
            if MENU[i][0]>k:
                no=ctrl(i,k)
                sub['matched_'+key+'_'+str(k)]=[no]
                controls[key]['K'+str(k)]=no
    nested={p:{s:[choose([grids[s][k]],range(N),p) for k in range(5)] for s in SCHEMES} for p in ('M','S')}
    without={p:{s:[ctrl(i) for i in seq] for s,seq in parts.items()} for p,parts in nested.items()}
    return sub,dict(selected=expected,matching=controls,nested=nested,without=without,
                      size={key:len(values) for key,values in sub.items()})
def calibration(grids):
    """Seal all raw totals and paired differences before the first outer T prediction."""
    verified()
    assert not (D/'lock.json').exists()
    data=io.StringIO(newline='');writer=csv.writer(data,lineterminator='\n')
    writer.writerow(['scheme','index','regime','K','strength','mix','gain','bias','geometry','comparison','baseline',
           *COUNTERS,*METER,*['diff_'+n for n in COUNTERS],*['diff_'+n for n in METER]])
    totals,raw,rates=summaries(grids)
    def emit(s,i):
        values=raw[s][i];z=rates[s][i]
        t=MENU[i];band=(i-5)//54 if i>=5 else -1
        pre=[s,i,band,*t]
        writer.writerow([*pre,'raw','',*values,*z,*['']*33])
        for k in range(min(3,t[0])):
            other=ctrl(i,k)
            differences=[a-b for a,b in zip(values+list(z),raw[s][other]+list(rates[s][other]),strict=True)]
            writer.writerow([*pre,'K'+str(k),other,*values,*z,*differences])
    for s in SCHEMES:
        for i in range(N):emit(s,i)
    def describe(ii,k):
        cnt={'pairs':len(ii)}
        for s in SCHEMES:
            for n,slot in (('iou',2),('answer',4)):
                seq=[rates[s][i][slot]-rates[s][ctrl(i,k)][slot] for i in ii]
                cnt[s+'_'+n]=[sum(q>0 for q in seq),sum(q==0 for q in seq),sum(q<0 for q in seq)]
        for n,slot in (('iou',2),('answer',4)):
            delta=[[rates[s][i][slot]-rates[s][ctrl(i,k)][slot] for s in SCHEMES] for i in ii]
            cnt['both_'+n]=[sum(min(q)>0 for q in delta),sum(max(q)==min(q)==0 for q in delta),
                    sum(max(q)<0 for q in delta)]
            cnt['mixed_'+n]=len(ii)-sum(cnt['both_'+n])
        cnt['strict']=sum(all(improved(rates[s][i],rates[s][ctrl(i,k)]) for s in SCHEMES) for i in ii)
        cnt['M3_M5']=sum(all(target(rates[s][i]) for s in SCHEMES) for i in ii)
        cnt['same_25']=sum(all(raw[s][i]==raw[s][ctrl(i,k)] for s in SCHEMES) for i in ii)
        return cnt
    info={};fixed={}
    for h,(kind,lev) in enumerate(r.REGIMES):
        index=5+54*h
        fixed[str(index)]={s:dict(raw=raw[s][index],metrics=list(map(str,rates[s][index]))) for s in SCHEMES}
        for k in range(min(3,kind)):
            info[str(h)+'_vs_'+str(k)]=describe(range(index,index+54),k)
    for limit in (1,2,3):
        subset=[i for i,t in enumerate(MENU) if t[0]>=limit]
        for k in range(limit):info['Kge'+str(limit)+'_vs_'+str(k)]=describe(subset,k)
    reference=confirm_parent(grids)
    groups,match=diagnostics(grids)
    csvhash=save_bytes(D/'paired_C.csv',data.getvalue().encode('utf-8-sig'))
    early=lock(D/'benefit.json',dict(utc=now(),start=sha(D/'start.json'),training=sha(D/'training.json'),
       matrices=grid_sha(grids),paired=csvhash,fixed=fixed,controls=reference,counts=info,policies=match,
       selection_columns=METER,order=['positive','tie','negative'],panels=['v7.C','gkf.C']))
    print('XGL contrasts before T',sha(D/'benefit.json'),info['Kge3_vs_0'],match['selected'],now(),flush=True)
    return groups
def block(grids):
    if not (D/'benefit.json').exists():groups=calibration(grids)
    else:groups,_=diagnostics(grids)
    early=read(D/'benefit.json')
    assert early['matrices']==grid_sha(grids) and early['paired']==sha(D/'paired_C.csv')
    assert early['training']==sha(D/'training.json') and early['start']==sha(D/'start.json')
    if not (D/'lock.json').exists():freeze(D,MENU,grids,diagnostics=groups)
    locked=read(D/'lock.json')
    assert early['policies']['selected']==locked['chosen'] and early['policies']['nested']==locked['nested']
    assert early['matrices']==locked['grid'] and early['utc']<=locked['utc']
    assert all(i in locked['frozen'] for i in range(6))
    return locked
def paired_nested(g,splits,grids,predict):
    """Frozen no-hint counterfactual for the nested selections. No second selection."""
    policy=read(D/'benefit.json')['policies']['without']
    labels={};coords={}
    for s,fold in splits.items():
        for part in ('C','T'):
            name=s+'.'+part;labels[name]={};coords[name]={}
            ids=[(k-int(part=='C'))%5 for k in fold]
            for p in ('M','S'):
                choices=policy[p][s]
                outputs=[predict(s,part,i,k,choices[k]) for i,k in enumerate(ids)]
                item=slim(test_set(g,outputs,ids))
                if part=='C':
                    for k,v in enumerate(item['folds']):assert list(v)==grids[s][k,choices[k]].tolist()
                coords[name]['nested_'+p]=outputs
                labels[name]['nested_'+p]=item
    saved=write_json(D/'local/paired-nested.json',coords)
    h=write_counts(D/'nested-without.csv',vector_report('XGL-nohint',labels))
    return write_json(D/'paired-nested.json',dict(metrics=labels,coords=saved,counts=h,policy=policy,
        benefit=sha(D/'benefit.json'),lock=sha(D/'lock.json')))
