"""Val selection of clause completion and minimum agreement. Fixed before outer run."""
from tools.pivot_lab import freeze,finish,evaluate,best,metric,path,read
from tools.pivot_runtime import inputs
from tools.pivot_prepare import cache
from spanver.pivot_fact import detect
from spanver.pivot_syntax import compile_views,join
import sys
def run(outer):
    tag='t' if outer else 'v'
    m,bags,ref,seq=inputs(tag,True,('target','cost','conf'))
    raw=cache('target-'+tag)
    forced=[detect(e.a,m.rows[b[1]]['document_text']) for e,b in zip(seq,bags)]
    views=[compile_views(e,r,f) for e,r,f in zip(seq,raw,forced,strict=True)]
    def apply(cfg):return [join(e,v,f,cfg) for e,v,f in zip(seq,views,forced)]
    if outer:return finish('syntax',m,bags,ref,apply)
    prev=read(path('conf'))['plans']
    plans={}
    for name in prev:
        assert metric(m,bags,[v[0][name] for v in views])[0]['raw']==prev[name]['raw'],name
    cohorts=[
      ['guard','safe-rank','guard-cost-fee'],
      ['guard','rank-context','guard-cost-balanced','guard-cost-pure','guard-cost-fee'],
      ['target-overall','target-hit','target-proof','target-native','guard-cost-fee'],
      ['low-cost-hit','low-cost-fee','low-cost-balanced','low-cost-pure','low-cost-wide'],
      ['safe-rank','rank-broad','rank-context','rank-joint','guard'],
      ['low-cost-fee','low-cost-balanced','low-cost-pure','target-overall','safe-rank','rank-broad','guard'],
      ['guard-cost-fee','guard-cost-balanced','guard-cost-pure','guard-cost-wide','guard-target-proof','target-overall','safe-rank']]
    solo=[n for n in prev if n.startswith('low-') or n in ('guard','rank','rank-joint','rank-broad','rank-context')]
    for j,names in enumerate([[name] for name in solo]+cohorts):
        many=len(names)>1
        for votes in (range(1,len(names)+1) if many else [1]):
            for vote_rule in (('medoid','median') if many else ('medoid',)):
                for edge in ('unit','sentence'):
                    for mode in ('raw','all','single','phrase','edge'):
                        if mode=='raw' and edge=='sentence':continue
                        for side in (('both',) if many or mode=='raw' else ('both','left','right')):
                            cfg=dict(parents=names,votes=votes,vote_rule=vote_rule,boundary=edge,mode=mode,side=side)
                            d=evaluate(m,bags,ref,apply(cfg))
                            if not many:
                                name=names[0]
                                assert d['P']==prev[name]['P']
                                if edge=='unit' and mode=='phrase' and side=='both':
                                    plans['clause-'+name]=dict(d,cfg=cfg)
                            if not d['valid']:continue
                            keys=['overall','ensemble' if many else 'single',mode]
                            if many:
                                keys+=['panel-'+str(j-len(solo)),vote_rule]
                                if votes==len(names)//2+1:keys.append('majority')
                                if d['token_fpr']<=.25:keys.append('consensus')
                            else:keys+=['best-'+names[0]]
                            if d['token_fpr']<=.27 and d['token']>=.515:
                                keys.append('reserve')
                                if not many:keys+=['safe-'+names[0]]
                            best(plans,keys,d,cfg)
    freeze('syntax',ref,plans,'reserve' if 'reserve' in plans else 'overall')
if __name__=='__main__':run('--final' in sys.argv)
