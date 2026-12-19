"""Descriptive count of attainable outcomes. Does not emit, retain or reuse test thresholds."""
from tools.proof30_bounds import make,diagnose,read,rows,OUT,Meter,Path,dump
from tools import tail33_select as source
def main():
    ds=rows();meter=Meter(ds);prior=read(Path('tools/shape25_lock.json'))['prior']
    inputs=[make(meter,source.material(ds,t,prior)) for t in ['t','c']]
    output={'33-'+name:diagnose(inputs,name) for name in source.METHODS}
    base={k:v for f in ['30-bounds.json','31-bounds.json','32-bounds.json'] for k,v in read(OUT/f)['diagnostic'].items()}
    assert not set(base)&set(output)
    allrows={**base,**output}
    summary=dict(methods=len(allrows),cuts=sum(x['cuts'] for x in allrows.values()),
                 possible=sum(x['both_span']>0 for x in allrows.values()),
                 all_limits=sum(x['both_all']>0 for x in allrows.values()))
    for t in ['t','c']:
        ch=[x[t] for x in allrows.values()]
        summary[t]={k:max(y[k] for y in ch) for k in ['clean0','clean5','net','net_tokens']}
        summary[t].update(min_loss_half=min(y['at_half_min_lost'] for y in ch if y['at_half_min_lost'] is not None),
                       possible=sum(y['possible'] for y in ch),all_limits=sum(y['all_limits'] for y in ch))
    dump(OUT/'33-bounds.json',dict(summary=summary,diagnostic=output))
    print(summary,flush=True)
if __name__=='__main__':main()
