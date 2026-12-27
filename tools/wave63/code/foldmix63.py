"""Disjoint mechanical source mixtures within each open fold. No fit or release mutation."""
from common63 import *
from continuity63 import source
from tools.calibrate_ai_share import mixtures,COUNT,GROUPS
from spanver.share_calibration import copy_novelty
import io,contextlib
LIMIT=F(3,20)
def build(rows,kind):
    with contextlib.redirect_stdout(io.StringIO()):
        pairs=mixtures(rows,kind)
    assert len(pairs)==5*GROUPS[kind]
    return pairs
def numbers(rows):
    output=[]
    for info in rows:
        total=info['n_response']+info['n_document']
        assert total and total%4==0
        exact=F(info['n_response'],total)
        assert exact==F(str(info['share'])) and int(exact*4)==exact*4
        text='\n'.join(c['text'] for c in info['components'])
        raw=copy_novelty(text,info['document'])
        numeric=round(raw,4)
        loss=abs(exact-F(str(numeric)))
        output.append(dict(group=info['group'],n=total,actual=str(exact),y=numeric,
                      raw=raw,absolute_error=str(loss),pass15=loss<=LIMIT))
    return output
def stats(vals):
    err=[F(x['absolute_error']) for x in vals]
    stable=len({x['raw'] for x in vals})>=2
    zero=all(x['raw']==F(x['actual']) for x in vals)
    return dict(n=len(vals),maximum=str(max(err)),mean_absolute=str(sum(err)/len(err)),identifiable=stable,
                exact_identity=stable and zero,within15=max(err)<=LIMIT,excesses=sum(k>LIMIT for k in err))
def audit():
    assert plan('export')=='26831257b41628f839b7c43fe31c2550e221a6769645463a6a186dd7911a9136'
    g,_,_,folds,_,rec=source()
    table={}
    for name,ids in folds.items():
        for k in range(5):
            key=name+str(k)
            report={}
            for label,indices in zip('ACT',role(ids,k),strict=True):
                pairs=build([g[i] for i in indices],'train' if label=='A' else 'val')
                rows=numbers(pairs)
                st=stats(rows)
                ex={t:stats([r for r in rows if r['actual']==t]) for t in ('0','1/4','1/2','3/4','1')}
                report[label]=dict(rows=rows,summary=st,by_target=ex,sources=digest(indices),mix=digest(pairs))
                if label=='A':
                    loo=[stats(rows[:j]+rows[j+1:]) for j in range(len(rows))]
                    grouped=[stats([i for i in rows if i['group']!=j]) for j in sorted({r['group'] for r in rows})]
                    report[label]['omissions']=dict(loo=len(loo),leave_group_out=len(grouped),
                        identified=all(q['identifiable'] for q in loo+grouped),
                        perfect_identity=all(q['exact_identity'] for q in loo+grouped))
            table[key]=report
            print('mixtures in',key,[(j,x['summary']['maximum'],x['summary']['excesses']) for j,x in report.items()],flush=True)
    lock(RUN/'calibration/foldmix.json',dict(utc=now(),protocol_version='1.0.0',source=sha(Path(__file__)),
         functions={n:sha(ROOT/n) for n in ['tools/make_calibration.py','tools/calibrate_ai_share.py','spanver/share_calibration.py']},
         folds=rec['schemes'],data=table,limit=str(LIMIT),fitted=False,used_global_curve=False,signal='sentence-copy-novelty-v1',
         ai_authorship_verified=False,read_acceptance=False))
if __name__=='__main__':audit()
