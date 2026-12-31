"""Signed-off tiny memory mock. No product, generator, corpus, disk archive or subprocess."""
import ast
from copy import deepcopy
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import platform
import sys
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import kernel65 as k

NAME = 'fixture-variant'
FAKE = '0'*64
PINS = {k.VERSIONS[0]:'1'*64,k.VERSIONS[1]:'2'*64}
TODAY = datetime(2026,12,31,tzinfo=timezone.utc)


def blocked(code, fn, *args):
    try:
        fn(*args)
    except k.Block as error:
        assert str(error)==code, (str(error),code)
        return 1
    raise AssertionError('expected rejection '+code)


def guard(event,args):
    if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.startfile','os.exec',
                                               'os.spawn','os.remove','os.mkdir','os.rename'):
        raise AssertionError('unexpected test activity')
    if event=='open':
        f,mode,_ = args
        if not isinstance(f,str) or mode not in ('r','rb'):
            raise AssertionError('unexpected test I/O')
        p = Path(f)
        if not (p.parent==HERE and p.name in ('kernel65.py','apply65.py','check_functional65.py')):
            if not (p.is_relative_to(Path(sys.base_prefix)) and p.suffix in ('.py','.pyc','.pyd','.zip')):
                raise AssertionError('test input denied')


def frozen_mock():
    return dict(schema='D65-frozen-v1',utc=TODAY.isoformat(),decision_sha256='3'*64,method=NAME,
                box='package/fixture/copy-1',zip_sha256='4'*64,receipt_sha256='5'*64,
                controller_sha256='6'*64,python_sha256=dict(PINS))


def check_manifest():
    m = frozen_mock()
    assert k.manifest(k.encode(m),k.sha(k.encode(m)),TODAY)==m
    bad = blocked('manifest.pin',k.manifest,k.encode(m),FAKE,TODAY)
    for patch,code in (
        (dict(extra=0),'manifest.schema'),(dict(controller_sha256='broken'),'manifest.hashes'),
        (dict(python_sha256={s:FAKE for s in k.VERSIONS}),'manifest.python'),
        (dict(utc='2027-01-01T00:00:00Z'),'manifest.future'),
        (dict(method=' '),'manifest.method'),(dict(box='package/../copy-1'),'manifest.box'),
        (dict(box='elsewhere/fixture/copy-1'),'manifest.box'),(dict(box='package/tmp/copy-2'),'manifest.box')):
        data = k.encode(dict(m,**patch))
        bad += blocked(code,k.manifest,data,k.sha(data),TODAY)
    return bad


def blank_container(rule=None, broken=False):
    # Only non-executable markers and inert literals for the AST reader. No import or extraction.
    files = {'spanver/__init__.py':b"__version__='0.2.3'\n",
             k.PRODUCT:b"BACKENDS=('compact','model','lexical')\nLIMIT=2000000\n",
             k.RULE:rule or b"NAME='fixture-variant'\n",
             'spanver/web.py':b'','spanver/evidence34.py':b'','spanver/feat65.py':b''}
    files[k.INDEX]=b'bad\n' if broken else ''.join(k.sha(files[n])+'  '+n+'\n' for n in sorted(files)).encode()
    members = {name:k.sha(v) for name,v in files.items()}
    lookup = k.encode(members)
    stream = BytesIO()
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            z.writestr(name,files[name])
    blob = stream.getvalue()
    r = dict(zip=k.sha(blob),zip_ok=True,bytes=len(blob),margin=k.LIMIT-len(blob),members=k.sha(lookup),
             config='7'*64,builder='8'*64,approved='9'*64,files=len(files),mode='fixture',
             manifest=members[k.INDEX],code=members[k.PRODUCT],active_config=members[k.RULE],
             web=members['spanver/web.py'],recipe=dict(baseline=k.BASE,method=NAME,fold='full',
             route='fixture',fast='a'*64))
    record = k.encode(r)
    m = dict(frozen_mock(),zip_sha256=k.sha(blob),receipt_sha256=k.sha(record))
    return m,record,lookup,blob


def check_container():
    m,rt,lookup,blob = blank_container()
    rec,index,files = k.inspect_bundle(m,rt,lookup,blob)
    assert set(files)==set(index)
    bad = blocked('receipt.pin',k.inspect_bundle,m,rt+b' ',lookup,blob)
    bad += blocked('package.pin',k.inspect_bundle,m,rt,lookup,blob+b' ')
    bad += blocked('receipt.members',k.inspect_bundle,m,rt,lookup+b' ',blob)
    bad += blocked('package.manifest',k.inspect_bundle,*blank_container(broken=True))
    bad += blocked('package.literals',k.inspect_bundle,*blank_container(b"NAME='unregistered'\n"))
    bad += blocked('package.repeated',k.inspect_bundle,*blank_container(b"NAME='fixture-variant'\nNAME='fixture-variant'\n"))
    for patch,code in ((dict(recipe=dict(rec['recipe'],fold=0)),'receipt.method'),
                       (dict(active_config=FAKE),'receipt.code'),
                       (dict(zip_ok=False),'receipt.dimensions')):
        altered = k.encode(dict(rec,**patch))
        bad += blocked(code,k.inspect_bundle,dict(m,receipt_sha256=k.sha(altered)),altered,lookup,blob)
    for name in ('../file.py','spanver/../file.py','spanver/file.csv','spanver/aux.json','not-package.py'):
        bad += blocked('package.path',k.check_name,name)
    return bad,m,rec,index


def mark(i,j,t='number'):
    return dict(start=i,end=j,type=t)


def miniature():
    rows = []
    preds = []
    for i in range(4):
        doc = '△'+str(i)
        for pos in (True,False) if i%2 else (False,True):
            answer = '🔷A\u00a0Бe\u0301'+str(i)+str(int(pos))
            spans = ([mark(0,1)]+([mark(4,5,'entity')] if i==3 else [])) if pos else []
            rows.append(dict(group='tiny',case='q'+str(i)+'-'+str(int(pos)),document_text=doc,
                             model_output=answer,spans=spans))
            if not pos:
                observed = [mark(0,0)] if i==1 else []
            else:
                observed = ([mark(0,1)], [mark(0,3,'scope')], [],
                            [mark(0,1),mark(4,5,'entity'),mark(4,5,'entity')])[i]
            preds.append(observed)
    return rows,preds


def mock_outputs(items, predictions):
    result = []
    for (text,doc),marks in zip(items,predictions,strict=True):
        risk = 0.625 if marks else 0.
        spans = [dict(m,risk=risk,confidence=.7) for m in marks]
        meta = dict(backend='compact',method='fixture',path='fixture',rule_variant=NAME,
                    n_spans=len(spans),doc_len=len(doc),answer_len=len(text),reliability=1-risk,
                    tokens=len(text.split()),token_feature_schema='compact-align65-whitespace-v1',
                    token_feature_means=[0.,.1,.2,.3,.4])
        result.append(dict(meta=meta,spans=spans,answer_risk=risk,ai_share=.5))
    return result


def message(data):
    return zlib.compress(k.dump(data),2)


def check_pipe(m,rec,index,items,predictions):
    outputs = mock_outputs(items,predictions)
    common = dict(manifest=rec['manifest'],fast=rec['recipe']['fast'],paths=dict(fixture=len(items)),
                  outputs=outputs,calls=len(items),files=[],scalar_features=5*sum(len(x[0].split()) for x in items))
    batches = []
    for v in k.VERSIONS:
        data = dict(common,version=v,executable=PINS[v])
        params = (v,m,rec,index,items)
        batches.append(k.unpack(0,b'',message(data),*params))
    assert k.compare(*batches)['equal_fields']
    other = deepcopy(batches[0])
    other[0]['meta']['token_feature_means'][0]=1e-10
    assert k.compare(outputs,other)['mean_max_abs']==1e-10
    other[0]['meta']['token_feature_means'][0]=1.0001e-10
    bad = blocked('abi.means',k.compare,outputs,other)
    other = deepcopy(outputs)
    other[-2]['spans']= []
    assert other!=outputs
    bad += blocked('abi.fields',k.compare,outputs,other)
    original = message(data)
    bad += blocked('worker.exit',k.unpack,1,b'',original,*params)
    bad += blocked('worker.exit',k.unpack,0,b'diagnostic',original,*params)
    bad += blocked('worker.framing',k.unpack,0,b'',original[:-1],*params)
    bad += blocked('worker.framing',k.unpack,0,b'',original+original,*params)
    bad += blocked('json.duplicate',k.packet,zlib.compress(b'{"x":1,"x":2}'))
    bad += blocked('json.nonfinite',k.packet,zlib.compress(b'{"x":NaN}'))
    for patch,code in (
        (dict(version='unknown'),'worker.identity'),(dict(calls=0),'worker.calls'),
        (dict(files=['other']),'worker.origin'),(dict(executable=FAKE),'worker.identity'),
        (dict(fast=FAKE),'worker.identity'),(dict(manifest=FAKE),'worker.identity'),
        (dict(extra=1),'worker.envelope'),(dict(scalar_features=-1),'worker.counts')):
        bad += blocked(code,k.unpack,0,b'',message(dict(data,**patch)),*params)
    for key,value,reason in [('rule_variant','other','worker.method'),('exception','x','worker.failure'),
                             ('answer_len',0,'worker.lengths'),('reliability',.33,'worker.scores'),
                             ('tokens',0,'worker.features')]:
        altered = deepcopy(data)
        altered['outputs'][0]['meta'][key] = value
        bad += blocked(reason,k.unpack,0,b'',message(altered),*params)
    altered = deepcopy(data)
    altered['outputs'][1]['spans'][0]['end'] = len(items[1][0])
    bad += blocked('worker.span',k.unpack,0,b'',message(altered),*params)
    return bad,batches[0]


def check_counts(rows,outputs):
    assert k.match([mark(0,3),mark(0,1)],[mark(0,1),mark(2,3)])==[(0,0)]
    assert k.match([mark(0,1),mark(0,3)],[mark(0,1),mark(2,3)])==[(0,0),(1,1)]
    assert k.match([mark(0,3)],[mark(0,4),mark(0,3)])==[(0,1)]
    assert not k.match([mark(0,4)],[mark(0,1)])
    assert k.match([mark(3,3)],[mark(3,3)])==[(0,0)]
    assert k.confusion(0,0,0,None)['f1'] is None and k.frac(0,0) is None
    summary,private = k.totals(rows,outputs)
    assert summary['fragments']==dict(TP=4,FP=2,FN=1,TN=None,precision='2/3',recall='4/5',f1='8/11',fpr=None)
    assert summary['answers']==dict(TP=3,FP=1,FN=1,TN=3,precision='3/4',recall='3/4',f1='3/4',fpr='1/4')
    for name,n,d,rate in (('strict',5,8,'5/8'),('clean',3,4,'3/4'),('positive',2,4,'1/2'),
                          ('both',1,4,'1/4'),('type_given_match',3,4,'3/4'),('exact_typed_positive',1,4,'1/4')):
        assert summary[name]==dict(correct=n,total=d,value=rate)
    assert not k.private_table(private)
    synthetic = {g:dict(n=8,empty=3,detected=4,exact_typed=5,both=b)
                 for g,b in [('a',1),('b',3),('c',5)]}
    table = k.private_table(synthetic)
    assert all(r['both'] is None for r in table.values()) and table['b']['empty']['value']=='3/8'
    synthetic['b']['both']=7
    table = k.private_table(synthetic)
    assert table['a']['both'] is None and table['b']['both'] is None and table['c']['both']['value']=='5/8'
    public = k.encode(summary)
    assert all(row[x].encode() not in public for x in ('case','document_text','model_output','group') for row in rows)
    return k.sha(public)


def main():
    assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.flags.utf8_mode and platform.python_version() in k.VERSIONS and Path.cwd()==HERE
    sys.addaudithook(guard)
    ast.parse((HERE/'apply65.py').read_text('utf-8'))
    bad = check_manifest()
    failed,m,rec,index = check_container()
    bad += failed
    rows,predictions = miniature()
    assert k.data_shape(rows)==(8,4,5,1,(4,))
    bad += blocked('stream.count',k.projected,rows,FAKE)
    altered = deepcopy(rows)
    altered[1]['spans'][0]['start']=-1
    bad += blocked('row.interval',k.data_shape,altered)
    items = k.text_only(rows)
    assert items==[[row['model_output'],row['document_text']] for row in rows]
    assert all(a[0]=='🔷' and a[4:6]=='e\u0301' for a,_ in items)
    failed,outputs = check_pipe(m,rec,index,items,predictions)
    bad += failed
    signature = check_counts(rows,outputs)
    assert not any(name=='spanver' or name.startswith('spanver.') or 'generate65' in name for name in sys.modules)
    return dict(result='pass',version=platform.python_version(),kind='memory mock only',mock_reports_sha256=signature,
                mock_rows=8,expected_denials=bad,product_calls=0,subprocesses=0,generated_d65_rows=0)


if __name__=='__main__':
    try:
        print(json.dumps(main(),sort_keys=True,separators=(',',':')))
    except BaseException as exc:
        error = exc.__traceback__
        lines = []
        while error:
            lines.append([error.tb_frame.f_code.co_name,error.tb_lineno])
            error = error.tb_next
        print(json.dumps(dict(result='failed',type=type(exc).__name__,lines=lines)))
        raise SystemExit(1)
