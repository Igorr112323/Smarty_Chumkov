"""Recompute scores from signed, aggregate counters. Does not load inputs or predictions."""
from pathlib import Path
from fractions import Fraction as Q
import sys,os,hashlib,datetime,json,csv,io,re,math
A=Path(__file__).resolve().parent.parent
Z=Path(os.environ['OUT66'])
L=A/'learn'
D=A/'relation'
assert A==Path('F:/Smarty_Chumkov_work/work/w66')and Z==Path('F:/Smarty_Chumkov_work/outputs/wave66')
assert __debug__ and sys.dont_write_bytecode and sys.flags.no_site and sys.flags.isolated
def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def encode(d):return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def stamped(p,expected):
    assert p.resolve(strict=True)==p and p.is_file()and p.stat().st_nlink==1 and (A in p.parents or Z in p.parents)
    assert p.suffix in ('.json','.py','.md','.i4','.csv','.html','.js','.css')and p.stat().st_size<30000000,p.name
    assert not set(t.casefold()for t in p.parts)&{'validation','m7','m8','held','test301'}
    raw=p.read_bytes()
    assert re.fullmatch('[a-f0-9]{64}',expected)and expected==hash_bytes(raw),p.name
    return raw
def get(p,expected):return json.loads(stamped(p,expected))
def write(p,blob):
    assert p.resolve()==p and Z in p.parents and not p.exists()
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb')as f:f.write(blob);f.flush();os.fsync(f.fileno())
    h=hash_bytes(blob)
    assert stamped(p,h)==blob
    return h
def csvb(rows):
    f=io.StringIO();writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    return f.getvalue().encode('utf-8-sig')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def ratio(x,y):return Q(x,y)if y else Q()
def show(x):return f'{x.numerator}/{x.denominator}'
def frac(x,y):return show(ratio(x,y))
def ceiling(x):return -((-x.numerator)//x.denominator)
METRICS=('coverage','one','iou','tokens','answers','tokens_fpr','answers_fpr','audit_fpr')
AXES=('coverage','one','iou','tokens','answers','audit')
M=(Q(11,20),Q(29,50),Q(13,20),Q(7,20),Q(3,10),Q(1,5))
LIMITS=(Q(1,2),)*5+(Q(2,5),)*3
SCHEMES=('v7','gkf')
ROLES=('C','T')
ORIGINAL='rule53';PRIOR='rule53-vessel-2'
MODES=('fixed','nested')
POOLS=('all','portable','L','D','X','Y')
PRIMARY=['raw',ORIGINAL,PRIOR]+[t+'-'+p for t in MODES for p in POOLS]+['nested-token11']
ADDED=[ORIGINAL,PRIOR]+[t+'-'+p for t in MODES for p in ('portable','statement')]
METHODS=['nested-statement','fixed-statement',ORIGINAL,PRIOR,'nested-portable','fixed-portable','nested-token11',
    'nested-all','fixed-all','nested-L','nested-D','nested-X','nested-Y','fixed-L','fixed-D','fixed-X','fixed-Y','raw']
assert set(METHODS)==set(PRIMARY)|set(ADDED)and len(METHODS)==18
def validate(v,n):
    assert len(v)==25 and all(type(x)is int and x>=0 for x in v)and v[3]==v[7]==v[11]==0
    assert v[0]+v[2]==v[4]+v[6]==v[8]+v[10] and v[0]>=v[4] and v[0]>=v[8]
    assert v[1]<=v[5] and v[4]+v[5]==v[8]+v[9]==v[20]+v[21]+v[24]
    assert sum(v[16:20])==n
def terms(v):
    for i in (0,4,8,12,16):yield 2*v[i],2*v[i]+v[i+1]+v[i+2]
    for i in (12,16,20):yield v[i+1],v[i+1]+v[i+3]
def scores(v):return tuple(ratio(x,y)for x,y in terms(v))
def calc(v):
    values=scores(v)
    gaps=tuple((x-y if i<5 else y-x)for i,(x,y)in enumerate(zip(values,LIMITS,strict=True)))
    m=tuple(x-y if i<3 else y-x for i,(x,y)in enumerate(zip(values[2:],M,strict=True)))
    d=(gaps[0],*gaps[3:])
    accept=dict(pass_D=min(d)>=0,pass_if_one=min(gaps[1],*d[1:])>=0,pass_if_iou=min(gaps[2],*d[1:])>=0,
          pass_M1_M6=min(m)>=0,min_gap_D=str(min(d)),min_gap_M=str(min(m)))
    return dict(D=sum(x>=0 for x in d),M=sum(x>=0 for x in m),**accept)
def margins(v):return tuple(v[i]+v[i+2]for i in range(0,24,4))+tuple(v[i+1]+v[i+3]for i in (12,16,20))
def detail(v,n,datum):
    validate(v,n);summary=calc(v)
    assert {k:x for k,x in summary.items()if k not in ('D','M')}==datum['accept']
    assert datum['predicted']==v[8]+v[9] and 0<=datum['type_correct']<=datum['type_denominator']==v[8]
    stats={k:show(f)for k,f in zip(METRICS,scores(v),strict=True)}
    fields=dict(**stats,**summary,type_correct=datum['type_correct'],type_denominator=v[8],
                type_precision=frac(datum['type_correct'],v[8]),predicted=datum['predicted'],outside=v[24])
    for index,ax in enumerate(AXES):
        tp,fp,fn,tn=v[4*index:4*index+4]
        fields.update({ax+'_'+k:x for k,x in zip(('tp','fp','fn','tn'),(tp,fp,fn,tn if index>2 else ''),strict=True)})
    return fields
def axes(v,labels):
    for index,ax in enumerate(AXES):
        tp,fp,fn,tn=v[4*index:4*index+4]
        yield dict(**labels,unit=ax,TP=tp,FP=fp,FN=fn,TN=tn if index>2 else '',precision=frac(tp,tp+fp),
                  recall=frac(tp,tp+fn),f1=frac(2*tp,2*tp+fp+fn),fpr=frac(fp,fp+tn)if index>2 else '',
                  outside=v[24]if ax=='audit'else '')
def targets(v,labels):
    for i,((x,y),name,spec)in enumerate(zip(terms(v),METRICS,LIMITS,strict=True)):
        rate=ratio(x,y)
        num='D1 1:1 IoU D2 D3 D4 D5 D6'.split()[i]
        criteria=[(num,spec)]
        if i>=2:criteria.append(('M'+str(i-1),M[i-2]))
        for key,lim in criteria:
            fp=i>=5;gap=lim-rate if fp else rate-lim
            need=max(0,x-math.floor(lim*y))if fp else max(0,ceiling(lim*y/2)-x//2)
            assert (not y)or ((not need)==(gap>=0))
            yield dict(**labels,criterion=key,unit=name,numerator=x,denominator=y,value=show(rate),
                    sense='max'if fp else'min',threshold=show(lim),margin=show(gap),passed=int(gap>=0),
                    unit_needed='remove_FP' if fp else 'add_TP',needed_at_same_denominator=need if y else '')
def expand(rep):
    total=rep['total'];n=rep['pairs']
    assert n==551 and len(rep['folds'])==len(rep['details'])==5
    assert rep['folds']==[r['total']for r in rep['details']]
    assert list(map(sum,zip(*rep['folds'],strict=True)))==total
    assert rep['passed_folds']==sum(int(r['accept']['pass_D'])for r in rep['details'])
    for val in ('type_correct','type_denominator','predicted','pairs'):assert rep[val]==sum(d[val]for d in rep['details'])
    for j,r in enumerate([*rep['details'],rep]):yield j if j<5 else 'sum',r
def points(d,s):
    per={'raw':[-1]*5,ORIGINAL:[0]*5,PRIOR:[1]*5}
    per.update({'fixed-'+n:[i]*5 for n,i in d['fixed'].items()})
    per.update({'nested-'+n:v for n,v in d['nested'][s].items()})
    for mode in MODES:per[mode+'-statement']=per[mode+'-portable']
    assert set(per)==set(METHODS)and all(len(v)==5 for v in per.values())
    return per
def validate_interval(ci,s,expected,reference,filename):
    assert ci['base']==reference and ci['n']==551 and ci['group_count']==533 and all(ci['checks'].values())
    assert set(ci['totals'])==set(expected) and list(METRICS)==ci['metrics']and ci['schema']=='w65.bootstrap.1'
    for method in expected:assert ci['totals'][method]==expected[method]['total']
    for kind,n in [('component',533),('pair',551)]:
        e=ci[kind]
        assert e['units']==n and e['draws']==20000
        for method in expected:
            for (x,y),metric,ref in zip(terms(ci['totals'][method]),METRICS,scores(ci['totals'][reference]),strict=True):
                f=ratio(x,y);delta=f-ref
                point=ci['points'][method][metric]
                assert point==dict(numerator=x,denominator=y,fraction=show(f))
                assert ci['deltas'][reference][method][metric]==show(delta)
                left,right=e['ci'][method][metric]
                dl,dr=e['paired'][reference][method][metric]
                assert 0<=left<=right<=1 and -1<=dl<=dr<=1
                yield dict(scheme=s,source=filename,units=kind,draws=20000,method=method,reference=reference,metric=metric,
                      value=show(f),lower=left,upper=right,delta=show(delta),delta_lower=dl,delta_upper=dr,
                      zero_denominators=e['zero'][method][metric],indices=e['index_sha256'])
REG='bcf6ba5f631b3600027d97a4b3a3115ed44416f656f5336630cf6f354893636c'
RC='f98a8e96e90da2dd6d87f37b70b45af05315767f26b44dcff55d7e5ac5146433'
def collect(key,tmain,cstage,tstage,parC,parT,trial):
    assert re.fullmatch('r[0-9]+',trial)
    source=get(D/'freeze.json',key)
    assert source['registered']==REG and source['no_T']
    reg=get(D/'registered.json',REG)
    dec=get(L/'decision.json',source['decision'])
    assert dec['no_T_used']and dec['fixed']['portable']==source['global_choice']and dec['reference']==RC
    assert dec['setup']['positions']==2882
    begin=get(L/'begin.json',dec['begin'])
    menu=get(L/'menu.json',begin['menu'])
    assert len(menu['parameters'])==2882 and begin['marks']==dec['feature_receipts']
    t=get(L/'complete.json',tmain)
    assert t['evaluated_T']and t['pairs']==551 and t['components']==533 and t['freeze']==source['decision']
    assert all(t[x]is False for x in ('val','M7','M8','test'))and t['reference_C']==RC
    full=get(L/'C.json',dec['C'])
    builds=get(A/'shipment/folds'/source['sets']/'proof.json',source['proof'])
    assert builds['decision']==source['decision']and len(builds['releases'])==20
    hashes=[];summary=[];weighted=[];records=[];criteria=[];changes=[];intervals=[]
    for name,d in dec['weights'].items():
        raw=stamped(L/'weights'/(name+'.json'),d)
        assert hash_bytes(raw)==d
        obj=json.loads(raw)
        assert obj['begin']==dec['begin']and name==obj['split']['s']+str(obj['split']['k'])
        assert len(obj['heads'])==8 and obj['sha256']=={k:hash_bytes(encode(x))for k,x in obj['heads'].items()}
        for mode in MODES:
            tag=name+'-'+mode
            line=builds['releases'][tag];box=A/'shipment/folds'/source['sets']/tag
            rec=get(box/'receipt.json',line['receipt'])
            assert rec['model']==line['weights']and rec['recipe']['weights']==d
            assert rec['zip']==line['zip']and rec['zip_ok'] and rec['bytes']==line['bytes']<=600000
            stamped(box/'expanded/spanver/learn66.json',line['weights'])
            hashes.append(dict(fold=name,method=mode+'-statement',position=rec['recipe']['index'],archive=line['zip'],
                bytes=rec['bytes'],config=rec['config'],model=rec['model'],weights=d,manifest=rec['manifest'],receipt=line['receipt']))
    assert len(hashes)==20
    probe={}
    for part,mark,parity in zip(ROLES,[cstage,tstage],[parC,parT],strict=True):
        folder=D/'counts'/part
        joined=get(folder/'complete.json',mark)
        assert joined['freeze']==key and joined['part']==part and joined['groups']==533 and joined['pairs']==551
        assert joined['primary']==('C' if part=='C' else tmain)
        assert joined['control']==t['reference_'+part]
        ref=get(A/'reference'/part/'complete.json',joined['control'])
        assert ref['groups']==533 and ref['pairs']==551
        proof=get(A/'execution/folds'/part/trial/'proof.json',parity)
        assert proof['counts']==mark and proof['part']==part and proof['freeze']==key and proof['identical']
        assert set(proof['bundles'])=={'3.10.11','3.12.14'}
        probe[part]=proof['summary']
        for v,token in proof['bundles'].items():
            out=A/'execution/folds'/part/trial/v
            comp=get(out/'complete.json',token)
            assert comp['version']==v and comp['checks']==2204 and comp['folds']==10 and len(comp['runs'])==20
            checked=get(out/'start.json',comp['begin'])
            assert checked['freeze']==key and checked['counts']==mark and checked['part']==part
            for label,rh in comp['runs'].items():
                run=get(out/label/'result.json',rh)
                assert run['equal']and run['archive']==builds['releases'][label]
        for s in SCHEMES:
            if part=='C':
                main=full[s];file1='learn/C.json';sig1=dec['C']
            else:
                sig1=t['reports'][s];file1='learn/'+s+'-T.json';main=get(A/file1,sig1)
            assert main['portable_checked']>=551
            u=main['reports'];assert set(u)==set(PRIMARY)
            file2='relation/counts/'+part+'/'+s+'.json';sig2=joined['scheme'][s]
            extra=get(A/file2,sig2);r=extra['reports'];assert set(r)==set(ADDED)
            for common in set(u)&set(r):assert r[common]==u[common]
            for code,method in zip(('ref61-raw','ref61-rule53',PRIOR),('raw',ORIGINAL,PRIOR),strict=True):
                assert hash_bytes(encode(u[method]))==ref['verified'][s][code]
            reports={**u,**r}
            choices=points(dec,s)
            anchors={}
            for name in METHODS:
                source_file,signature=(file1,sig1)if name in u else(file2,sig2)
                codes=choices[name]
                assert len(codes)==5
                for k,datum in expand(reports[name]):
                    all5=(k=='sum')
                    packed=','.join(map(str,codes)) if all5 else str(codes[k])
                    n=datum['pairs'];v=datum['total']
                    assert anchors.setdefault(k,margins(v))==margins(v)
                    labels=dict(part=part,scheme=s,fold=k,method=name,choice=packed,pairs=n)
                    summary.append(dict(**labels,**detail(v,n,datum),source=source_file,sha256=signature))
                    records.extend(axes(v,labels));criteria.extend(targets(v,labels))
                    if not all5:
                        j=codes[k]
                        option=menu['parameters'][j]if j>=0 else ['raw',0,'-',0,0,0,0]
                        channel,penalty,source_arm,mix,risk,cover,decoder=option
                        weighted.append(dict(**labels,channel=channel,l2=penalty,anchor=source_arm,b=mix,t=risk,h=cover,j=decoder,
                             statement=name.endswith('-statement'),weights=dec['weights'][s+str(k)],source=source_file,sha256=signature))
            for mode in MODES:
                stats=extra['changes'][mode]
                assert len(stats)==6 and stats[-1]['inputs']==551
                assert {k:sum(x[k]for x in stats[:5])for k in stats[-1]}==stats[-1]
                for k,counts in enumerate(stats):
                    changes.append(dict(part=part,scheme=s,fold=k if k<5 else 'sum',method=mode+'-statement',**counts))
            if part=='T':
                for data,base,sigs,bases in [(u,L,t['intervals'],[ORIGINAL,PRIOR]),
                    (r,folder,joined['intervals'],[ORIGINAL,PRIOR,'fixed-portable','nested-portable'])]:
                    for refname in bases:
                        tag=s+'-'+refname
                        fn=base/'uncertainty'/(tag+'.json')
                        ci=get(fn,sigs[tag])
                        intervals.extend(validate_interval(ci,s,data,refname,fn.relative_to(A).as_posix()))
    assert len(summary)==432 and len(records)==2592 and len(criteria)==6048
    assert len(weighted)==360 and len(changes)==48 and len(intervals)==1792
    return dict(folds=summary,counts=records,targets=criteria,choices=weighted,relation=changes,bootstrap=intervals,weights=hashes),probe
def selfcheck():
    assert len(METHODS)==18 and len(set(METRICS))==8
    for n in [0,1,4,333]:
        v=[n,n,2*n,0]*3+[n,n,2*n,3*n]*3+[0]
        test=calc(v)
        datum=dict(accept={k:w for k,w in test.items()if k not in ('D','M')},type_correct=n,type_denominator=n,predicted=2*n)
        got=detail(v,sum(v[16:20]),datum)
        assert got['D']==3 and got['M']==(3 if n==0 else 2)
        assert len(list(axes(v,{})))==6 and len(list(targets(v,{})))==14
    print('Arithmetic smoke passed',len(METHODS))
def main(run,*args):
    assert re.fullmatch('y[0-9]+',run)
    root=Z/'quality'/run
    assert not root.exists()
    written={}
    reports,parity=collect(*args)
    for stem,rows in reports.items():
        written[stem+'.csv']=dict(sha256=write(root/(stem+'.csv'),csvb(rows)),rows=len(rows))
    code=hash_bytes(Path(__file__).read_bytes())
    print('Source ledger',write(root/'complete.json',encode(dict(utc=now(),code=code,arguments=list(args),reports=written,parity=parity))+b'\n'))
    for r in reports['folds']:
        if r['part']=='T'and r['fold']=='sum'and r['method']in METHODS[:9]:
            print(r['scheme'],r['method'],r['coverage'],r['iou'],r['tokens'],r['answers'],r['tokens_fpr'],r['answers_fpr'],'D',r['D'],'M',r['M'])
if __name__=='__main__':
    if sys.argv[1:]==['static']:selfcheck()
    else:main(*sys.argv[1:])
