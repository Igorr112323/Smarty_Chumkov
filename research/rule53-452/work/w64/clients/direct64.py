"""Isolated ZIP reference, answer schema and independent per-token pass on synthetic inputs."""
import sys,os,hashlib,json,math,re,struct
from pathlib import Path
def no_outbound(event,args):
    if event.startswith('socket.') or event in ('os.system','os.spawn','subprocess.Popen'):
        raise PermissionError('local reference only')
def verify_tokens(product,record,answer,doc):
    features=('attention_entropy_normalized','document_attention_mass','context_cosine','surprisal_nats','posterior_document_mass')
    m=record['meta']
    assert tuple(m['token_features'])==features
    src=product.iter_tokens(answer,doc)
    count=0
    totals=[0.]*5
    sumrisk=0.
    h=hashlib.sha256()
    for ref,row in zip(re.finditer(r"\S+",answer),src,strict=True):
        l,r,v,risk=(row[k] for k in ('start','end','features','risk'))
        assert type(l)==type(r)==int and (l,r)==(ref.start(),ref.end()-1)
        assert len(v)==5 and all(type(i) in (float,int) and math.isfinite(i) for i in v)
        assert type(risk) in (float,int) and 0<=risk<=1
        for j,t in enumerate(v):totals[j]+=t
        sumrisk+=risk
        h.update(struct.pack('<II6d',l,r,*v,risk))
        count+=1
    assert count==m['tokens'] and count>0
    means=[round(t/count,10) for t in totals]
    avg=round(sumrisk/count,10)
    assert means==list(m['token_feature_means']) and avg==m['mean_token_risk']
    return dict(tokens=count,features=5*count,mean=means,risk=avg,stream=h.hexdigest())
def main():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    sys.addaudithook(no_outbound)
    package,source,dest=map(lambda s:Path(s).resolve(strict=True),sys.argv[1:])
    assert all(p.drive.upper()=='F:' and p.parent==dest.parent for p in [package,source,dest])
    assert dest==Path.cwd().resolve()
    sys.path.insert(0,str(package))
    import spanver
    from spanver import product
    assert Path(product.__file__).resolve()==(package/'spanver/product.py')
    catalogue=json.loads((source/'spec.json').read_bytes())
    for rec in catalogue['valid']:
        def read(field):
            f=rec[field]
            raw=(source/f['path']).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==f['sha']
            return raw.decode('utf-8-sig')
        a,d=read('answer'),read('document')
        result=product.verify(a,d)
        row={'id':rec['id'],'output':result,'version':spanver.__version__,'python':sys.version.split()[0]}
        try:
            row['tokens']=verify_tokens(product,result,a,d)
        except Exception as error:
            row['tokens_error']=type(error).__name__
        with (dest/(rec['id']+'.json')).open('x',encoding='utf8') as f:
            json.dump(row,f,ensure_ascii=False,allow_nan=False)
        print(rec['id'],result['meta']['tokens'],len(result['spans']),row.get('tokens_error','ok'),flush=True)
    assert not set(('numpy','torch','transformers','requests','sklearn','scipy'))&sys.modules.keys()
if __name__=='__main__':main()
