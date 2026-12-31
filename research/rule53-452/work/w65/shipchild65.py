"""Isolated interpreter for a complete candidate. No model overrides. Metadata and token audit."""
import json,zlib,sys,os,hashlib,re,math,struct
from pathlib import Path
from collections import Counter
def H(b):return hashlib.sha256(b).hexdigest()
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
pwd=Path.cwd().resolve()
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert pwd.drive=='F:' and Path(os.environ['TEMP']).drive=='F:' and pwd.name=='expanded'
opened=set()
def audit(event,args):
    if event.startswith('socket.') or event in ('os.system','subprocess.Popen','os.remove','os.mkdir','os.rmdir','os.rename'):
        raise RuntimeError('offline read-only inference')
    if event=='open':
        path,mode,flags=args
        if flags & (os.O_TRUNC|os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_APPEND):raise RuntimeError('output to pipe only')
        if isinstance(path,(str,bytes)):
            p=Path(os.fsdecode(path))
            if p.name.lower() in ('splits.json','semantic_acceptance.json') or p.suffix in ('.jsonl','.parquet'):raise RuntimeError('data forbidden')
            if p.suffix.lower() in ('.json','.dat','.zlib','.z','.pt','.bin','.csv','.npz'):
                p=p.resolve()
                assert pwd in p.parents
                opened.add(p.relative_to(pwd).as_posix())
sys.addaudithook(audit)
manifest=(pwd/'SHA256SUMS.txt').read_bytes()
signature,fast_digest,name=sys.argv[1:]
assert H(manifest)==signature
index=dict((n,h)for h,n in (x.split('  ',1) for x in manifest.decode('ascii').splitlines()))
assert set(index)=={p.relative_to(pwd).as_posix() for p in pwd.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
for n,h in index.items():
    p=pwd/n
    assert p.resolve()==p and pwd in p.parents and H(p.read_bytes())==h
opened.clear()
sys.path.insert(0,str(pwd))
from spanver import product,rule53,evidence34,feat65
assert rule53.NAME==name and H(dump(evidence34._FAST_PARAMS))==fast_digest
assert product.select is evidence34.select
batch=json.loads(zlib.decompress(sys.stdin.buffer.read()))
output=[];routes=Counter();counter=0
for a,d in batch:
    assert type(a)==type(d)==str
    r=product.verify(a,d,backend='compact')
    m=r['meta']
    assert math.isfinite(m.pop('elapsed_ms'))
    assert m['backend']=='compact' and m['method']==m['path']==evidence34.route(a,d)
    assert m['answer_len']==len(a) and m['doc_len']==len(d) and m['n_spans']==len(r['spans'])
    assert m['rule_variant']==name and m['token_feature_schema']=='compact-align65-whitespace-v1'
    assert len(m['token_feature_means'])==5 and all(math.isfinite(v) for v in m['token_feature_means'])
    toks=list(feat65.iter_tokens(a,d))
    assert len(toks)==m['tokens']==len(a.split())>0
    for (l,h,t),q in zip(toks,re.finditer(r'\S+',a),strict=True):
        assert (l,h)==(q.start(),q.end()-1) and len(t)==5 and all(math.isfinite(z)for z in t)
    mean=[math.fsum(q[2][j]for q in toks)/len(toks)for j in range(5)]
    assert max(abs(l-h) for l,h in zip(mean,m['token_feature_means']))<=1e-10
    counter+=5*len(toks)
    for s in r['spans']:
        i,j=s['start'],s['end']
        assert type(i)==type(j)==int and 0<=i<=j<len(a)
        assert 0<=s['risk']<=1 and 0<=s['confidence']<=1 and type(s['type'])==str
    assert r['answer_risk']==round(max((s['risk']for s in r['spans']),default=0.),4)
    assert m['reliability']==round(1-r['answer_risk'],6) and 0<=r['ai_share']<=1
    routes[m['method']]+=1
    output.append(r)
for mod,item in list(sys.modules.items()):
    if mod=='spanver' or mod.startswith('spanver.'):
        assert (pwd/'spanver') in Path(item.__file__).resolve().parents
stats=dict(version=sys.version.split()[0],executable=H(Path(sys.executable).read_bytes()),paths=routes,
    outputs=output,calls=len(output),scalar_features=counter,files=sorted(opened),fast=fast_digest,manifest=signature)
sys.stdout.buffer.write(zlib.compress(dump(stats),3))
