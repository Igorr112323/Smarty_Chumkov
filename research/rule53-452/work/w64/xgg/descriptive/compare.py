"""Descriptive read-only contrast on five registered calibration cells. No corpus or T data."""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json,csv,io,struct,sys
HERE=Path(__file__).resolve().parent
D=HERE.parent
assert HERE==Path('F:/Smarty_Chumkov_work/work/w64/xgg/descriptive') and __debug__
assert sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
assert sys.version.split()[0] in ('3.12.14','3.10.11')
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as source:
        while block:=source.read(1048576):h.update(block)
    return h.hexdigest()
def read(p):return json.loads(p.read_bytes())
def save(name,payload):
    p=HERE/name
    assert p==p.resolve() and p.parent==HERE
    if not p.exists():
        with p.open('xb') as f:assert f.write(payload)==len(payload)
    assert p.read_bytes()==payload
    return sha(p)
def metrics(v):
    def f(a):
        t,e,m=v[a:a+3]
        return str(F(2*t,2*t+e+m) if 2*t+e+m else 0)
    def r(a):
        e,n=v[a+1],v[a+3]
        return str(F(e,e+n) if e+n else 0)
    return [f(0),f(4),f(8),f(12),f(16),r(12),r(16),r(20)]
def main():
    reg=read(HERE/'registration.json')
    assert sha(HERE/'registration.json')=='39a043110637412e9d4016b4b7f51d1bc92097380bee5c6fc8926f0f4d1431d6'
    assert reg['plan']==sha(HERE/'plan.md')=='e7f7712583eb535ab902f59cdf0176a2859e26a70d0a56135df4a6f7efe600d2'
    assert reg['primary']==sha(D/'plan.md') and not reg['selection'] and reg['scope']=='C'
    assert reg['lock']==sha(D/'lock.json')=='f3b50a70a4e850d0f5228b68aeea12463fd411c0b295454a925697551e98addb'
    lock=read(D/'lock.json')
    assert lock['start']==sha(D/'start.json')=='953ec856b1bde66ba88ce2f2d3c95190e8e4003226c4c72016c5c1dfc3c8fb78'
    assert read(D/'start.json')['menu']==sha(D/'menu.json')=='2eb3e3b712cfa27a4e3ef907a8cd1a9b3bae50389e0996dbb06f61f8ca5f8b05'
    menu=read(D/'menu.json')['menu']
    n=7231
    expected=[413,1853,3293,4733,6173]
    assert lock['chosen']['M']==expected[3] and reg['indices']==expected
    assert len(menu)==n and [menu[j] for j in expected]==[[k,0,1,0,0,3,2,0] for k in range(5)]
    cell=struct.Struct('<25i')
    table=io.StringIO(newline='')
    out=csv.writer(table,lineterminator='\n')
    counts=[name+'_'+q for name in ('coverage','one','iou','tokens','answers','audit')
            for q in ('tp','fp','fn','tn')]+['outside']
    labels=['coverage_f1','one_f1','iou_f1','tokens_f1','answers_f1','tokens_fpr','answers_fpr','audit_fpr']
    out.writerow(['panel','K','index',*counts,*labels,*['delta_'+q for q in counts]])
    records={}
    for scheme in ('v7','gkf'):
        path=D/'local'/('C_'+scheme+'.i4')
        assert path.stat().st_size==cell.size*5*n and sha(path)==lock['grid'][scheme]
        sums=[]
        with path.open('rb') as src:
            for j in expected:
                rows=[]
                for fold in range(5):
                    src.seek(cell.size*(n*fold+j))
                    rows.append(cell.unpack(src.read(cell.size)))
                total=list(map(sum,zip(*rows)))
                assert len(total)==25 and min(total)>=0
                assert total[3]==total[7]==total[11]==0
                assert total[0]+total[2]==total[4]+total[6]==total[8]+total[10]==213
                assert total[12]+total[14]==7498 and total[13]+total[15]==13338
                assert total[16]+total[18]==195 and total[17]+total[19]==356
                assert total[20]+total[22]==412 and total[21]+total[23]==5342
                if str(j) in lock['C'][scheme]:assert total==lock['C'][scheme][str(j)]
                sums.append(total)
        records[scheme]=[]
        for k,j in enumerate(expected):
            total=sums[k]
            delta=[a-b for a,b in zip(total,sums[1])]
            rates=metrics(total)
            out.writerow([scheme+'.C',k,j,*total,*rates,*delta])
            records[scheme].append(dict(K=k,index=j,counters=total,metrics=rates,delta_from_K1=delta))
    csvhash=save('cells.csv',table.getvalue().encode('utf-8-sig'))
    overall=dict(plan=reg['plan'],lock=reg['lock'],registration=sha(HERE/'registration.json'),
                 code=sha(Path(__file__)),cell_names=counts,rate_names=labels,results=records,
                 selection=False,open_calibration_only=True,csv=csvhash)
    data=json.dumps(overall,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
    confirmation=save('summary.json',data)
    print('XGG calibration descriptive check',sys.version.split()[0],confirmation,csvhash)
if __name__=='__main__':main()
