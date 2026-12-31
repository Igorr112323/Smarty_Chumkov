"""L4.1 local controls. No project imports before explicit open_tree()."""
from pathlib import Path
import sys,importlib
sys.path.insert(0,str(Path.cwd()))
import guard4 as g
for k,d in {
 'guard4.py':'47a8cd8c225c214f0d9e87d49ced8c3c739c47e841d21862e00ec7b3c5d302e1',
 'cases4.py':'6282eacfd78762d1d93f6522e615acac3149f2f4a413b8d220ffdc41f90a5a83',
 'prepare4.py':'7021fb8492bb4589df3eb5b74055140535d8bd17cc93c23a193f6394240ec5a6',
 'stage4.py':'9eaa1fe227f277082bccaa386670e2812a8cfa868c7c22252365f9f7287dcb2d'}.items():g.trusted(g.HERE/k,d)
import prepare4 as prep
from cases4 import PAIRS
RECEIPT='f8d22fd5780c1a1b2b50063569cd7b37d28c53f303343cca0c208b40bc399400'
receipt=g.json.loads(g.trusted(g.TMP/'receipt.json',RECEIPT))
g.need(receipt['stage']==prep.proof,'signed transformation')
for abi in ('310','312'):
    values=g.json.loads((g.W/('lean3/checks-v2-'+abi+'.json')).read_bytes())
    if abi=='310':recorded=values['outputs']
    else:g.need(values['outputs']==recorded,'earlier response agreement')
profiles={v['case']:v for v in g.json.loads((g.W/'lean3/profile-v2-310.json').read_bytes())}
ORDER=('evidence34.select','rule53.transform','share_calibration.estimate','evidence34.route','answer_risk.attach','feat65.summary')
FIRST=('product','feat65','answer_risk','evidence34','rule53','share_calibration','compact_claims')
INDEX={'v2':prep.files,'a':prep.out}
def open_tree(key):
    g.need(key in INDEX and not any(n.startswith('spanver.') or n=='spanver' for n in sys.modules),'fresh app')
    root=g.TMP/key
    files=INDEX[key]
    g.need(g.canonical({n:g.H(b) for n,b in files.items()})==receipt['members'][key],'fresh sources')
    g.isolate(root,files)
    return root
def confirm(root):
    for name,obj in list(sys.modules.items()):
        if name=='spanver' or name.startswith('spanver.'):
            g.need(Path(obj.__file__).resolve().is_relative_to(root/'spanver'),'physical module')
def close(root):
    confirm(root)
    g.clear_app()
    sys.path.remove(str(root))
def api(key):
    from spanver import product as p,feat65 as ft,evidence34 as ev,rule53 as rule,answer_risk as risk,share_calibration as cal
    g.need(rule.NAME==prep.meta['method'] and p.select is ev.select and p.route is ev.route and
           p.estimate is cal.estimate and p.attach is risk.attach,'public bindings')
    g.need(g.canonical(ev._FAST_PARAMS)==prep.meta['fast'],'actual weights')
    links=dict(zip(ORDER,(ev.select,rule.transform,cal.estimate,ev.route,risk.attach,ft.summary)))
    g.need(len({id(f.__code__) for f in links.values()})==6,'six independent code objects')
    for n,fn in links.items():
        owner,op=n.split('.')
        if key=='a' and op=='summary':owner='evidence34'
        if key=='a' and op=='attach':owner='product'
        g.need(fn.__module__==fn.__globals__['__name__']=='spanver.'+owner and
               fn.__code__.co_name==fn.__name__==op and
               Path(fn.__code__.co_filename).name==owner+'.py','physical owner '+n)
    if key=='a':
        for attr in ('summary','iter_tokens','iter_words','alignment_scope','_active65','_aligned65',
                     '_bound65','_Document','_Frame65','_Mean','SCHEMA','FEATURE_NAMES','_WORD','_HEADER','_TOKEN'):
            g.need(getattr(ft,attr) is getattr(ev,attr),'same objects '+attr)
    return links
def owners(links):return {k:f.__module__+'.'+f.__name__ for k,f in links.items()}
