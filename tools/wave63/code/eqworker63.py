"""Compare every byte of deterministic public fields and token features using unlabelled input."""
import os,sys,math,hashlib,struct,base64,time,re,json,zlib
from pathlib import Path
def guard(event,args):
    if event.startswith('socket.') or event in ('subprocess.Popen','os.spawn','os.system'):raise RuntimeError('offline')
sys.addaudithook(guard)
cwd=Path.cwd().resolve()
sys.path.insert(0,str(cwd))
from spanver import product,entry63
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert Path(product.__file__).resolve().parent==cwd/'spanver'
def pack(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode('utf8')
def collect(model,name,indices,texts):
    duration=0
    count=0
    rec=hashlib.sha256()
    tokens=hashlib.sha256()
    pos=hashlib.sha256()
    feats=hashlib.sha256()
    m=product.decode(base64.b64decode(model)) if model else None
    answer_spans=[]
    item_index=0
    span_count=0
    for i in indices:
        a,d=texts[i]
        tic=time.perf_counter_ns()
        if m is None:
            r=product.verify(a,d,backend='compact')
            r['meta'].pop('elapsed_ms')
        else:
            product.validate(a,d)
            r=product._compact(a,d,m,True)
            assert r['meta']['ai_share_estimator']=='mechanical-fold' and not r['meta']['ai_share_calibrated']
        duration+=time.perf_counter_ns()-tic
        x=r['meta']
        assert x['method']==name and x['tokens']==len(a.split())
        assert 0<=r['answer_risk']<=1 and 0<=r['ai_share']<=1
        rec.update(pack(r));rec.update(b'\n')
        y=[[s['start'],s['end']] for s in r['spans']]
        pos.update(pack(y))
        span_count+=len(y)
        if m is not None:answer_spans.append(y)
        stream=product.iter_tokens(a,d) if m is None else entry63.tokens(a,d,m['weights']['theta'])
        begin=count
        value=[0.]*6
        for row,match in zip(stream,re.finditer(r'\S+',a),strict=True):
            lo,hi=row['start'],row['end']
            assert (lo,hi)==(match.start(),match.end()-1)
            ch=(*row['features'],row['risk'])
            assert len(ch)==6 and all(math.isfinite(v) for v in ch) and 0<=ch[5]<=1
            tokens.update(struct.pack('<II6d',lo,hi,*ch))
            feats.update(pack(row))
            for k,u in enumerate(ch):value[k]+=u
            count+=1
        assert x['tokens']==count-begin
        avg=(*x['token_feature_means'],x['mean_token_risk'])
        assert max(abs(u/count_here-v) for u,v in zip(value,avg,strict=True) for count_here in (count-begin,))<1.e-9
        assert not hasattr(entry63,'_seg_request') or entry63._seg_request.get() is None
        item_index+=1
    return dict(calls=item_index,tokens=count,spans=span_count,model=hashlib.sha256(base64.b64decode(model)).hexdigest() if model else '',
                all_fields=rec.hexdigest(),tokens_binary=tokens.hexdigest(),tokens_json=feats.hexdigest(),
                coordinates=pos.hexdigest(),spans_for_fold=answer_spans,ns=duration)
def main():
    req=json.loads(zlib.decompress(sys.stdin.buffer.read()))
    out={key:collect(m,req['name'],ix,req['texts']) for key,(m,ix) in req['jobs'].items()}
    sys.stdout.buffer.write(zlib.compress(pack({'python':sys.version.split()[0],'results':out}),1))
if __name__=='__main__':main()
