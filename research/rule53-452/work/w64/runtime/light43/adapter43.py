"""L43. Two invertible changes to the XGJ-799 F41 technical archive."""
from pathlib import Path
import sys,ast,json,zlib
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
OLD=HOME/'light41'
sys.path[:0]=[str(HERE),str(OLD),str(HOME)]
import adapter41 as old
from adapter41 import b,exact_json,one,AUTH,F29,F41,TEST29
PLAN='76b66bea829012fcf9163426b41367b1de41074615a93a648bd345af4487144b'
REFERENCE={'L43':('light41','L41','XGJ-799','e9ca99ae3b8fd10c3574d776799a7209338e7c26102df9bbdc8729d15ce35d4a','363ef8df03a00ec8ac553f522703a6c2a127095659c1b8c928ceddf349c6ab05','6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3')}
NAME={'L43':'XGJ-799'}
RECIPE={'L43':[1,2,1,1,2,0]}
ACTIVE_SHA={'L43':REFERENCE['L43'][-1]}
ANCHORS={'first/L41/product/XGJ-799/L41/standard/receipt.json':REFERENCE['L43'][4],
    'plan.md':old.PLAN,
    'adapter41.py':'c6d2473f8c960306ac353fc34e31b7e213113c2024244b1c61c5edc7c9ec7d50',
    'build41.py':'191770f7371cc328307a75731b56aea666c2e3bd34ac4ba5e3c858972ac81c45',
    'audit-m41/summary.json':'dd98c7bb443086b36f7cef8f682e2963a510992e885bb5d182386588792aa96c',
    'edges41/edge.json':'eaf3302c717766bb7571007a08fe35dd6b1306a0a01032d550c71edb0f0a37d0'}
def require():
    old.require()
    assert __debug__ and b.shafile(HERE/'plan.md')==PLAN
    assert all(b.shafile(OLD/k)==v for k,v in ANCHORS.items())
    assert b.shafile(HOME/'release40/control-a/summary.json')=='1d4cc50ab03da9f3ce1cdf93dc18c99cd53828fc860bb72ab390e33c1f51c2fe'
    assert b.shafile(W/'xgj/models/XGJ-799.json')=='c939c0be958239af07027a1ee05df6621a06a25ec84ca74b78cc1ecdb99e47c5'
    assert b.shafile(W/'transport799/active/full.json')==ACTIVE_SHA['L43']
def parent(mode):
    import compactexe64 as exe
    require()
    lab,k,name,pin,digest,active_sha=REFERENCE[mode]
    known=json.loads(b.read(OLD/'first/L41/selected.json'))
    root=OLD/known['path']
    assert root==OLD/'first'/k/'product'/name/k/'standard'
    assert b.shafile(root/b.PACKED)==pin==known['sha256']
    assert b.shafile(root/'receipt.json')==digest==known['receipt'] and known['shell']['files_ok']==86
    meta=exe.validate(root,pin)
    assert meta['l41']['edits']==F41 and meta['l41']['prior_edits']==F29
    assert meta['reduction']['active']==active_sha and meta['reduction']['recipe']==RECIPE[mode]
    assert meta['plugin']['spanver/plugin64.py']=='37df59d56833fcdb5bf3fbee2de7f774f017cd88ccf3b237bd0f2e8732fa1f49'
    assert meta['product']=='aec46dba83f9220c7b1dd91adee272df59f24b6e3d45ac964706f572005bc98d'
    assert meta['identical_rebuild'] and meta['zip_pass'] and meta['demo']
    return root,meta
def active(mode):
    assert mode=='L43'
    return old.active('L41')
SHORT_BEFORE="""            from .plugin64 import switch38
            if not switch38(a,pair,bounds,gate,base,possible,model,context,clean_document):return (gate,())"""
SHORT_AFTER="""            if not ae or (not possible and gate+.08<.70):return (gate,())
            if possible or not (gate-.08>=.70):
                from .plugin64 import switch38
                if not switch38(a,pair,bounds,gate,base,possible,model,context,clean_document):return (gate,())"""
SCORES_BEFORE="""def _query38(pair,tables):
    b,words=pair
    slots=[codes38(r[0]) for r in words]
    return [tuple(sum(row[k] for k in items)/(len(items)*den) if items else 0. for items in slots)
           for row,den in zip(tables,(31,64),strict=True)]"""
SCORES_AFTER="""def _query38(pair,tables):
    names=[r[0] for r in pair[1]]
    keys=dict.fromkeys(names)
    slots=[codes38(name) for name in keys]
    score=[tuple(sum(row[k] for k in items)/(len(items)*den) if items else 0. for items in slots)
           for row,den in zip(tables,(31,64),strict=True)]
    if len(names)==len(slots):return score
    return [tuple(map(dict(zip(keys,values)).__getitem__,names)) for values in score]"""
def compare(old_source,new_source,name,prior,change):
    assert old_source.count(prior)==new_source.count(change)==1
    assert one(new_source,change,prior)==old_source
    trees=[ast.parse(s)for s in (old_source,new_source)]
    functions=[]
    for tree in trees:
        focus,=[node for node in ast.walk(tree)if isinstance(node,ast.FunctionDef)and node.name==name]
        functions.append(ast.dump(focus))
        focus.body=[]
    assert functions[0]!=functions[1] and ast.dump(trees[0])==ast.dump(trees[1])
def transform(program,plugin,mapped,place):
    assert place=='product' and mapped
    assert b.sha(program)=='aec46dba83f9220c7b1dd91adee272df59f24b6e3d45ac964706f572005bc98d' and b.sha(plugin)=='37df59d56833fcdb5bf3fbee2de7f774f017cd88ccf3b237bd0f2e8732fa1f49'
    altered=[]
    for data,name,start,end,path in ((program,'_select64',SHORT_BEFORE,SHORT_AFTER,'spanver/product.py'),
                                     (plugin,'_query38',SCORES_BEFORE,SCORES_AFTER,'spanver/plugin64.py')):
        text=data.decode('utf8')
        out=one(text,start,end)
        compare(text,out,name,start,end)
        assert one(out,end,start).encode('utf8')==data
        compile(out,path,'exec',dont_inherit=True,optimize=0)
        altered.append(out.encode('utf8'))
    return tuple(altered)
