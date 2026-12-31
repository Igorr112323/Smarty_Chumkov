"""L43. Exact decision-path instrumentation for controlled branch boundaries and duplicate tokens.

This module uses already validated copies of the actual L41 and L43 Python functions in
separate short-lived processes. No changes are made to either implementation.
"""
from pathlib import Path
from types import FunctionType,SimpleNamespace,CellType
from collections import Counter
import hashlib,math,json,sys,os,builtins,importlib.util
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
def digest(data):return hashlib.sha256(data).hexdigest()
def stable(x):
    return json.dumps(x,separators=(',',':'),ensure_ascii=False,sort_keys=True,allow_nan=False).encode('utf8')
def package(label,root,check,cache):
    assert root.is_dir() and root.is_absolute() and root.resolve()==root
    for name,pin in check.items():assert digest((root/'spanver'/(name+'.py')).read_bytes())==pin
    path=root/'spanver/__init__.py'
    spec=importlib.util.spec_from_file_location(label,path,submodule_search_locations=[str(path.parent)])
    library=importlib.util.module_from_spec(spec)
    sys.modules[label]=library
    spec.loader.exec_module(library)
    base=importlib.import_module(label+'.product')
    assert Path(base.__file__)==root/'spanver/product.py'
    assert (Path(base.__cached__).is_file())==cache
    node=base._linked_plugin64()
    switch=importlib.import_module(label+'.plugin64')
    assert Path(switch.__file__)==root/'spanver/plugin64.py'
    return node,switch
def clone(fn,sub):
    # The real instruction sequence is reused. Only dependencies are injected in this child.
    glob=dict(fn.__globals__)
    glob.update(sub)
    cells=tuple(CellType(sub[n])if n in sub else cell for n,cell in zip(fn.__code__.co_freevars,fn.__closure__ or (),strict=True))
    out=FunctionType(fn.__code__,glob,fn.__name__,fn.__defaults__,cells or None)
    assert out.__code__ is fn.__code__
    return out
def controlled(node,plug):
    observed=Counter()
    run={}
    def agreed(raw,m,events,level):
        assert level==2
        return run['ae'] if raw else run['off']
    ns=SimpleNamespace(_lib_ground=SimpleNamespace(offsets=lambda *args:((2,2),)),
                       _lib_reach=SimpleNamespace(options=lambda *args:(None,None,None,None)))
    def chosen(*args):
        observed['xx']+=1
        args[-1][1]='visited'
        return ((1,2),)
    def entered(*args):
        observed['switch']+=1
        value=decision(*args)
        run['keep']=value
        return value
    def hook(name,globals=None,locals=None,fromlist=(),level=0):
        if level==1 and name=='plugin64' and fromlist==('switch38',):
            observed['import']+=1
            return SimpleNamespace(switch38=entered)
        return builtins.__import__(name,globals,locals,fromlist,level)
    decision=clone(plug.switch38,dict(features38=lambda *args:(),correction38=lambda *args:(0.,0.,run['delta']),
            evidence33=lambda *args:((0.,)*16,(0.,)*24)))
    select=clone(node._select64,dict(
        __builtins__=dict(vars(builtins),__import__=hook),
        _bindings64=lambda:(ns,None,agreed),_logit=lambda *args:0.,_delta=lambda *args:0.,
        blend=lambda *args:(),_whole=lambda *args:(),_new64=lambda *args:run['base'],
        _xx64=lambda:SimpleNamespace(predict=chosen)))
    heads=dict(E=(),H=(),R=())
    h=[[0]*52,[1]*52,[[0.]*53 for _ in range(5)],[[0.]*53 for _ in range(5)]]
    model=dict(heads=heads,letters=(),tables=(),xz=[None,h])
    pair=({'coords':((0,0),(1,2),(3,4))},())
    def invoke(g,delta,op,ae,base,off,blocked,bias):
        observed.clear()
        run.update(ae=ae,base=base,off=off,delta=delta,keep=None)
        h[2][0][-1]=bias
        h[3][0][-1]=bias
        context=['Тест',None,op,None]
        state=((),(None,blocked,False),(),(),())
        value=select('схема',state,(),g,model,context,pair)
        assert value[0].hex()==g.hex()
        assert observed['import']==observed['switch']
        return value,context,observed.copy(),run['keep']
    return invoke
def check_decisions(previous,current):
    l,r=controlled(*previous),controlled(*current)
    transcript=hashlib.sha256()
    cnt=Counter()
    one=((0,1),)
    another=((2,3),)
    many=((0,1),(3,4))
    # Empty ae entails empty base. Distinguish nonempty ae with empty, single or multiple base.
    pairs=[((),()),(another,()),(another,one),(another,many)]
    around=[v for pivot in (.7-.08,.7,.7+.08) for v in (math.nextafter(pivot,-math.inf),pivot,math.nextafter(pivot,math.inf))]
    corrections=[-.16,math.nextafter(-.16,0.),-.05,0.,.05,math.nextafter(.16,0.),.16]
    assert .5*.16==.08 and len(set(around))==9
    for g in around:
        for d in corrections:
            now=g+.5*d
            assert g-.08<=now<=g+.08
            for ae,base in pairs:
                for off in ((),one):
                    for op in (('keep',),('clear',),('add',0,1)):
                        for blocked in (True,False):
                            for bias in (-100.,100.):
                                args=(g,d,op,ae,base,off,blocked,bias)
                                orig,ctx,before,keep=l(*args)
                                actual,alt,after,later=r(*args)
                                assert stable(orig)==stable(actual) and stable(ctx)==stable(alt)
                                assert before['import']==before['switch']==1
                                assert before['xx']==after['xx']
                                possible=op[0]=='keep' and not off and bool(base)
                                assert (ctx[3] is not None)==possible
                                if not possible:assert keep==(now>=.7)
                                if not ae:reason='empty'
                                elif not possible and g+.08<.70:reason='certain_negative'
                                elif not possible and g-.08>=.70:reason='certain_positive'
                                elif possible:reason='possible'
                                else:reason='uncertain'
                                needed=int(reason in ('possible','uncertain'))
                                assert after['import']==after['switch']==needed
                                assert later==(keep if needed else None)
                                expected=() if not keep else ae if g<.70 else ((1,2),) if len(base)==1 and not blocked else base
                                assert orig[1]==expected
                                cnt[reason]+=1
                                cnt['initial_%s_final_%s'%(int(g>=.70),int(now>=.70))]+=1
                                cnt['bound_exact_low']+=int(g+.08==.70)
                                cnt['bound_exact_high']+=int(g-.08==.70)
                                cnt['xx']+=after['xx']
                                cnt['xx_after_skip']+=after['xx']*(1-needed)
                                cnt['switch_previous']+=before['switch']
                                cnt['switch_current']+=after['switch']
                                cnt['total']+=1
                                transcript.update(stable([g.hex(),now.hex(),op,ae,base,off,blocked,bias,orig,keep,reason]))
    assert cnt['total']==len(around)*len(corrections)*4*2*3*2*2
    assert cnt['switch_previous']==cnt['total']
    assert cnt['switch_current']==cnt['possible']+cnt['uncertain']
    assert cnt['switch_current']<cnt['switch_previous']
    assert min(cnt[n] for n in ('xx_after_skip','empty','certain_positive','certain_negative','possible','uncertain','bound_exact_low','bound_exact_high'))>0
    assert min(cnt['initial_%i_final_%i'%(i,j)]for i in (0,1)for j in (0,1))>0
    return dict(counts=dict(cnt),signature=transcript.hexdigest())
class Instrument:
    def __init__(self,row):
        self.row=row
        self.used=[]
    def __getitem__(self,i):
        self.used.append(i)
        return self.row[i]
def query(plug,words,tables,unique):
    seen=[]
    rows=[Instrument(row)for row in tables]
    def codes(x):
        seen.append(x)
        return plug.codes38(x)
    method=clone(plug._query38,{'codes38':codes})
    values=method((None,[(x,)for x in words]),rows)
    expect=list(dict.fromkeys(words)) if unique else words
    assert expect==seen
    seq=[k for x in expect for k in plug.codes38(x)]
    assert rows[0].used==rows[1].used==seq
    assert type(values)is list and len(values)==2 and all(type(v)is tuple and len(v)==len(words)for v in values)
    return [[n.hex() for n in r] for r in values],len(seen),len(seq)
def check_query(previous,current):
    sets=[[],[''],['ABC'],['Ана','Аня','АНА','Ana','ANA'],['ёжик','ежик','ёжик','ЁжиК','ёжик'],['xxx']*64,
          ['🚊','123','🚊','𝒜','ааааааа','AAAA','ааааааа'],['один','два','три','два','один','два'],
          ['ночь ночь','ночь','ночь ночь','ночь','ночь'],['модель','модель','model','модель','MODEL','modeL']*4]
    sets+=[list(reversed(x))for x in sets if len(x)>1 and x!=x[::-1]]
    total=Counter()
    rows=hashlib.sha256()
    base=None
    for shift in (0,17,0):
        tables=([((k+shift)%32) for k in range(4096)],[((k+shift)%129)-64 for k in range(4096)])
        for words in sets:
            a,b,c=query(previous[1],words,tables,False)
            x,y,z=query(current[1],words,tables,True)
            assert a==x and y<=b and z<=c
            if words and words[0]=='xxx':
                if base is None:base=x
                else:assert (x==base)==(shift==0)
            total.update(dict(calls=1,old_codes=b,new_codes=y,old_lookups_per_table=c,new_lookups_per_table=z))
            rows.update(stable(x))
    assert total['new_codes']<total['old_codes'] and total['new_lookups_per_table']<total['old_lookups_per_table']
    return dict(counts=dict(total),signature=rows.hexdigest())
def child(other,prior,here):
    assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__
    cache=Path.cwd().parent.name=='standard'
    previous=package('old43',Path(other),json.loads(prior),cache)
    current=package('new43',Path.cwd(),json.loads(here),cache)
    print(json.dumps(dict(guards=check_decisions(previous,current),scores=check_query(previous,current)),sort_keys=True))
def main(tag):
    import test43 as t
    assert tag.isalnum()
    usage=t.task_limits()
    t.g.check()
    path,digest43=t.BUNDLES['L43']
    label=json.loads(t.b.read(HERE/path/'L43/selected.json'))
    nextpath=HERE/label['path']
    incoming=t.exe.validate(nextpath,digest43)
    oldpath,base=t.g.a.parent('L43')
    assert label['sha256']==digest43 and label['shell']['files_ok']==86 and label['checked']
    files,index=t.audit.files_from(t.b.read(nextpath/t.b.PACKED))
    oldfiles,previous=t.audit.files_from(t.b.read(oldpath/t.b.PACKED))
    assert set(files)==set(oldfiles) and len(files)==86
    changed=sorted(n for n in files if files[n]!=oldfiles[n])
    assert changed==incoming['l43']['changed'] and len(changed)==5
    assert t.g.a.transform(oldfiles[t.g.CODE],oldfiles[t.g.BRIDGE],base['l41']['native']['added'],'product')==(files[t.g.CODE],files[t.g.BRIDGE])
    hashes=lambda src:json.dumps(dict(product=t.b.sha(src[t.g.CODE]),plugin64=t.b.sha(src[t.g.BRIDGE])))
    jobs={}
    out=HERE/tag
    assert not out.exists()
    t.b.write(out/'start.json',t.b.receipt(dict(source=base['zip'],target=incoming['zip'],program=t.b.shafile(Path(__file__)),plan=t.g.a.PLAN)))
    for version,py in t.b.CPYTHONS.items():
        for kind in ('standard','portable'):
            path=nextpath.parent/kind/'app'
            parent=oldpath.parent/kind/'app'
            for place,content in ((path,files),(parent,oldfiles)):
                expected={k:v for k,v in content.items()if kind=='standard' or k not in t.audit.CACHES|{t.g.SUMS}}
                assert all(t.b.read(place/name)==v for name,v in expected.items())
                assert {n.relative_to(place).as_posix()for n in place.rglob('*')if n.is_file()}==set(expected)
            key=version+'-'+kind
            report=t.run(py,path,[str(Path(__file__).resolve()),'child',str(parent),hashes(oldfiles),hashes(files)])
            t.b.write(out/(key+'.json'),t.b.receipt(report))
            print(key,report,flush=True)
            jobs[key]=report
    assert len({stable(v)for v in jobs.values()})==1
    summary=dict(reports=jobs,changed=changed,limits=usage(),start=t.b.shafile(out/'start.json'),release=False,timing=False)
    t.b.write(out/'summary.json',t.b.receipt(summary))
    print(t.b.shafile(out/'summary.json'))
if __name__=='__main__':
    if sys.argv[1]=='child':child(*sys.argv[2:])
    else:
        try:main(*sys.argv[1:])
        except Exception:
            import test43 as t,traceback
            t.b.write(HERE/(sys.argv[1]+'-failure.txt'),traceback.format_exc().encode('utf-8'))
            raise
