"""Offline dual expert inference on CPUs. No question, source ID or gold inputs."""
from pathlib import Path
import json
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
from spanver.decision_refine import proposals
from spanver.support_windows import features
from spanver.island_rank import local_vectors,scored_vector,sigmoid

class Predictor(Baseline):
    def __init__(self,model_file=None,ground='out/ground'):
        super().__init__(model_file)
        self.ground_path=ground
        self.state=None

    def load(self):
        if self.state is not None:
            return
        super().load()
        state=json.loads((DIR/'decision_release.json').read_text('utf8'))
        if state['schema']!='dual-1' or self.config['recipe']!='mean':
            raise ValueError('wrong release')
        # Initialize ORT before Torch on Windows to avoid conflicting runtime DLLs.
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
        items=proposals(a,raw,view,sem,learned,loc,self.state['mode'])
        return result(a,d,[s for s,w in items if w>=self.state['cut']],'dual-1')

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--answer-file',required=True,type=Path)
    parser.add_argument('--document-file',required=True,type=Path)
    parser.add_argument('--models',type=Path)
    args=parser.parse_args()
    print(json.dumps(Predictor(args.models)(args.answer_file.read_text('utf8'),args.document_file.read_text('utf8')),
                     ensure_ascii=False))
if __name__=='__main__':
    main()
