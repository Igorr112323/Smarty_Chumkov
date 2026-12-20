"""Claim-level profile for local deployment. Reads immutable inference assets only."""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path

from .serve38 import Verifier as BaseVerifier

class Verifier(BaseVerifier):
    def augmented(self,a,d):
        from .statement38 import signals
        src,m,z=self.features(a,d)
        signals(a,d,src,m,z)
        if self.config.get('readouts'):
            from .explain38 import hypotheses,combined,predict
            views={k:predict(m,z,self.models[k])for k in self.config['heads']}
            hypotheses(m,z,combined(views,self.config['readouts']))
        return src,m,z

    def decide(self,a,d):
        from .statement38 import run
        src,mat,z=self.augmented(a,d)
        policy=self.config['policy']
        if self.config['mode']=='mixed':
            from .mixed38 import classify
            return classify(mat,z,policy)
        if self.config['mode']=='statements':
            act,b=run(mat,z,policy)
            return [(l,h,float(act[0]))for l,h in b[0]]
        raise ValueError('Неизвестное правило границ')

@lru_cache(maxsize=1)
def engine(home):
    return Verifier(home)

def verify_frozen(answer,document,home):
    from .answer_risk import attach as finish
    from .share_calibration import estimate
    runtime=engine(str(Path(home).resolve()))
    spans=runtime.predict(answer,document)
    share,meta=estimate(answer,document)
    return finish(dict(spans=spans,ai_share=share,meta=dict(answer_len=len(answer),doc_len=len(document),
        n_spans=len(spans),backend='model',method=runtime.label,**meta)))
