"""Produce tables solely from the registered aggregate receipts. Standalone, no rerun."""
import hashlib,sys,os,csv,io,datetime,json,re,collections
from fractions import Fraction as Q
from pathlib import Path
D=Path(__file__).resolve().parent
F=D.parents[1]
A=F/'work/w66'
R=D/'only'
Z=F/'outputs/wave67'
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert D==Path('F:/Smarty_Chumkov_work/work/w67')and F.drive=='F:'
BUILD='rule53-ordered-452'
REF='rule53'
ZIP='7eca7a3be4c90d4029e9cd92a5ba42f7b376730da7da44bd1ff97627bd985d21'
FREEZE='2e74444c331ea211a5aaacaa285f70ce56847146a716385dd83da0b3890a10b4'
INPUT='c2a257cae16aa6e7c8d8e2af64e25217a3da515b9326b515109cf20da2a7356e'
SCOPE='8ef3e6e808dd8f40e3b0b92faf7af372202fedcfcbe73fb00ae806103f71b785'
LEDGER='ba39a5784edbf0adb910844d386d919ccdce361587e0fa9e63d6f8a17073b21b'
LFILE=A/'report/ledger66.py'
def H(raw):return hashlib.sha256(raw).hexdigest()
def pin(p,k):
    assert re.fullmatch(r'[0-9a-f]{64}',k)and p.resolve(strict=True)==p and p.is_file() and p.stat().st_nlink==1
    assert (F in p.parents)and p.suffix in ('.json','.py','.csv','.md')
    assert not {'fixtures','extra','held','validation','original','test301'}&set(t.lower()for t in p.parts)
    val=p.read_bytes()
    assert H(val)==k,p.name
    return val
def get(p,k):return json.loads(pin(p,k))
pin(LFILE,LEDGER)
sys.path.insert(0,str(LFILE.parent))
import ledger66 as l
assert Path(l.__file__)==LFILE
def fresh(p,data):
    assert not p.exists()and Z in p.parents and p.resolve()==p
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb')as out:out.write(data);out.flush();os.fsync(out.fileno())
    sig=H(data);pin(p,sig)
    return sig
def confirm(record):
    src=get(R/'complete.json',record)
    roles=['val','M7','M8']
    assert src['roles']==roles and not any(src[k]for k in ('network','training','held','independent'))
    assert src['decision']==FREEZE and src['registry_calls']==1
    start=get(R/'begin.json',src['begin'])
    assert start['roles']==roles and start['entry']==src['entry']and start['decision']==start['binding']==FREEZE
    assert start['zip']==ZIP and start['mode']=='single' and start['approval']==src['approval']
    rights=get(D/'owner.json',src['approval']);scope=get(D/'scope.json',SCOPE)
    assert all(rights[k]==v for k,v in scope.items())and rights['entry']==src['entry']
    assert rights['one_pass'] and rights['method']==BUILD and rights['roles']==roles and rights['authorized']
    desc=get(D/'technical-c.json',src['entry'])
    assert desc['registration']==INPUT and not desc['authorization']
    pin(D/'inputs.json',INPUT);pin(D/desc['name'],desc['controller'])
    parts={}
    for role,hashval in src['proofs'].items():
        assert role in ('registry',*roles)
        ok=R/(role+'-report.json')
        if ok.exists():
            rec=get(ok,hashval);parts[role]=rec['report']
        else:
            assert role in src['issues']
            rec=get(R/(role+'-failed.json'),hashval)
        assert rec['role']==role
        begin=get(R/(role+'-begin.json'),rec['marker'])
        assert begin['role']==role and begin['begin']==src['begin']and begin['entry']==src['entry']and begin['approval']==src['approval']
    assert src['completed']==(not src['issues'])
    if src['completed']:assert set(parts)==set(['registry',*roles])
    if 'registry'in parts:assert parts['registry']['no_intersection']and parts['registry']['val']==150
    return src,parts
def emit_counts(out,part,name,item,expected):
    v=item['total']
    assert item['pairs']==expected and sum(v[16:20])==expected
    labels=dict(part=part,scheme='public',fold='sum',method=name,choice='452'if name==BUILD else'0',pairs=expected)
    row=dict(**labels,**l.detail(v,expected,item))
    out['folds'].append(row)
    out['counts'].extend(l.axes(v,labels))
    out['targets'].extend(l.targets(v,labels))
    print(part,name,'D',row['D'],'M',row['M'],[row[t]for t in l.METRICS],v,row['type_correct'])
def classify(src,parts,out):
    rep=parts['val']
    assert rep['official'] and rep['pairs']==150 and rep['groups']==parts['registry']['val_components']
    for method,r in rep['methods'].items():
        assert method in (REF,BUILD)
        sealed=get(R/('aggregate-'+method+'.json'),r['aggregate'])
        call=get(R/('call-'+method+'.json'),sealed['start'])
        assert call['phase']=='val'and call['calls']==150 and call['official']and call['name']==method
        assert sealed['official']and sealed['summary']==r['summary']
        if method==BUILD:assert sealed['account']['sha']==ZIP
        x=r['summary'];v=x['total']
        assert (v[0]+v[2],v[12]+v[14],v[13]+v[15],v[16]+v[18],v[17]+v[19],v[20]+v[22],v[21]+v[23])==(49,1519,3445,46,104,85,1289)
        emit_counts(out,'val',method,x,150)
    if rep['issues']:return
    assert set(rep['methods'])=={BUILD,REF}
    pair=get(R/'intervals.json',rep['intervals'])
    ci=pair['methods']
    assert pair['official'] and pair['part']=='val'and ci['n']==150 and ci['base']==REF and ci['group_count']==rep['groups']
    assert ci['metrics']==list(l.METRICS)and all(ci['checks'].values())
    for method,r in rep['methods'].items():
        assert r['summary']['total']==ci['totals'][method]
        for kind,num in [('component',rep['groups']),('pair',150)]:
            c=ci[kind]
            assert c['units']==num and c['draws']==20000
            for i,(x,y)in enumerate(l.terms(ci['totals'][method])):
                metric=l.METRICS[i]
                first=ci['points'][method][metric]
                assert first==dict(numerator=x,denominator=y,fraction=l.frac(x,y))
                delta=l.ratio(x,y)-l.scores(ci['totals'][REF])[i]
                assert ci['deltas'][REF][method][metric]==l.show(delta)
                low,hi=c['ci'][method][metric];a,b=c['paired'][REF][method][metric]
                assert 0<=low<=hi<=1 and -1<=a<=b<=1
                out['bootstrap'].append(dict(part='val',method=method,ref=REF,kind=kind,units=num,draws=20000,metric=metric,exact=l.frac(x,y),
                    lower=low,upper=hi,delta=l.show(delta),delta_lower=a,delta_upper=b,zero=c['zero'][method][metric]))
def m7(rep,out):
    assert rep['official']and rep['account']['sha']==ZIP and rep['account']['pairs']==32
    n=rep['counts']
    assert n['rows']==rep['target']==32 and n['passed']+n['failed']==32
    assert n['clean']==8 and n['passed']==n['clean_pass']+rep['positive_pass']
    assert rep['passed']==(n['passed']==32) and n['failed']==rep['missing']
    emit_counts(out,'M7',BUILD,rep['summary'],32)
    out['M7'].append(dict(method=BUILD,total=32,required=32,passed=n['passed'],missing=32-n['passed'],
        schema=n['schema'],semantic=n['semantic'],clean_ok=n['clean_pass'],clean=8,positive_ok=rep['positive_pass'],positive=24,
        pass_limit=rep['passed'],test=rep['predicate'],fixture=rep['fixture']))
    print('M7',n['passed'],n['schema'],n['semantic'],n['clean_pass'],rep['positive_pass'])
def m8(rep,out):
    assert rep['official']and rep['account']['sha']==ZIP and rep['account']['pairs']==330
    result=rep['result']
    assert not result['authorship_verified']and result['confusion_matrix']is None and Q(result['limit'])==Q(3,20)
    methods=['validation','leave_one_mixture_out','leave_one_source_group_out']
    assert set(result['mechanical'])==set(methods)
    gates=[];counts=0
    for kind,src in [('mechanical',result['mechanical']),('diagnostic',result['synthetic_only'])]:
        for k,q in src.items():
            if kind=='mechanical':
                assert k in methods
                gates.append(q['total']['within'])
            n=q['total']['n']
            assert n==(30 if k=='validation'else 60)
            if k!='leave_one_source_group_out':counts+=n
            assert set(map(Q,q['steps']))=={Q(i,4)for i in range(5)}
            assert sum(m['n']for m in q['steps'].values())==n
            assert max(Q(s['max_error'])for s in q['steps'].values())==Q(q['total']['max_error'])
            assert sum(Q(s['mae'])*s['n']for s in q['steps'].values())==Q(q['total']['mae'])*n
            assert sum(s['above'] for s in q['steps'].values())==q['total']['above']
            for step,s in [('all',q['total']),*sorted(q['steps'].items(),key=lambda p:Q(p[0]))]:
                lim=Q(result['limit'])
                assert Q(s['above_fraction'])==Q(s['above'],s['n'])
                assert (Q(s['max_error'])<=lim)==(s['above']==0)
                assert s['within']==(not s['above']and s['max_error_float']<=float(lim))
                assert Q(s['mae'])<=Q(s['max_error'])
                if step!='all':assert Q(s['mean_target'])==Q(step)
                out['M8'].append(dict(method=BUILD,scope=kind,profile=k,level=step,protocol=int(k in methods[:2]),limit=str(lim),
                   n=s['n'],maximum=s['max_error'],mae=s['mae'],above=s['above'],bias=s['bias'],mean=s['mean_estimate'],
                   target=s['mean_target'],signal_max=s['max_signal_error'],units=s['unit_count'],pass_limit=s['within']))
            if kind=='mechanical':print(k,n,q['total']['max_error'],q['total']['mae'],q['total']['above'])
    assert counts==330 and len(gates)==3
    assert result['protocol_passed']==all(result['mechanical'][k]['total']['within']for k in methods[:2])
    assert result['all_ci_gates']==all(gates)
def publish(series,key):
    assert re.fullmatch('public[0-9]+',series) and not (Z/series).exists()
    src,p=confirm(key);out=collections.defaultdict(list)
    if 'val'in p:classify(src,p,out)
    if 'M7'in p:m7(p['M7'],out)
    if 'M8'in p:m8(p['M8'],out)
    if src['completed']:
        assert all(len(out[k])==t for k,t in dict(folds=3,counts=18,targets=42,M7=1,M8=42,bootstrap=32).items())
    hashes={}
    for name,items in out.items():
        if items:hashes[name+'.csv']=dict(rows=len(items),sha=fresh(Z/series/(name+'.csv'),l.csvb(items)))
    obj=dict(source=key,program=H(Path(__file__).read_bytes()),release=FREEZE,ledger=LEDGER,zip=ZIP,utc=l.now(),sums=hashes,
      completed=src['completed'],independent=False,external=False,held=False,issues=src['issues'])
    print('Published offline',fresh(Z/series/'complete.json',l.encode(obj)+b'\n'))
if __name__=='__main__':
    if sys.argv[1:]==['static']:
        v=[2,1,0,0,1,1,1,0,1,1,1,0,3,1,0,4,1,1,0,2,1,1,0,4,0]
        l.validate(v,4)
        assert len(list(l.targets(v,{})))==14 and len(list(l.axes(v,{})))==6
        print('Synthetic counters OK')
    else:publish(*sys.argv[1:])
