"""Retrospective arithmetic only. Output counts, never a policy, threshold, row list or score."""
from tools.pivot_prepare import rows,OUT,read,dump,Meter
from tools.swap_eval import summarize
from itertools import accumulate

def main():
    ds=rows()
    meter=Meter(ds)
    coords=read(OUT/'25-coords.json');base=read(OUT/'25-scores.json')
    result={}
    for t in ('t','c'):
        assert len(coords[t])==551
        raw=base[t]['raw']
        tp,fp,fn,token,tp_fp,tp_fn=raw[:6]
        need_span=max(0,fp+fn-2*tp)
        need_token=max(0,tp_fp+tp_fn-2*token)
        drops=[];total=[0]*len(raw)
        for i,p in enumerate(coords[t]):
            now=meter.one(i,tuple(map(tuple,p)))[0];silent=meter.one(i,())[0]
            total=[a+b for a,b in zip(total,now,strict=True)]
            if not p or ds[i]['spans']:continue
            assert len(p)==1 and now[0]==now[3]==0 and now[1]==1
            drops.append([a-b for a,b in zip(now,silent,strict=True)])
        assert total==raw
        counts=[v[4] for v in drops]
        def enough(ordered):
            return next((i for i,u in enumerate(accumulate(ordered),1) if i>=need_span and u>=need_token),None)
        after=[v-sum(x[j] for x in drops) for j,v in enumerate(raw)]
        assert after[0]==tp and after[3]==token
        result[t]=dict(need_span=need_span,need_token=need_token,clean_alarms=len(drops),
                       clean_token_fp=sum(counts),total_token_fp=tp_fp,
                       best_order_minimum= enough(sorted(counts,reverse=True)),
                       any_order_guarantee=enough(sorted(counts)),
                       half_most_tokens=sum(sorted(counts,reverse=True)[:(len(drops)+1)//2]),
                       half_fewest_tokens=sum(sorted(counts)[:(len(drops)+1)//2]),
                       remove_all_hypothetical=summarize(after))
    dump(OUT/'32-ceiling.json',result)
    print(result)
if __name__=='__main__':main()
