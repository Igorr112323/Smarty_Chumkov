"""Check both endpoints and freeze input-only features for the replacement study."""
import json,gzip
from pathlib import Path
from tools.prec_study import context,read,BASE,data
from tools.prec_long import register
from spanver.prec_policy import score,choose,bounds
from spanver.prec_meta import utility,decode

def main():
    register()
    rows=data()
    aa=read(Path('tools/prec_lock.json'))['plans']['precision']
    bb=read(Path('tools/prec_sixth_lock.json'))['plans']['cost-long']
    oracle=[read(BASE/f'prec{tag}-coords.json')[n] for tag,n in [('-sixth','cost-long'),('','precision')]]
    for part in ('t','v','c'):
        out=[]
        matrix=context(rows,part)
        for k in range(5):
            post=read(BASE/f'prec-meta-{k}-0.json')
            post1=read(BASE/f'prec-meta-{k}-1.json')
            for f,i,z,p in matrix:
                if k!=f:
                    continue
                cut=bb['cuts'][k]
                wide=score(z,p['tydi'])
                expensive=choose(z,wide,aa['rule'])
                cells=score(z,p['long'])
                item=utility(z,cells,post[str(i)],bb)
                pred=decode(z,item,bb,cut)
                def lr(h):
                    return [list(bounds(s)) for s in h]
                if part=='t':
                    assert lr(pred)==oracle[0][i] and lr(expensive)==oracle[1][i]
                out.append([k,i,z,{n:p[n] for n in ('long','tydi','original','combined')},
                           post[str(i)],post1[str(i)],cut,lr(pred),lr(expensive)])
        with gzip.open(BASE/f'swap-{part}.gz','wt',compresslevel=2,encoding='utf8') as fh:
            json.dump(out,fh,separators=(',',':'),allow_nan=False)
        print(part,len(out),flush=True)
if __name__=='__main__':
    main()
