"""One registered synthetic check for the frozen M winner. No dataset imports."""
import hashlib,json,pathlib,sys,datetime,math
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
assert sys.version.split()[0]=='3.10.11'
HERE=pathlib.Path(__file__).resolve().parent
XF=HERE.parent
assert HERE.name=='probes' and XF.name=='xf' and XF.parent.name=='w64'
def sha(path):
    assert path.resolve(strict=True)==path and XF in path.parents
    return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):
    sha(path)
    return json.loads(path.read_bytes())
def put(path,data):
    assert path.resolve()==path and HERE in path.parents
    with path.open('xb') as stream:assert stream.write(data)==len(data)
    return sha(path)
def save(path,obj):
    return put(path,json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2).encode())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def inc(z,truth,guess):
    tp=bool(truth and guess)
    ok=bool(truth)==bool(guess)
    overlap=False
    if tp:
        (x,y),=truth
        (l,r),=guess
        shared=max(0,min(y,r)-max(x,l)+1)
        overlap=2*shared>=(y-x+1)+(r-l+1)-shared
    z['N']+=1
    z['correct_binary']+=int(ok)
    z['correct_exact']+=int(truth==guess)
    z['errors']+=int(bool(truth))
    z['localized_iou']+=int(overlap)
    z['correct_iou_or_empty']+=int(overlap or not truth and not guess)
    z['TP' if tp else 'TN' if ok else 'FN' if truth else 'FP']+=1
def blank():
    return dict(N=0,correct_binary=0,correct_exact=0,errors=0,localized_iou=0,correct_iou_or_empty=0,TP=0,TN=0,FP=0,FN=0)
def main():
    reg=read(HERE/'registration.json')
    for name in ('plan.md','probe.py','fixtures.txt'):assert sha(HERE/name)==reg[name]
    complete=read(XF/'complete.json')
    start=read(XF/'start.json')
    lock=read(XF/'lock.json')
    full=read(XF/'full.json')
    assert complete['results']==sha(XF/'results.json') and complete['models']==sha(XF/'full.json')
    assert full['lock']==sha(XF/'lock.json') and complete['cross_version']
    winner=lock['chosen']['M']
    exp='XF-'+str(winner)
    assert winner in lock['eligible']
    model=read(XF/'models'/(exp+'.json'))
    who=sha(XF/'models'/(exp+'.json'))
    assert who==full['models'][exp]['sha']
    lib=HERE/'spanver'
    assert lib.resolve()==lib
    lib.mkdir(exist_ok=False)
    files={}
    for name,value in start['definition']['package'].items():
        src=XF/'xfportable'/name
        assert sha(src)==value
        dst='plugin64.py' if name=='xf64.py' else name
        files[dst]=put(lib/dst,src.read_bytes())
        assert files[dst]==value
    sys.path.insert(0,str(HERE))
    from spanver import product
    cfg=dict(schema=product.ACTIVE_VERSION,name=exp,theta=model['theta'],model=model,long=product.LONG)
    cases=[]
    for row in (HERE/'fixtures.txt').read_text(encoding='utf8').splitlines():
        if not row or row.startswith('#'):continue
        group,doc,clean,bad=row.split('|')
        prefix,end=bad.split('[[')
        wrong,suffix=end.split(']]')
        cases.extend([(group,doc,clean,()),(group,doc,prefix+wrong+suffix,((len(prefix),len(prefix+wrong)-1),))])
    assert len(cases)==64 and len({v[0] for v in cases})==8
    stage=save(HERE/'stage.json',dict(utc=now(),registration=sha(HERE/'registration.json'),model=who,name=exp,files=files))
    total=blank()
    detail=[]
    groups={}
    for i,(key,d,a,y) in enumerate(cases):
        obj=product.verify_fold(a,d,cfg)
        meta=obj['meta']
        assert meta['path']=='plugin64'
        assert len(meta['token_feature_means'])==5 and all(math.isfinite(t) for t in meta['token_feature_means'])
        coords=tuple((x['start'],x['end']) for x in obj['spans'])
        assert len(coords)<=1 and all(type(u)==type(v)==int and 0<=u<=v<len(a) for u,v in coords)
        inc(total,y,coords)
        inc(groups.setdefault(key,blank()),y,coords)
        detail.append(dict(example=i+1,group=key,target=y,prediction=coords))
    assert product._load.cache_info().misses==0 and 'spanver.entry63' not in sys.modules
    assert all(g['N']==8 and g['errors']==4 for g in groups.values())
    assert total['N']==64 and total['errors']==32
    result=save(HERE/'results.json',dict(utc=now(),name=exp,version=sys.version.split()[0],stage=stage,
                totals=total,groups=groups,detail=detail,calibration=False,M7=False,protocol=False))
    print(exp,'synthetic only',json.dumps(total),result)
if __name__=='__main__':main()
