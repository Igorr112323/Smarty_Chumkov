"""CPU inference of the val-selected 19th study. Optional explicit stage for replay."""
from pathlib import Path
import json,gzip
from statistics import median
from spanver.mass_policy import integrate,locked,deploy
import numpy as np
from delivery117812.spanver.module import validate_input
from tools.claim_predict import Predictor as Baseline,DIR
from tools.extent_predict import design,attention
from spanver.model_features import load_model
from spanver.compact_claims import probability,result
from spanver.claim_decision import raw_table,vote,blend,decide
from spanver.aligned_facts import verified_alignment
from spanver.ground_score import Ground
from spanver.expert_choice import summary
from spanver.support_windows import features
from spanver.island_rank import local_vectors,scored_vector,sigmoid

def settings(stage):
    if stage==0:
        path=DIR/'mass_lock_1.json'
        cfg=json.loads(path.read_text('utf8'))['parent']
    else:
        path=DIR/f'mass_lock_{stage or 3}.json'
        cfg=json.loads(path.read_text('utf8'))['chosen' if stage else 'retained']
    def collapse(obj):
        result={}
        for key,value in obj.items():
            if key in ('cuts','floors','cv','cr'):
                result[key]=[float(median(value))]
            elif key=='parent':
                result[key]=collapse(value)
            else:
                result[key]=value
        return result
    return collapse(cfg)

class Predictor(Baseline):
    def __init__(self,model_file=None,ground='out/ground',stage=None):
        super().__init__(model_file)
        self.ground_path=ground
        self.policy=settings(stage)
        self.fresh=None
        self.state=None

    def load(self):
        if self.state is not None:
            return
        super().load()
        if self.policy['weight']:
            payload=json.loads(gzip.decompress((DIR/'mass-bag-all.json.gz').read_bytes()))
            info=json.loads((DIR/'mass_training.json').read_text('utf8'))
            if payload['sha256']!=info['sha256']:
                raise ValueError('wrong supplementary training data')
            self.fresh=payload['states']
        state=json.loads((DIR/'decision_release.json').read_text('utf8'))
        if state['schema']!='dual-1' or self.config['recipe']!='mean':
            raise ValueError('wrong release')
        # Initialize ORT before Torch on Windows to avoid conflicting runtime DLLs.
        if self.policy['stage']>=2:
            self.ground=Ground(self.ground_path)
        b=load_model(self.config['weights'])
        if self.head['encoder']!=b['sha'] or state['trees']['encoder']!=b['sha']:
            raise ValueError('wrong encoder')
        b['torch'].set_num_threads(2)
        self.bundle=b
        self.state=state

    def __call__(self,a,d):
        validate_input(a,d)
        if len(a)>5000 or len(d)>50000:
            raise ValueError('research limits 5000 answer / 50000 document')
        quick=verified_alignment(a,d)
        if quick is not None:
            return quick
        self.load()
        raw=raw_table(a,d,self.models[0])
        gates,votes=vote(a,d,raw,self.models)
        table=blend(a,raw,gates,votes)
        layers=attention(self.bundle,a,d)
        u=design(a,d,layers)
        p=probability(u,self.head)
        base,q=decide(a,table,p,'balanced')
        view=dict(base=base,q=q,p=p,v=votes,g=gates,direct=None)
        fresh=vote(a,d,raw,self.fresh) if self.fresh else None
        view=integrate(a,raw,view,fresh,self.policy['weight'])
        base=locked(view,self.policy['cuts'][0])
        backend='mass-'+str(self.policy['stage'])
        if self.policy['stage']<2:
            return result(a,d,base,backend)
        sem=list(self.ground.claims(a,d))
        vec=np.r_[u,summary(sem)]
        def score(v,name):
            return sigmoid(scored_vector(v,self.state[name]))
        trees=probability(vec,self.state['trees'])
        learned=[.5*(score(vec,'any')+1.-trees[0]),.5*(score(vec,'broad')+trees[2])]
        candidates=list(local_vectors(a,*features(a,d),layers,sem))
        loc=[]
        if candidates:
            center=np.mean([x for lr,x in candidates],axis=0)
            loc=[(lr,score(x,'hard')*(.5+score(np.asarray(x)-center,'rank'))) for lr,x in candidates]
        pred=deploy(a,raw,view,(sem,learned,loc),base,self.policy,0)
        return result(a,d,pred,backend)

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--answer-file',required=True,type=Path)
    parser.add_argument('--document-file',required=True,type=Path)
    parser.add_argument('--models',type=Path)
    parser.add_argument('--stage',type=int,choices=range(4))
    args=parser.parse_args()
    print(json.dumps(Predictor(args.models,stage=args.stage)(args.answer_file.read_text('utf8'),args.document_file.read_text('utf8')),
                     ensure_ascii=False))
if __name__=='__main__':
    main()
