"""Independent authored prose diagnostics of a precommitted package.

These results cannot enter fit or calibration. They are never pooled with
the acceptance test. Every answer belongs to a group of four.
"""
import argparse,json,time,os,sys,zipfile
from pathlib import Path
from tools.prose38 import rows
from tools.convert_labels_v3 import convert_pair
from tools.extract38 import enable_runtime,key
from tools.vectors38 import engine
from tools.corpus38 import signature,protections
from tools.data_quality import document_keys
from tools.scoreboard38 import ROOT,REPORT,export,concise,report,sha
from tools.naturalcheck38 import Cached
from spanver.support38 import guard_engine,guard_scores
from spanver.fact38 import Source,checksum

SCRIPT='7433bb302ac7f81fdb9f95c9c97e9f0fb20b53351e93e520a884b73c95a6ac81'
ROWS='f72a15d4c421645954fc93c1ca05fc2b333f8cabb994b487f880bb76d538488e'

def dataset():
    data=rows()
    digest=sha(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
    assert checksum('tools/prose38.py')==SCRIPT and digest==ROWS
    assert len(data)==72 and len(set(r['document_text']for r in data))==18
    assert sum(bool(x['spans'])for x in data)==54 and sum(len(x['spans'])for x in data)==116
    protected=protections()
    assert all((document_keys(x)|{signature(x['model_output']),signature(x['document_text'])}).isdisjoint(protected)for x in data)
    return data

def vector(task):
    start=time.monotonic()
    h=enable_runtime()
    data=dataset()
    model=engine(3)if task=='nli'else guard_engine(os.environ['SPANVER_NLI_HOME'],3)
    complete=[]
    for num,r in enumerate(data):
        d=r['document_text'];a=r['model_output'];src=Source(d)
        values=model.run(a,src,kind='top',limit=224) if task=='nli'else guard_scores(model,a,src)
        complete.append([key(a,d),values])
        if num%12==0:print(task,num,model.calls,round(time.monotonic()-start,1),flush=True)
    digest=export(ROOT/('prose-'+task+'.json'),complete)
    print('done',task,digest,model.calls,round(time.monotonic()-start,1),flush=True)

def archived(tag):
    # The same checksummed archive is used for all auxiliary validations of this trial.
    import importlib
    import zlib
    bundle=(ROOT/'bundles'/(tag+'.zip')).resolve()
    with zipfile.ZipFile(bundle)as z:
        data=json.loads(z.read('spanver/release38.json'))
        heads={k:z.read('spanver/heads38/'+k+'.z')for k in data['heads']}
    assert data['id']==tag and all(sha(v)==data['heads'][k]for k,v in heads.items())
    for k in list(sys.modules):
        if k=='spanver' or k.startswith('spanver.'):del sys.modules[k]
    sys.path.insert(0,str(bundle))
    from spanver.serve38 import Verifier
    assert Path(sys.modules['spanver.serve38'].__file__).resolve().is_relative_to(bundle)
    model=Verifier.__new__(Verifier)
    model.config=data['settings']
    assert model.config['encoder']=='native' and model.config['guard']
    model.models={k:json.loads(zlib.decompress(v))for k,v in heads.items()}
    return model,checksum(bundle)

def evaluate(tag):
    sample=dataset()
    canonical=[convert_pair(x)for x in sample]
    views=[json.loads((ROOT/('prose-'+key+'.json')).read_bytes())for key in ('nli','guard')]
    model,digest=archived(tag)
    boxes=[]
    for j,r in enumerate(sample):
        a=r['model_output'];d=r['document_text']
        assert all(v[j][0]==key(a,d)for v in views)
        model.net=Cached(views[0][j][1])
        model.guard=Cached(views[1][j][1])
        model.guard.index=0
        b=[(i,k)for i,k,p in model.decide(a,d)]
        assert model.guard.index==len(model.guard.items)
        boxes.append(b)
    table={label:report(data,boxes,domains=False)['total']for label,data in [('original',sample),('converted',canonical)]}
    record=dict(id=tag,source=SCRIPT,examples=ROWS,bundle=digest,documents=18,pairs=len(sample),
        method='independent supplementary development check, cached NLI and guard',**table)
    lock=export(REPORT/('prose-'+tag+'.json'),record)
    print(tag,lock)
    for k,v in table.items():print(k,concise(v))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('task')
    task=p.parse_args().task
    if task in ('nli','guard'):vector(task)
    elif task=='check':print('allowed',len(dataset()))
    else:evaluate(task)
