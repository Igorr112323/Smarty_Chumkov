"""Synthetic cold source census after the normal spanver.module import. No time sampling."""
from pathlib import Path
import os,sys
sys.path.insert(0,str(Path.cwd()))
import guard3 as g
from cases3 import PAIRS
CASES=('memo-copy','memo-digits','memo-word','memo-vary','memo-none','memo-short')
def census(phase,root,files,tag):
    g.need(tag in CASES,'case')
    a,d=PAIRS[tag]
    g.isolate(root,files)
    from spanver.module import verify as legacy
    prior=[n for n in sys.modules if n.startswith('spanver.')]
    g.need('spanver.product' not in prior,'preload')
    regex={}
    imports=[]
    resources=[]
    counts={}
    calls=[]
    def added(event,args):
        if event=='open' and not isinstance(args[0],int):
            path=Path(os.fsdecode(args[0]))
            if path.is_absolute() and path.is_relative_to(root):
                k=path.relative_to(root).as_posix()
                if k.endswith('.py'):imports.append(k)
                if k.endswith(('.zlib','.json')):resources.append(k)
    def trace(f,event,arg):
        if event!='call':return
        mod=f.f_globals.get('__name__','')
        fn=f.f_code.co_name
        if mod.startswith('spanver.') and not fn.startswith('<'):
            key=mod[8:]+'.'+fn
            counts[key]=counts.get(key,0)+1
            if f.f_back.f_code.co_name=='verify' and f.f_back.f_globals.get('__name__')=='spanver.product':calls.append(key)
        if fn=='compile' and mod in ('sre_compile','re._compiler'):
            b=f.f_back
            while b and not b.f_globals.get('__name__','').startswith('spanver.'):b=b.f_back
            if b:
                origin=b.f_globals['__name__'][8:]+'.'+b.f_code.co_name
                text=f.f_locals.get('p','')
                regex.setdefault(origin,[]).append(len(text) if isinstance(text,str) else -1)
    g.sys.addaudithook(added)
    sys.setprofile(trace)
    try:
        from spanver.product import verify
        v=verify(a,d,backend='compact')
    finally:sys.setprofile(None)
    v['meta'].pop('elapsed_ms')
    g.need(calls.count('product.validate')==1,'single validation')
    fixed=('select','transform','estimate','route','attach','summary')
    g.need(tuple(s.split('.')[-1] for s in calls if s.split('.')[-1] in fixed)==fixed,'calls')
    return dict(phase=phase,case=tag,python=sys.version.split()[0],result=g.canonical(v),
        prior=prior,source_count=len(imports),source_bytes=sum(len(files[k]) for k in imports),sources=imports,
        resource_bytes=sum(len(files[k]) for k in resources),resources=resources,regex=regex,
        counts=counts,route=v['meta']['method'],calls=calls,spans=len(v['spans']))
def target(where):
    files,meta=g.verified()
    if where=='L2':return g.PREV,files
    g.need(g.re.fullmatch('v[0-9][a-z]*',where),'variant')
    root=g.TMP/where
    g.need(root.resolve()==root,'variant root')
    record=g.json.loads((root/'metadata.json').read_bytes())
    g.need(record['source']==g.PIN[g.SRC+'/members.json'],'source')
    for k,v in record['changes'].items():
        g.need(g.re.fullmatch(r'spanver/(?:(?:_rules53)/)?[a-zA-Z0-9_]+[.]py',k),'variant member')
        g.need(v['before']==(g.H(files[k]) if k in files else None),'parent member')
        files[k]=g.trusted(root/k,v['after'])
    return root,files
if __name__=='__main__':
    w,k=sys.argv[1:]
    print(g.js(census(w,*target(w),k)).decode())
