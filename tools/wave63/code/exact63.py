"""Independent arithmetic for exported counters. No project, ML packages or sample text required."""
from fractions import Fraction as Fr
import hashlib,sys,json,csv,io,os,struct,lzma,re
from pathlib import Path
VERSION='1.0.0'
SCHEMES=('v7','gkf')
NAMES=('coverage','one','iou','tokens','answers','audit')
FORMULAS={'precision':'TP/(TP+FP)','recall':'TP/(TP+FN)','f1':'2*TP/(2*TP+FP+FN)','fpr':'FP/(FP+TN) when TN is defined'}
TARGETS={'D':{'coverage.f1':('>=',Fr(1,2)),'tokens.f1':('>=',Fr(1,2)),'answers.f1':('>=',Fr(1,2)),
              'tokens.fpr':('<=',Fr(2,5)),'answers.fpr':('<=',Fr(2,5)),'audit.fpr':('<=',Fr(2,5))},
         'M':{'iou.f1':('>=',Fr(11,20)),'tokens.f1':('>=',Fr(29,50)),'answers.f1':('>=',Fr(13,20)),
              'tokens.fpr':('<=',Fr(7,20)),'answers.fpr':('<=',Fr(3,10)),'audit.fpr':('<=',Fr(1,5))}}
def filehash(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for a in iter(lambda:f.read(1024*1024),b''):h.update(a)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def csvbytes(rows,sep=','):
    assert rows
    buf=io.StringIO(newline='')
    header=list(rows[0])
    writer=csv.DictWriter(buf,fieldnames=header,lineterminator='\n',delimiter=sep)
    writer.writeheader()
    for row in rows:
        assert set(row)==set(header)
        writer.writerow(row)
    return buf.getvalue().encode('utf-8-sig')
def counts(q):
    assert len(q)==4
    t,p,n,z=q
    return {'precision':(t,t+p),'recall':(t,t+n),'f1':(t*2,t*2+p+n),'fpr':(p,p+z) if z is not None else None}
def ratio(v):
    if v is None:return None
    return Fr(*v) if v[1] else Fr(0)
def string(v):
    if v is None:return None
    return ('%s/%s'%v) if v[1] else '0 [0/0]'
def four(values):
    assert len(values)==25 and min(values)>=0 and all(type(x)==int for x in values)
    assert all(values[j]==0 for j in [3,7,11])
    return {name:[*values[i:i+3],None if i<12 else values[i+3]] for name,i in zip(NAMES,range(0,24,4))}
def fractions(values):
    return {k+'.'+name:ratio(v) for k,raw in four(values).items() for name,v in counts(raw).items()}
def deviation(key,metrics,mode='D'):
    if key not in TARGETS[mode]:return None
    op,cut=TARGETS[mode][key]
    return (metrics[key]-cut) if op=='>=' else (cut-metrics[key])
def gaps(metrics,mode='D'):
    return [deviation(k,metrics,mode) for k in TARGETS[mode]]
def ok(values,mode='D'):
    return min(gaps(fractions(values),mode))>=0
def compare(values):
    x=fractions(values)
    d,m=gaps(x),gaps(x,'M')
    m35=x['tokens.fpr']<=Fr(7,20) and x['answers.fpr']<=Fr(3,10)
    return dict(pass_D=min(d)>=0,pass_M1_M6=min(m)>=0,
       pass_if_one=(min(d[1:])>=0 and x['one.f1']>=Fr(1,2)),
       pass_if_iou=(min(d[1:])>=0 and x['iou.f1']>=Fr(1,2)),
       pass_D_fpr_35_30=(min(d)>=0 and m35),pass_D_fpr_35_30_20=(min(d)>=0 and min(m[3:])>=0),
       min_gap_D=str(min(d)),min_gap_M=str(min(m)))
def ranks(measures):
    m=[fractions(v) for v in measures]
    d=[gaps(x) for x in m]
    b=[gaps(x,'M') for x in m]
    def deficit(g):return min(sum(min(a,Fr(0)) for a in z) for z in g)
    def margin(g):return min(min(z) for z in g)
    weights=[3*x['coverage.f1']+4*x['tokens.f1']+x['answers.f1']+2*x['iou.f1']+x['one.f1']-x['tokens.fpr']-x['answers.fpr'] for x in m]
    low=lambda key:min(x[key] for x in m)
    high=lambda key:max(x[key] for x in m)
    s=(deficit(d),margin(d),min(weights),low('iou.f1'),low('one.f1'),low('answers.f1'),-high('tokens.fpr'),-high('answers.fpr'))
    return {'S':s,'W':(s[0],s[2],s[1],s[3],s[6],s[7]),'M':(s[0],deficit(b),margin(b),s[2],s[1])}
def add(rows):
    assert all(len(x)==25 for x in rows)
    return [sum(a) for a in zip(*rows)]
def check_totals(values,n):
    blocks=four(values)
    assert sum(blocks['answers'])==n
    assert values[0]+values[2]==values[4]+values[6]==values[8]+values[10]
    assert values[4]+values[5]==values[8]+values[9]
    assert values[20]+values[21]+values[24]<=values[4]+values[5]
    if n in (551,150):
        expected=(213,7498,13338,195,356,412,5342) if n==551 else (49,1519,3445,46,104,85,1289)
        assert tuple(values[i]+values[i+2] for i in (0,12,13,16,17,20,21))==expected
    return True
def wide(meta,values):
    fields=dict(meta)
    for key,v in four(values).items():
        fields.update({key+'_'+name:n for name,n in zip(('TP','FP','FN','TN'),v)})
        fields.update({key+'_'+k:string(n) for k,n in counts(v).items()})
    fields.update(audit_outside=values[24],**compare(values))
    return fields
def long(meta,values):
    ratios=fractions(values)
    for level,q in four(values).items():
        row=dict(meta,level=level,TP=q[0],FP=q[1],FN=q[2],TN=q[3],outside=values[24] if level=='audit' else None)
        for metric,z in counts(q).items():
            row[metric+'_numerator'],row[metric+'_denominator']=z if z else (None,None)
            row[metric]=string(z)
        for mode in ('D','M'):
            for key in ('f1','fpr'):
                identifier=level+'.'+key
                val=deviation(identifier,ratios,mode)
                target=TARGETS[mode].get(identifier)
                row[mode+'_'+key+'_target']=''.join(map(str,target)) if target else None
                row[mode+'_'+key+'_pass']=(val>=0) if val is not None else None
                row[mode+'_'+key+'_gap']=str(val) if val is not None else None
        yield row
def loadgrid(path):
    # Campaign format counts[scheme,fold,field,choice], little-endian uint16.
    raw=Path(path).read_bytes()
    n=struct.unpack_from('<I',raw)[0]
    head=json.loads(raw[4:n+4])
    data=lzma.decompress(raw[n+4:])
    size=head['shape'][-1]
    assert sorted(head['schemes'])==sorted(SCHEMES) and head['shape']==[2,5,25,size]
    assert len(data)==2*2*5*25*size
    def fetch(s,k,i):
        assert type(k)==type(i)==int and 0<=k<5 and 0<=i<size
        start=(head['schemes'].index(s)*5+k)*25*size
        return [struct.unpack_from('<H',data,2*(start+j*size+i))[0] for j in range(25)]
    return size,fetch
def grid_view(path,choice):
    n,get=loadgrid(path)
    rows=[]
    for scheme in SCHEMES:
        selected=[]
        for k in range(5):
            values=get(scheme,k,choice)
            selected.append(values)
            rows.extend(long(dict(scheme=scheme,split='C',fold=k,index=choice),values))
        rows.extend(long(dict(scheme=scheme,split='C',fold='micro',index=choice),add(selected)))
    return rows
if __name__=='__main__':
    if len(sys.argv)!=3 or not __debug__:
        raise SystemExit('python -B exact63.py PATH_TO_GRID.g63 ZERO_BASED_CHOICE')
    sys.stdout.buffer.write(csvbytes(grid_view(sys.argv[1],int(sys.argv[2]))))
