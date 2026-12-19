"""One emitted span stays one. Set all resize parameters on common validation."""
from tools.pivot_lab import freeze,finish,evaluate,best,metric,path,read
from tools.pivot_runtime import inputs
from tools.pivot_prepare import cache
from spanver.pivot_fact import detect
from spanver.pivot_trim import prepare,parent,align
import sys
def run(outer):
    tag='t' if outer else 'v'
    m,bags,ref,seq=inputs(tag,True,('target','cost'))
    raw=cache('target-'+tag)
    forced=[detect(e.a,m.rows[b[1]]['document_text']) for e,b in zip(seq,bags)]
    src=[prepare(e,r,f) for e,r,f in zip(seq,raw,forced,strict=True)]
    saved={}
    def original(name):
        if name not in saved:
            saved[name]=[parent(e,s,f,name) for e,s,f in zip(seq,src,forced)]
            if not outer:
                fam,key=name.split('/')
                assert metric(m,bags,saved[name])[0]['raw']==read(path(fam))['plans'][key]['raw']
        return saved[name]
    def apply(cfg):
        p=original(cfg['parent'])
        return [align(e,s,f,t,cfg) for e,s,f,t in zip(seq,src,forced,p)]
    if outer:return finish('trim',m,bags,ref,apply)
    plans={}
    for name in ['cost/'+k for k in ('hit','fee','balanced','pure','wide','clean')]+['target/'+k for k in ('overall','hit','native','proof')]:
        prev=metric(m,bags,original(name))[0]
        label=name.replace('/','-')
        for mode in ('peak','near','phrase','tail','center','full'):
            for kind in ('focus','follow'):
                if kind=='follow' and mode in ('tail','center'):continue
                for rate in (.50,.60,.70,.80,.90):
                    cfg=dict(parent=name,mode=mode,rate=rate,kind=kind)
                    d=evaluate(m,bags,ref,apply(cfg))
                    assert d['P']==prev['P']
                    if kind=='focus' and mode=='near' and rate==.80:
                        plans[label+'-geometry']=dict(d,cfg=cfg)
                    if not d['valid']:continue
                    tags=['overall',mode,label]
                    if d['token_fpr']<=prev['token_fpr']-.025:tags+=['economy','save-'+label]
                    if d['token_fpr']<=.25:tags.append('guard')
                    if d['raw'][0]>=prev['raw'][0] and d['token']>=.505:
                        tags.append('preserve')
                        if label+'-low' not in plans or d['token_fpr']<plans[label+'-low']['token_fpr']:
                            plans[label+'-low']=dict(d,cfg=cfg)
                    best(plans,tags,d,cfg)
    freeze('trim',ref,plans,'economy' if 'economy' in plans else 'overall')
if __name__=='__main__':run('--final' in sys.argv)
