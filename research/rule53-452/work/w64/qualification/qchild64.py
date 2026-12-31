"""One published detector, supplied fold weights only, in an isolated CPython."""
from pathlib import Path
import sys,os,hashlib,math,json,struct
def deny(e,a):
    if e.startswith('socket.') or e in ('os.system','subprocess.Popen','os.spawn'):
        raise PermissionError('offline only')
sys.addaudithook(deny)
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
root=Path.cwd().resolve()
assert root.drive.upper()=='F:'
sys.path.insert(0,str(root))
from spanver import product as pt
import spanver
assert Path(pt.__file__).resolve()==root/'spanver/product.py' and spanver.__version__=='0.4.1'
def signature(items):
    h=hashlib.sha256()
    for l,r,f,z in items:h.update(struct.pack('<II6d',l,r,*f,z))
    return h.hexdigest()
def fit_call(record,a,d):
    res=pt.verify_fold(a,d,record)
    meta=res['meta']
    rows=list(pt.token_rows64(a,d,record['theta']))
    assert meta['tokens']==len(rows)
    sums=[0.]*5;estimate=0.
    for l,r,t,v in rows:
        for j in range(5):sums[j]+=t[j]
        estimate+=v
    assert [round(t/len(rows),10) for t in sums]==meta['token_feature_means']
    assert round(estimate/len(rows),10)==meta['mean_token_risk']
    return res,signature(rows)
def main():
    payload=json.load(sys.stdin)
    assert pt.NAME==payload['name']
    assert payload['packages']==pt.NUMERIC_SHA
    assert len(payload['weights'])==10
    assert pt._load.cache_info().currsize==0
    results={}
    for scope,indices in payload['lookup'].items():
        answer=[]
        for row,[text,doc] in zip(indices,payload['data'],strict=True):
            cfg=payload['weights'][row]
            result,h=fit_call(cfg,text,doc)
            answer.append((h,result))
        results[scope]=answer
    assert pt._load.cache_info().currsize==0
    assert not any(x in sys.modules for x in ('numpy','scipy','torch','sklearn'))
    raw=dict(method=pt.NAME,version=spanver.__version__,python=sys.version.split()[0],
       no_full_fit=True,results=results)
    sys.stdout.buffer.write(json.dumps(raw,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode())
if __name__=='__main__':main()
