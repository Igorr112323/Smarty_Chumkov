from pathlib import Path
import sys,copy
sys.path.insert(0,str(Path.cwd()))
import guard3 as g
g.trusted(g.HERE/'stage3.py','f792c4ecabcedd225c29c32cf2c137a82a6e7f0c13a51d9e3229a0f6a92daa2e')
import stage3 as stage
files,meta=g.verified()
snapshot=files.copy(),copy.deepcopy(meta)
out,record=stage.apply(files,meta)
g.need(stage.apply(files,meta)==(out,record) and (files,meta)==snapshot,'deterministic fresh mapping')
g.need(record['route']==meta['route']+'+lean3','new route')
g.need({k for k in out if files[k]!=out[k]}==set(stage.CHANGED),'known delta')
g.need(all(out[k] is files[k] for k in files if k not in stage.CHANGED),'only new sources')
g.need(all(record[k]==meta[k]for k in meta if k!='route'),'earlier metadata')
proof=record['lean3']
g.need(set(proof['changes'])==set(stage.CHANGED),'members')
for k,v in proof['changes'].items():g.need(v==dict(before=g.H(files[k]),after=g.H(out[k])),'signed deltas')

import ast,zlib,zipfile
def mutations():
    failures=[]
    def reject(k,f,m):
        try:stage.apply(f,m)
        except ValueError:failures.append(k)
        else:raise ValueError('accepted '+k)
    for k in ('route','lean_program','lean_version','fast','method'):
        reject(k,files,dict(meta,**{k:'mismatch'}))
    reject('repeat',out,record)
    reject('unregistered',files,dict(meta,lean3={}))
    for k in [stage.EV,stage.RULE,'spanver/share_calibration.json',*('spanver/'+k+'.py'for k in stage.FIXED)]:
        f,m=files.copy(),copy.deepcopy(meta)
        f[k]+=b'\n'
        if k in m['lean']['changes']:m['lean']['changes'][k]['after']=g.H(f[k])
        reject('source '+k,f,m)
    for k in ('literal','code','curve','adapter'):
        m=copy.deepcopy(meta)
        m['lean'][k]='0'*64
        reject('proof '+k,files,m)
    return failures
def synthetic():
    # Structural stand-ins. No external parameters or execution of either adapter.
    header="""from functools import lru_cache
NAME = 'rule53-probe-1'
PARAM = (0,)
@lru_cache(maxsize=1)
def _context():
    return ()
def transform(spans,answer,document,*,after=None):
"""
    continuation="""    from .evidence34 import _FAST_PARAMS
    from . import example as post
    result=post.restore(spans,answer,document,PARAM,fast=(_FAST_PARAMS,_context))
    return result if after is None else after(result,answer,document)
"""
    controls={}
    for label,early in (('context',''),('semantic','    immediate=_direct(spans,answer,document)\n    if immediate is not None:return immediate\n')):
        raw=(header+early+continuation).encode()
        ast.parse(raw)
        f,m=files.copy(),copy.deepcopy(meta)
        f[stage.RULE]=raw
        m['method']='rule53-probe-1'
        m['lean']['adapter']=g.H(raw)
        v,r=stage.apply(f,m)
        g.need(v[stage.RULE] is raw and r['lean3']['adapter']==g.H(raw) and
               r['lean3']['changes']==proof['changes'],'adapter pass-through')
        controls[label]=g.H(raw)
    return controls
def estimate():
    def size(raw,level):
        compressor=zlib.compressobj(level,zlib.DEFLATED,-15)
        return len(compressor.compress(raw)+compressor.flush())
    def sums(src):
        return ''.join(g.H(v)+'  '+k+'\n' for k,v in sorted(src.items())).encode()
    base=dict(files,**{'SHA256SUMS.txt':sums(files)})
    newer=dict(out,**{'SHA256SUMS.txt':sums(out)})
    with zipfile.ZipFile(g.TECH/'spanver-0.2.3+rule53.zip') as z:
        g.need(len(z.infolist())==len(base) and set(z.namelist())==set(base),'zip members')
        observed={k:z.getinfo(k).compress_size for k in proof['changes']}
    delta=list(stage.CHANGED)+['SHA256SUMS.txt']
    results={}
    for level in (6,9):
        before={k:size(base[k],level) for k in delta}
        after={k:size(newer[k],level) for k in delta}
        results[level]=dict(before=before,after=after,growth=sum(after.values())-sum(before.values()),
                        exact_for_changed_sources=all(before[k]==v for k,v in observed.items()))
    return dict(plain_growth=sum(len(newer[k])-len(base[k]) for k in delta),
                unchanged_names=True,compression=zlib.ZLIB_RUNTIME_VERSION,estimates=results)
def build(name):
    g.need(name=='v1','registered variant')
    errors=mutations()
    controls=synthetic()
    limits=estimate()
    receipt=dict(protocol='L3.1',variant=name,source=g.PIN[g.SRC+'/members.json'],proof=proof,
       changes=proof['changes'],before=meta['route'],after=record['route'],size=limits,
       abi=sys.version.split()[0],reject=errors,static_adapters=controls,zip_build=False,timing=False)
    local=g.TMP/name
    g.need(local.parent==g.TMP and not local.exists() and local.resolve()==local,'new variant')
    local.mkdir()
    for k,v in sorted(out.items()):
        path=local/k
        g.need(path.resolve()==path and path.is_relative_to(local/'spanver') if k!='README.txt'
               else path==local/'README.txt','output name')
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(v)
        g.trusted(path,g.H(v))
    data=g.js(receipt)+b'\n'
    with (local/'metadata.json').open('xb') as f:f.write(data)
    g.trusted(local/'metadata.json',g.H(data))
    return dict(receipt=g.H(data),summary=receipt)
if __name__=='__main__':print(g.js(build(sys.argv[1])).decode())
