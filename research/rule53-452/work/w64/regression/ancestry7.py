"""Byte-level source ancestry of the technical L46 and L47 families. No candidate code is executed."""
import ast,json,textwrap
from identity4 import known,need,sha,stamp,js
from format3 import unpack,names,index,uncompressed,literal,PROD,PLUGIN,MODEL,RUNTIME,REPLACE
import numerical7 as num
LAB='runtime/light43/'
SOURCE=LAB+'first/L43/product/XGJ-799/L43/standard/'
ARCHIVE='6bce9a361b6802e91699ed984b602cad910f7239db9522a96cf2189993bc00db'
RECEIPT='d75a8ea381ace2b84e32f48062c3e0dc4a51aafb3e3278685f8579979cb21576'
REFERENCE='0105055b218c52c00a29791201cca61bc270bd8d52e5ba3dc0d04853614e563b'
def baseline():
    known(LAB+'HANDOFF.md',REFERENCE)
    old=unpack(known(SOURCE+'spanver-0.4.1.zip',ARCHIVE),names())
    receipt=json.loads(known(SOURCE+'receipt.json',RECEIPT))
    fields=index(old)
    need(receipt['zip']==ARCHIVE and receipt['count']==len(old)==86,'parent_archive')
    need(receipt['name']=='TECH-XGJ-799' and receipt['demo'] is True and receipt['identical_rebuild'] is True,'parent_name')
    need(fields[PROD]==receipt['product'] and fields[PLUGIN]==receipt['plugin'][PLUGIN] and fields[RUNTIME]==receipt['asset']['payload'],'parent_sources')
    need(fields[MODEL]==receipt['model_packed'] and receipt['plugin_model']==num.ACTIVE,'parent_weights')
    need(receipt['reduction']['full']==num.XGJ and receipt['reduction']['active']==num.ACTIVE,'parent_reduction')
    return old,receipt
def receipt43(tag,pin,files,data,leg,numeric):
    old,receipt=baseline()
    need((leg['source'],leg['source_mode'],leg['reference'],leg['receipt'])==('light43','L43',ARCHIVE,RECEIPT),'origin_archive')
    need(leg['prior_product']==receipt['product'] and leg['prior_plugin']==receipt['plugin'][PLUGIN],'origin_source')
    need(leg['native']==receipt['l43']['native'] and leg['table']==sha(old[RUNTIME]),'origin_native')
    need(all(data[k]==receipt[k] for k in ('l38','l41','l43','web','theta','calibration','asset','entry63','long','limits','source_listing')),'origin_fields')
    delta={key for key in old if old[key]!=files[key]}
    need(delta==REPLACE|{PLUGIN} and sorted(delta)==leg['changed'] and leg['reused']==86-len(delta),'origin_delta')
    projected=json.loads(numeric)
    active=projected['model']
    if tag=='L47':active.pop('gate196')
    reverted=dict(projected,name=receipt['name'],model=dict(active,recipe=[1,2,1,1,2,0]))
    base=uncompressed(old[MODEL],'origin_zlib')
    need(sha(base)==receipt['model_json'] and js(reverted,sort=False)==base,'origin_numeric')
    return dict(parent=ARCHIVE,receipt=RECEIPT,unchanged=leg['reused'],numerical=sha(base))
def once(raw,old,new):
    need(raw.count(old)==1,'origin_substitution')
    return raw.replace(old,new)
def functions(blob):
    return {s.name:ast.dump(s) for s in ast.parse(blob).body if isinstance(s,ast.FunctionDef)}
def parental(tag,pin,active):
    current=active[PROD]
    plugin=active[PLUGIN]
    need(sha(plugin)==pin['uncompressed'][PLUGIN],'origin_plugin')
    need(sha(current)==pin['uncompressed'][PROD],'origin_product')
    files,prior=baseline()
    body=files[PROD]
    name=pin['method']
    for field in ('NAME','MODEL_SHA','NUMERIC_SHA'):
        header=field.encode()+b' = '
        body=once(body,header+repr(literal(files[PROD],field)).encode()+b'\n',header+repr(literal(current,field)).encode()+b'\n')
    msg=b'Public XGJ-799 interface.'
    renamed=once(files[PLUGIN],msg,('Public '+name+' interface.').encode())
    base=functions(renamed)
    new=functions(plugin)
    need(all(new.get(k)==v for k,v in base.items()),'origin_declarations')
    if tag=='L46':
        body=once(body,b"if tuple(model['recipe']) != (1, 2, 1, 1, 2, 0):",b"if tuple(model['recipe']) != (-1, 5, 0, 0, 0, 0):")
        body=once(body,b'Expected XGJ-799 recipe',b'Expected XGO-5 recipe')
        need(plugin==renamed and current==body,'origin_inverse')
    else:
        need(tag=='L47','gate_method')
        # Parse the three registered string constants and five literal pairs. Never import the patch program.
        raw=known('runtime/light47/adapter47.py','222b8d9af086281a34854b7f72da7feb7d46b625a2295faace244c8a10a0fb5a')
        builder=ast.parse(raw)
        blocks={n.targets[0].id:ast.literal_eval(n.value) for n in builder.body
                if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','') in ('BRANCH','EXTRA','VALIDATE')}
        retain=next(n for n in builder.body if isinstance(n,ast.FunctionDef) and n.name=='retain')
        replacements=ast.literal_eval(next(t for t in retain.body if isinstance(t,ast.For)).iter)
        need(len(replacements)==5 and len(blocks)==3,'gate_sources')
        def block(start,end):
            need(body.count(start)==body.count(end)==1 and body.index(start)<body.index(end),'gate_boundaries')
            return body[body.index(start):body.index(end)]
        branch=block(b'            if not ae or (not possible and gate+.08<.70):',b'        def part64(')
        validation=block(b"            if tuple(model['recipe']) != (1, 2, 1, 1, 2, 0):",b"            (blocks, op) = decision64(doc, answer, model)")
        factory=block(b'@lru_cache(maxsize=1)\ndef _adjust_factory64():',b'def _run_plugin64(')
        restored=current
        bridge=plugin
        if pin['placement']=='plugin':
            seam=b'\nfrom functools import lru_cache\nfrom .product import _rt64_compile,_L64\n'
            need(bridge.endswith(seam+factory),'gate_f41_suffix')
            bridge=bridge[:-len(seam+factory)]
            restored=once(restored,b'        from .plugin64 import _adjust_factory64\n',b'')
            end=b'def _run_plugin64('
            restored=once(restored,end,factory+end)
        need(bridge==renamed+b'\n'+blocks['EXTRA'].encode(),'gate_ancestry')
        restored=once(restored,textwrap.indent(blocks['VALIDATE'],' '*12).encode(),validation)
        restored=once(restored,textwrap.indent(blocks['BRANCH'],' '*12).encode()+b'\n',branch)
        for before,after in reversed(replacements):restored=once(restored,after.encode(),before.encode())
        need(restored==body,'gate_inverse')
        need(set(new)==set(base)|{'signals196','margin196','features196','score196','below196','drop196'}|
             ({'_adjust_factory64'} if pin['placement']=='plugin' else set()),'gate_api')
        inner={fn.name:fn for fn in ast.parse(plugin).body if isinstance(fn,ast.FunctionDef)}
        op=ast.parse('round(abs(margin196(g)) + .75 * u, 10) < -.14',mode='eval').body
        need(ast.dump(inner['below196'].body[-1].value)==ast.dump(op),'gate_rule')
        get=ast.parse("below196(g,score196(features196(pair,original,g,raw),model['gate196']))",mode='eval').body
        need(ast.dump(inner['drop196'].body[-1].value)==ast.dump(get),'gate_select')
    return dict(parent=ARCHIVE,base_functions=len(base),identical=sum(new.get(k)==v for k,v in base.items()),body=sha(current),plugin=sha(plugin))
