"""The same single-pair policies for cached evaluation and for the offline CPU client."""
from .pivot_score import decode
from .pivot_rescue import feature,restoration,final,fact_slot
from .pivot_local import invent,segment,choose
from .pivot_frame import value,signal
from .pivot_geometry import refine
from statistics import median

def cut(rule,k):
    return rule['cuts'][k] if k is not None else median(rule['cuts'])
class Example:
    def __init__(self,a,p,x,parts,scores,style,books,heads,k=None,offers=None):
        self.a=a;self.p=p;self.x=x;self.parts=parts
        self.scores=scores;self.style=style;self.books=books;self.heads=heads;self.k=k
        self.offers=offers;self.memory={}
        self.slot=fact_slot(parts)
    def local(self,name,forced=False):
        cfg=self.books['local'][name]
        p=self.p;mode=cfg['mode']
        if cfg['policy']=='invent':return invent(self.parts,p,mode)
        if mode not in self.memory:self.memory[mode]=segment(self.parts,p,mode)
        q=dict(p,base=[p['chosen']]) if forced and p['active'] else p
        return choose(self.memory[mode],q,cfg)
    def margin(self,family,name,score='extra'):
        cfg=self.books[family][name]
        if family=='style':
            term=signal(self.x,self.p,self.scores['all'],self.style,cfg['mode'])
            z=value(self.p,term,cfg['rate'],cfg['side'])
        elif family=='rescue':
            point=feature(self.p,self.x,self.parts,self.scores[score])
            def one(m):
                return restoration(self.p,point,m,cfg['mode'])
            if self.k is None and point:
                z=median(one(m) for m in self.heads)
            else:z=one(self.heads[self.k or 0])
        return z-cut(cfg,self.k) if z is not None else None
    def run(self,plan):
        if plan=='base':return self.p['base']
        fam,key=plan.split('/',1)
        cfg=self.books[fam][key]
        if fam=='local':return self.local(key)
        if fam=='rank':return decode(self.p,self.scores[cfg['head']],cfg)
        control='extra'
        if fam=='transfer':
            control=cfg['head'];key=cfg['policy']
            if key in ('all','fixed-all'):
                return decode(self.p,self.scores[control],self.books['rank'][key])
            fam='rescue';cfg=self.books[fam][key]
        if fam in ('style','rescue'):
            delta=self.margin(fam,key,control)
            edge=cfg.get('edge','overall')
            region=self.local(edge,True) if cfg.get('where')!='base' else [self.p['chosen']]
            return final(self.p,region,delta,0.,self.slot if cfg.get('force') else None)
        if fam=='geometry':
            before=self.run(cfg['parent'])
            return refine(self.a,before,self.p,self.offers,cfg)
        raise KeyError(plan)
