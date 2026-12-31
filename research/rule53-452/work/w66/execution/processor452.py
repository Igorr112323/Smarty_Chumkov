"""Bounded text-only child. All report-level metrics are calculated by the parent."""
import os,sys,json,hashlib,re,zipfile,math
from pathlib import Path
RUN=Path(__file__).resolve().parent
ROOT=RUN.parent
PLAN='7926445970ce0f2af73bcae4fbef2f2960d83b5f350e10bd40441e63a271ec94'
RECIPE='9ec11b0b2557f56defd65c5839246f305836895d872e2f3936ee7b42cfe3d63b'
WEB='e4ce85ec415c0358daf50c94c56449d8e066462b529a95a4651bc86eac574148'
ORIGIN='aa3c39077a47cb7afc2863575370ff299808eb98fa85e214e471c08b15964bbb'
assert RUN==Path('F:/Smarty_Chumkov_work/work/w66/execution')and __debug__ and sys.dont_write_bytecode
assert sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and Path(os.environ['TEMP']).drive=='F:'
def detect(event,args):
    if event=='open'and type(args[0])in(str,bytes):
        name=os.fsdecode(args[0]).lower().replace(chr(92),'/')
        if args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_APPEND|os.O_TRUNC):raise RuntimeError('Read only')
        if (name.endswith(('.jsonl','.parquet','.ndjson','/splits.json','/semantic_acceptance.json'))
           or any(s in name for s in ('/qualification/','/validation/','/held','/m7/','/m8/','/test301','/work/repo/','/extra/'))):
            raise RuntimeError('Unapproved source')
    if event in ('os.system','subprocess.Popen','os.startfile','os.remove','os.rmdir','os.rename') or event.startswith('socket.'):
        raise RuntimeError('No process, write or network')
sys.addaudithook(detect)
def digest(data):return hashlib.sha256(data).hexdigest()
def stable(p,s=None):
    assert p.is_file()and not p.is_symlink()and p.resolve()==p and p.stat().st_nlink==1
    data=p.read_bytes()
    if s is not None:assert digest(data)==s,p.name
    return data
def authorized(path,s):
    stable(RUN/'plan.md',PLAN)
    stable(ROOT/'ordered/shipping/plan.md','663fb55fc77262265381aec907b52a238f59c0e15063f539e6117ed89f087c94')
    assert path.resolve()==path and path.is_absolute()and ROOT in path.parents
    if path==ROOT/'origin':
        assert s==ORIGIN
        return path,json.loads(stable(ROOT/'origin.json',s))['files'],None
    assert ROOT/'shipment' in path.parents
    r=json.loads(stable(path/'receipt.json',s))
    assert r['code']==RECIPE and r['web']==WEB and r['origin']==ORIGIN and r['zip_ok']and r['bytes']<=600000
    index=json.loads(stable(path/'members.json',r['members']))
    assert r['ordered_plan']=='663fb55fc77262265381aec907b52a238f59c0e15063f539e6117ed89f087c94'and r['method']=='rule53-ordered-452'
    assert r['recipe']['decision']=='ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d'and r['recipe']['index']==452
    assert r['option']==[1,'V',.36,2,.44,0]and r['mode']=='ordered+relation'
    assert len(index)==126 and r['manifest']==index['SHA256SUMS.txt']and r['config']==index['spanver/rule53.py']
    assert index['spanver/learn66.json']==r['model']and index['spanver/web.py']==WEB
    archive=path/'spanver-0.2.3+rule53.zip'
    assert len(stable(archive,r['zip']))==r['bytes']
    with zipfile.ZipFile(archive)as z:
        assert len(set(s.casefold()for s in z.namelist()))==len(index)and z.namelist()==sorted(index)
        for k,v in index.items():assert digest(z.read(k))==v
    return path/'expanded',index,r
def tree(root,index):
    assert set(p.relative_to(root).as_posix()for p in root.rglob('*')if p.is_file())==set(index)
    for n,h in index.items():
        assert '..'not in n and not n.startswith('/')and (root/n).resolve()==root/n
        stable(root/n,h)
    assert stable(root/'SHA256SUMS.txt')==''.join(index[k]+'  '+k+'\n'for k in sorted(index)if k!='SHA256SUMS.txt').encode()
def minimal(out):
    return [{k:v[k]for k in ('start','end','type','risk','confidence')if k in v}for v in out]
def invoke(path,sig,mode):
    assert mode in ('technical','open','old','author')
    root,index,r=authorized(Path(path),sig)
    assert (mode=='old')==(r is None)
    tree(root,index)
    assert not any(m=='spanver'or m.startswith('spanver.')for m in sys.modules)
    sys.path.insert(0,str(root))
    from spanver import product,rule53,evidence34 as ev
    if r:
        assert rule53.NAME==r['method']and tuple(r['option'])==rule53.OPTION66
        assert (not r['recipe']['test'])if mode=='open'else True
        assert (r['fold']!='full')if mode=='open'else True
    else:assert rule53.NAME=='rule53-vessel-2'
    if mode!='open':
        from spanver._rules53.rule53 import transform as basic
        from spanver.module import lexical_session
    inputs=json.loads(sys.stdin.buffer.read())
    assert type(inputs)is list and 0<len(inputs)<=551
    out=[]
    for x in inputs:
        assert type(x)is list and len(x)==2 and all(type(v)is str for v in x)
        a,d=x
        pred=product.verify(a,d)
        res=pred['spans'];meta=pred['meta']
        assert meta['rule_variant']==rule53.NAME and meta['n_spans']==len(res)
        assert meta['tokens']==sum(1 for _ in re.finditer(r'\S+',a))
        assert len(meta['token_feature_means'])==5 and all(math.isfinite(y)for y in meta['token_feature_means'])
        assert meta['offsets']=='unicode-zero-based-inclusive'
        assert pred['answer_risk']==round(max((float(y['risk'])for y in res),default=0.),4)
        assert 0.<=pred['ai_share']<=1. and meta['ai_authorship_verified']is False
        for e in res:
            assert 0<=e['start']<=e['end']<len(a) and 0<=e['risk']<=1 and 0<=e['confidence']<=1
        item=dict(output=minimal(res),share=pred['ai_share'],count=meta['tokens'],means=meta['token_feature_means'],path=meta['method'])
        if mode!='open':
            assert ev.summary(a,d)['token_feature_means']==meta['token_feature_means']
            with ev.alignment_scope(a,d):
                raw=ev.select(a,d)
                with lexical_session():o=basic(raw,a,d)
                v=rule53._vessel66(raw,a,d)if r else rule53.transform(raw,a,d)
                item.update(raw=minimal(raw),O=minimal(o),V=minimal(v))
                if r:
                    from spanver.relation66 import resolve
                    head=rule53._selected66(raw,a,d);proof=resolve(a,d)if rule53._gate66(a,d)else None
                    assert (head if proof is None else proof)==res
                    item['head']=minimal(head)
                    item['relation']=None if proof is None else minimal(proof)
                else:assert v==res
        out.append(item)
    tree(root,index)
    count=0
    for n,obj in list(sys.modules.items()):
        if n=='spanver'or n.startswith('spanver.'):
            q=Path(obj.__file__)
            assert q.resolve()==q and root in q.parents
            k=q.relative_to(root).as_posix()
            assert digest(stable(q))==index[k]
            count+=1
    return dict(program=digest(stable(Path(__file__))),receipt=sig,runtime=sys.version.split()[0],files=len(index),
        imports=count,loaded=True,count=len(out),items=out)
if __name__=='__main__':
    result=invoke(*sys.argv[1:])
    sys.stdout.buffer.write(json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
