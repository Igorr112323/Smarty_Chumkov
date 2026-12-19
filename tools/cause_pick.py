"""Validation-only lock. This module never loads T predictions, their trace or final results."""
import json
from pathlib import Path

def read(name):
    return json.loads(Path('out/cause-'+name+'.json').read_text('utf8'))

def select():
    options=[]
    for key,family in [('pilot','pilot'),('dev','inner')]:
        first=read(key)
        second=read(key+'-rescue')
        cuts=first['cuts']
        for tag,rule,metrics in [('first',dict(start=first['cfg']),first['result']),
                                 ('strict',second['cfg'],second['result'])]:
            options.append((family+'-'+tag,dict(family=family,rule=rule,cuts=cuts),metrics))
    for name in ['compete','gain']:
        study=read(name)
        for tag,metrics in study['results'].items():
            mode,setting=tag.split('-')
            cfg=dict(family=name,mode=mode,cuts=[f['cut'] for f in study['by_model'][tag]])
            cfg['cap' if name=='compete' else 'floor']=float(setting)
            options.append((name+'-'+tag,cfg,metrics))
    def valid(stats):
        m=stats['pooled']
        return m['token']['FPR']<=.30 and m['answer']['FPR']<=.35 and m['token']['F1']>=.50 and m['answer']['F1']>=.50
    eligible=[x for x in options if valid(x[2])]
    chosen=max(eligible,key=lambda item:(item[2]['mean'],item[2]['pooled']['span']['F1'],-item[2]['raw'][1]))
    name,cfg,s=chosen
    cfg.update(name=name,validation_counts=s['raw'],mean_span=s['mean'],
               objective='max mean val span F1, then pooled val F1, then fewer FP; token/answer F1 >= .50, token FPR <= .30, answer FPR <= .35',
               deployment='train only after measurement on all 551 C cross-predictions; use median C cutoff')
    return cfg

if __name__=='__main__':
    cfg=select()
    Path('tools/cause_lock.json').write_text(json.dumps(cfg,indent=2)+'\n','utf8')
    print(cfg)
