"""Standalone full-train CPU predictor. The cross-fitted weights are reserved for replay."""
import argparse,json,gzip
from pathlib import Path
import numpy as np
from tools.pivot_predict import Predictor as Parent,DIR
from spanver.cross23_view import observe
from spanver import cross23_consensus as consensus,cross23_cost as cost,cross23_guard as guard,cross23_jury as jury,cross23_snap as snap
from spanver.cross23_span import anatomy,posterior
from spanver.cross23_policy import analyze,decide
from spanver import cross23_cond as cond,cross23_focus as focus,cross23_align as align,cross23_place as place

def read(name):
    file=DIR/('cross23_'+name)
    if name.endswith('.gz'):
        with gzip.open(file,'rt',encoding='utf8') as f:return json.load(f)
    return json.loads(file.read_text('utf8'))
class Predictor(Parent):
    def __init__(self,plan='local/mixed-plain'):
        super().__init__('pool/safe')
        self.extra23={}
        self.select(plan)

    def select(self,plan):
        family,key=plan.split('/',1)
        if family not in ('local','focus','place','consensus','cost','guard','jury','snap','pool'):raise ValueError(family)
        self.policy23=family
        self.study_id='study23-'+plan
        if family=='pool':
            if key not in ('robust','safe'):raise ValueError(key)
            self.cfg23=key
            return
        lock=read(family+'_lock.json')
        self.cfg23=lock['plans'][lock['chosen'] if key=='selected' else key]['cfg']
        if family in ('jury','snap'):self.jury23=jury.thresholds(read('guard_lock.json')['plans'])
        if family in ('cost','guard','jury','snap'):self.cut23=read('consensus_lock.json')['plans']['balanced']['cfg']['cut']
        for item in ['heads']+dict(focus=['cond'],place=['align'],consensus=['cond','align'],cost=['cond','align'],guard=['cond','align'],jury=['cond','align'],snap=['cond','align']).get(family,[]):
            if item not in self.extra23:self.extra23[item]=read(item+'.json.gz')

    def custom_decision(self,e,regions,force,d):
        if force:return force
        a=e.a;cfg=self.cfg23
        p=observe(e,regions,force)
        if self.policy23=='pool':return p[cfg]
        fields=list(anatomy(a,d,e.parts,self.lm))
        if not fields:return p['safe']
        lr,x=zip(*fields)
        X=np.asarray(x,np.float32).astype(float)
        src={'natural':'plain','augmented':'all'}.get(cfg['source'],cfg['source'])
        model=self.extra23['heads'][src]
        post=[(q,[round(posterior(vec,w),7) for w in model]) for q,vec in zip(lr,X)]
        if self.policy23=='local':return decide(p,analyze(a,p,post),cfg)
        if self.policy23=='focus':
            preds=cond.compute(X,lr,self.extra23['cond'])
            return focus.emit(focus.classify(a,p,post,preds),cfg)
        if self.policy23=='place':
            preds=align.predict(align.describe(a,d),self.extra23['align'][cfg['source']])
            return place.emit(place.build(a,p,post,preds),cfg)
        if self.policy23 in ('cost','consensus','guard','jury','snap'):
            cls=cond.compute(X,lr,self.extra23['cond'])
            wrd=align.predict(align.describe(a,d),self.extra23['align'][cfg['source']])
            if self.policy23=='snap':
                return snap.emit(snap.options(a,d,p,post,cls,wrd,self.cut23,self.jury23),cfg)
            if self.policy23=='jury':
                return cost.emit(jury.build(a,p,post,cls,wrd,self.cut23,self.jury23),cfg)
            if self.policy23=='guard':
                return cost.emit(guard.build(a,p,post,cls,wrd,self.cut23),cfg)
            if self.policy23=='cost':
                return cost.emit(cost.profile(a,p,post,cls,wrd,self.cut23),cfg)
            return place.emit(consensus.build(a,p,post,cls,wrd),cfg)
        raise ValueError(self.policy23)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--plan',required=True)
    ap.add_argument('--document-file',required=True,type=Path)
    ap.add_argument('--answer-file',required=True,type=Path)
    opt=ap.parse_args()
    out=Predictor(opt.plan)(opt.answer_file.read_text('utf8'),opt.document_file.read_text('utf8'))
    print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
