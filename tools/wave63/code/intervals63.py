"""No files with data, no model invocations. Purely synthetic checks of protocol 1.0.0."""
import hashlib,json,sys,os,re,io,itertools,collections,importlib.util,functools
from pathlib import Path
ROOTS=('span_coverage','span_coverage_1to1','span_strict','token_level','pair_existence','fragment_candidate_level')
LABELS=('coverage','one','iou','tokens','answers','audit')
def fixtures():
    w='абвгдежзий'
    g=((0,9),)
    yield 'exact_half',w,g,((0,4),),(1,1,1)
    yield 'under_half',w,g,((0,3),),(0,0,0)
    yield 'separate_short',w,g,((0,2),(5,7)),(0,0,0)
    yield 'one_for_two',w,((0,2),(7,9)),g,(2,1,0)
    yield 'two_halves',w,g,((0,4),(5,9)),(1,1,1)
    yield 'tie_direct',w,((0,3),(4,7)),((2,5),(6,7)),(2,2,1)
    yield 'tie_reverse',w,((4,7),(0,3)),((2,5),(6,7)),(2,1,1)
    yield 'inside_token',w,((2,3),),((2,3),),(1,1,1)
    yield 'neither',w,(),(),(0,0,0)
    yield 'false_alarm',w,(),g,(0,0,0)
    yield 'miss',w,g,(),(0,0,0)
    yield 'answer_only','три четыре',((0,2),),((4,9),),(0,0,0)
    yield 'candidate_half',w,((0,4),),g,(1,1,1)
    yield 'candidate_under',w,((0,3),),g,(1,1,0)
    yield 'unicode','🗒️ абв гдё',((0,1),),((1,1),),(1,1,1)
    for length in [20000,20001]:
        text='а'*9999+'.'+'б'*9999+'.'+('в' if length==20001 else '')
        assert len(text)==length
        yield 'long_'+str(length),text,((0,length-1),),((0,length-1),),(1,1,1)
def vectors(n):
    iv=[(l,r) for l in range(n) for r in range(l,n)]
    return [()]+[(q,) for q in iv]+[(a,b) for a in iv for b in iv if a[1]<b[0]]
def synthetic(name,where,root):
    sys.path.insert(0,str(root))
    import recount63 as independent
    sys.path.pop(0)
    sys.path.insert(0,str(where))
    if name=='repo':import tools.rule39 as origin
    elif name=='kit':
        p=where.parent/'protocol/coverage.py'
        spec=importlib.util.spec_from_file_location('selected_rule39',p)
        origin=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(origin)
    else:raise ValueError(name)
    from spanver import evaluate,protocol_candidates
    assert Path(evaluate.__file__).resolve()==where/'spanver/evaluate.py'
    assert Path(protocol_candidates.__file__).resolve()==where/'spanver/protocol_candidates.py'
    if name=='repo':assert Path(origin.__file__).resolve()==where/'tools/rule39.py'
    assert Path(independent.__file__).resolve()==root/'recount63.py'
    def fmt(intervals):
        return [dict(start=l,end=r,type=('number' if i%2==0 else 'entity')) for i,(l,r) in enumerate(intervals)]
    def check(s,g,p):
        assert all(0<=l<=r<len(s) for l,r in g+p)
        row=dict(pair_id='synthetic',model_output=s,spans=fmt(g))
        pred=fmt(p)
        levels=origin.metrics([row],lambda r:pred)
        vals=independent.evidence(row)(p)
        independent.verify_levels(levels,vals)
        assert levels['protocol_version']=='1.0.0' and levels['predictor_calls']==1
        assert independent.type_correct([row],[pred])==(levels['type_correct'],vals[8])
        assert set(independent.intervals(s))=={(l,r) for l,r,_ in protocol_candidates.candidate_spans(s)}
        return list(vals)+[levels['type_correct']]
    cases={}
    for label,s,g,p,expected in fixtures():
        x=check(s,g,p)
        assert tuple(x[:12:4])==expected,label
        cases[label]=dict(chars=len(s),reference=list(map(list,g)),prediction=list(map(list,p)),values=x)
    def get(label):return cases[label]['values']
    assert get('two_halves')[1]==0 and get('two_halves')[5]==1
    assert get('inside_token')[12:16]==[0,0,0,1]
    assert get('neither')[16:20]==[0,0,0,1]
    assert get('answer_only')[16]==1 and get('answer_only')[12:16]==[0,1,1,0]
    assert get('candidate_half')[20]==1 and get('candidate_under')[21]==1
    assert get('long_20000')[24]==0 and get('long_20001')[24]==1
    trials={}
    for n in range(1,7):
        menu=vectors(n)
        combinations=(1+n*(n+1)//2+__import__('math').comb(n+2,4))
        assert len(menu)==combinations and len(set(menu))==len(menu)
        for key,s in [('word','я'*n),('mixed','ё 🗒\nя!ва'[:n])]:
            hasher=hashlib.sha256()
            N=0;count=[0]*26
            for g,p in itertools.product(menu,repeat=2):
                x=check(s,g,p)
                assert len(x)==26
                hasher.update(bytes(x))
                for j,v in enumerate(x):count[j]+=v
                N+=1
            assert N==combinations**2
            trials[key+'-'+str(n)]=dict(chars=n,lists=combinations,cases=N,totals=count,ordered=hasher.hexdigest())
    return dict(fixtures=cases,batch=trials,exhaustive=sum(x['cases'] for x in trials.values()),explicit=len(cases),
                  predictor_model_calls=0,corpus_calls=0,integer_tuples=25,type_count=1)
def sink(topic,args):
    if topic.startswith('socket.') or topic in ('os.system','subprocess.Popen','os.remove','os.rename','os.rmdir'):
        raise RuntimeError('offline')
    if topic=='open':
        path,mode,flags=args
        assert flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)==0
        if not isinstance(path,int):
            assert Path(path).suffix.lower() not in ('.jsonl','.csv','.json','.parquet','.z','.dat','.pkl')
if __name__=='__main__':
    assert sys.flags.no_site and sys.dont_write_bytecode and sys.flags.isolated and __debug__
    sys.addaudithook(sink)
    print(json.dumps(synthetic(sys.argv[1],Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve()),
                     sort_keys=True,allow_nan=False,ensure_ascii=True))
