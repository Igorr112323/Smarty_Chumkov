from pathlib import Path
import os,sys,importlib
sys.path.insert(0,str(Path.cwd()))
import runtime4 as rt
from runtime4 import g,PAIRS
def compact(verify,tag):
    v=verify(*PAIRS[tag],backend='compact')
    v['meta'].pop('elapsed_ms')
    g.need(g.canonical(v)==rt.profiles[tag]['result'],'L3 registered result '+tag)
    return g.canonical(v)
def census(key,tag):
    g.need(tag in rt.profiles,'registered case')
    root=rt.open_tree(key)
    sources=[[],[],[]]
    weights=[[],[],[]]
    direct=[]
    state=0
    def opened(event,args):
        if state>=3 or event!='open' or isinstance(args[0],int):return
        path=Path(os.fsdecode(args[0]))
        if not path.is_absolute() or not path.is_relative_to(root):return
        name=path.relative_to(root).as_posix()
        if name.endswith('.py'):sources[state].append(name)
        if name.endswith(('.json','.zlib')):weights[state].append(name)
    def trace(frame,event,arg):
        if event=='return' and frame.f_back is not None and frame.f_back.f_code is verify.__code__:
            if frame.f_code.co_name in {x.split('.')[-1] for x in rt.ORDER}:direct.append(frame.f_code)
    sys.addaudithook(opened)
    from spanver.module import verify as legacy
    prior=sorted(n for n in sys.modules if n.startswith('spanver.'))
    g.need(prior==sorted(rt.profiles[tag]['prior']) and not weights[0] and
        set(sources[0])=={'spanver/__init__.py','spanver/module.py','spanver/types.py','spanver/locate.py'},'pre-clock')
    state=1
    from spanver.product import verify
    early='spanver.evidence34' in sys.modules and '_active65' in vars(sys.modules['spanver.evidence34'])
    g.need(early==(key=='a') and not weights[1],'definitions only')
    state=2
    sys.setprofile(trace)
    try:result=compact(verify,tag)
    finally:sys.setprofile(None)
    state=3
    links=rt.api(key)
    g.need(len(direct)==6 and all(code is fn.__code__ for code,fn in zip(direct,links.values())),'actual direct calls')
    main=sources[1]+sources[2]
    prior=rt.profiles[tag]
    g.need(weights[2]==prior['resources'],'identical resource access')
    if key=='v2':g.need(main==prior['sources'],'reproduced graph')
    else:
        g.need(len(main)<=len(prior['sources']),'first graph growth')
        if tag in ('memo-copy','memo-digits'):
            g.need(set(main)=={'spanver/product.py','spanver/evidence34.py','spanver/share_calibration.py',
                     'spanver/rule53.py'} and len(main)==4,'compact paths')
    rt.close(root)
    return dict(mode='source',tree=key,tag=tag,abi=sys.version.split()[0],result=result,
          owners=rt.owners(links),count=len(main),byte_count=sum(len(rt.INDEX[key][k]) for k in main),
          before=sources[0],on_import=sources[1],during_verify=sources[2],resources=weights[2],
          evidence_context_created_on_import=early)
def initial(key,first):
    g.need(first in rt.FIRST,'first module')
    root=rt.open_tree(key)
    loaded=importlib.import_module('spanver.'+first)
    initial=sorted(n for n in sys.modules if n.startswith('spanver.'))
    for name in rt.FIRST:importlib.import_module('spanver.'+name)
    links=rt.api(key)
    from spanver import product,feat65 as ft,evidence34 as ev
    g.need(loaded is sys.modules['spanver.'+first],'single module')
    a,d=PAIRS['memo-digits']
    g.need(ft._active65.get() is None,'fresh context')
    with ft.alignment_scope(a,d):
        frame=ft._bound65(a,d)
        g.need(frame is ft._active65.get(),'shared boundary')
        ev.direct(a,d)
        g.need(frame.terms65 is not None,'same active scope')
    g.need(ft._active65.get() is None and frame.terms65 is None,'scope cleanup')
    known={k:compact(product.verify,k) for k in ('memo-copy','memo-digits','memo-word')}
    rt.close(root)
    return dict(mode='order',tree=key,abi=sys.version.split()[0],first=first,initial=initial,instances=True,
           signature=g.canonical(known),owners=rt.owners(links))
if __name__=='__main__':
    code,key,item=sys.argv[1:]
    g.need(code in ('order','source'),'mode')
    print(g.js((initial if code=='order' else census)(key,item)).decode())
