"""Same number of outputs per parent, per pair. Compare evidence-weighted intervals."""
from tools.pivot_lab import path,read,OUT,metric,finish,evaluate,best,freeze
from tools.pivot_runtime import inputs
from spanver.pivot_geometry import refine
import sys
def run(outer):
    m,bags,ref,seq=inputs('t' if outer else 'v',True)
    cache={}
    def old(tag):
        if tag not in cache:
            cache[tag]=[r.run(tag) for r in seq]
            if tag!='base':
                family,key=tag.split('/')
                stored=read(OUT/f'22-{family}.json')['results'] if outer else read(path(family))['plans']
                assert metric(m,bags,cache[tag])[0]['raw']==stored[key]['raw'],tag
        return cache[tag]
    def apply(cfg):
        return [refine(r.a,p,r.p,r.offers,cfg) for r,p in zip(seq,old(cfg['parent']))]
    if outer:return finish('geometry',m,bags,ref,apply)
    plans={}
    parents=['base','local/overall','rescue/strict','rescue/safe','rescue/overall','rescue/zero',
             'style/strict','style/zero','style/same','style/stable','style/slack']
    for parent in parents:
        init=metric(m,bags,old(parent))[0]['P']
        for col in range(8):
            for minimum in (0.,.2,.35,.50,.65,.8):
                cfg=dict(parent=parent,col=col,minimum=minimum)
                d=evaluate(m,bags,ref,apply(cfg))
                assert d['P']==init
                if not d['valid']:continue
                keys=['overall',parent.replace('/','-'),'model-'+str(col)]
                if d['strict']:keys.append('strict')
                if d['token']>=ref[0]['token'] and d['strict']:keys.append('stable')
                if d['P']==ref[0]['P']:keys.append('count')
                best(plans,keys,d,cfg)
    freeze('geometry',ref,plans,'strict' if 'strict' in plans else 'overall')
if __name__=='__main__':run('--final' in sys.argv)
