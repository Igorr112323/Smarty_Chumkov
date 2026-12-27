from compiler63 import *
from compiler63 import modules as old_modules
SPEED='83b59a80effd73dd93ad04e13925f741f724dd3f1f2128ca50d3f3896fd29a32'
CPP='bundle63.py'
def subset(file,names):
    text=(CODE/file).read_text('utf8')
    lines=text.splitlines(True)
    source=[]
    picked=[]
    for node in ast.parse(text).body:
        key=node.name if isinstance(node,ast.FunctionDef) else (node.targets[0].id if isinstance(node,ast.Assign) else '')
        if key in names:
            picked.append(key)
            source.append(''.join(lines[node.lineno-1:node.end_lineno]))
    assert sorted(picked)==sorted(names)
    return '\n'.join(source)
def fast_product():
    assert plan('speed')==SPEED
    text=(CODE/PRODUCT).read_text('utf8')
    before='    from .entry63 import analyze\n    spans,stats=analyze(answer,document,model)'
    after="""    text=_HDR.sub('\\n',document)
    if answer.strip() in text:
        spans,stats=_citation(answer,text,model['weights']['theta'],model['name'])
    else:
        from .entry63 import analyze
        spans,stats=analyze(answer,document,model)"""
    assert text.count(before)==1
    parts=[text.replace(before,after),'import re, math\nfrom .module import stem',
        subset('ground63.py',('_TOK','_HDR','_DEC','_STOP','_PUN','_norm','_next_counts','channels')),
        subset('entry63.py',('NAMES','token_risk')),(CODE/'citation63.py').read_text('utf8')]
    out='\n'.join(parts).encode()
    compile(out,'spanver/product.py','exec')
    return out

def tuned(stage):
    page=deployable(stage)
    page['spanver/product.py']=fast_product()
    return page

def product(item,key='full'):
    obj=configuration(item,key)
    resource=encode(obj)
    assert jbytes(decode(resource))==jbytes(obj)
    code=dict(baseline_files())
    code.update(tuned(item['stage']))
    code['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode()
    code['spanver/compact63.dat']=resource
    labels=dict(MODEL_SHA=rawhash(resource),CALIBRATION_SHA=rawhash(code['spanver/share_calibration.json']),NAME=item['name'])
    code['spanver/release63.py']=''.join(k+' = '+repr(v)+'\n' for k,v in labels.items()).encode()
    omit=[]
    for name in (None,'splits.json','ranker_weights_v26.zlib','model_head.json','ranker_weights.json'):
        if name is not None:
            omit.append(name)
            code.pop('spanver/'+name)
        code['README.txt']=documentation(item,omit)
        code.pop('SHA256SUMS.txt',None)
        code['SHA256SUMS.txt']=manifest(code)
        archive=zipped(code)
        if len(archive)<=600000:break
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert not z.testzip()
        assert len(code)==len(z.namelist()) and all(z.read(n)==v for n,v in code.items())
    meta=dict(item,sha256=rawhash(archive),bytes=len(archive),name=item['name'],version=VERSION,
            estimator=FROZEN,raw_weights=digest(obj['weights']),theta=digest(obj['weights']['theta']),
            configuration_sha256=digest({k:v for k,v in obj.items() if k!='weights'}),
            numerical_config_sha256=digest(obj),model_sha256=labels['MODEL_SHA'],model_bytes=len(resource),
            code=digest({n:rawhash(v) for n,v in code.items() if n.endswith('.py')}),
            internal_bytes=sum(map(len,code.values())),calibration=labels['CALIBRATION_SHA'],
            original=BASE,web=rawhash(code['spanver/web.py']),omitted_legacy=omit,zip_ok=len(archive)<=600000,
            files=len(code),compiler=sha(CODE/CPP))
    return archive,meta

