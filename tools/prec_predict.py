"""Study 20 candidates. Preceding baseline remains an explicit, unchanged option."""
from pathlib import Path
import json
from statistics import median
from spanver.mass_policy import integrate,locked,deploy
import numpy as np
from delivery117812.spanver.module import validate_input
from tools.mass_predict import Predictor as Control,DIR
from tools.extent_predict import design,attention

from spanver.compact_claims import probability,result
from spanver.claim_decision import raw_table,vote,blend,decide
from spanver.aligned_facts import verified_alignment

from spanver.expert_choice import summary
from spanver.support_windows import features
from spanver.island_rank import local_vectors,scored_vector,sigmoid

from spanver.prec_context import inputs
from spanver.prec_policy import raw as describe,score as assessment,choose
from spanver.prec_meta import evaluate,matrix,decode,utility
from spanver.local_ranker import predict_trees
from spanver import prec_joint as joint,prec_vector as vector,prec_strata as strata

class Predictor(Control):
    def __init__(self,plan='baseline'):
        super().__init__(stage=2)
        self.plan=plan
        self.choice=None
        self.heads={}
        self.nli=None
        if plan=='baseline':
            return
        series,name=plan.split('/',1)
        filename={'a':'prec_lock.json','b':'prec_second_lock.json',
                  'c':'prec_third_lock.json','d':'prec_fourth_lock.json','e':'prec_fifth_lock.json',
                  'f':'prec_sixth_lock.json'}[series]
        self.choice=json.loads((DIR/filename).read_text('utf8'))['plans'][name]
        self.regime=series
        keys=['original','rag','rbr','tydi','own','all','anah','complete','ruf','augmented'] if series=='c' else [self.choice.get('head','tydi')]
        self.heads={k:json.loads((DIR/f'prec-{k}.json').read_text('utf8')) for k in keys}
        if series=='c':
            self.joint=json.loads((DIR/'prec-joint-models.json').read_text('utf8'))
        if series in ('d','e'):
            self.load()
            from spanver.prec_latent import Latent
            self.encoder=Latent()
            self.vector=json.loads((DIR/'prec-vector.json').read_text('utf8'))
        if 'nli' in self.choice or series in ('c','d','e'):
            use=self.choice.get('nli',0)
            self.second=json.loads((DIR/f'prec-meta-{use}.json').read_text('utf8'))
            if use:
                self.load()
                from spanver.prec_evidence import Bilingual
                self.nli=Bilingual()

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
        sig=(sem,learned,loc)
        prior=deploy(a,raw,view,sig,base,self.policy,0)
        if self.choice is None:
            return result(a,d,prior,backend)
        lex=[(lr,np.asarray(vec,dtype=np.float32).tolist()) for lr,vec in inputs(a,d)]
        all_probs={k:[predict_trees(model,vec) for lr,vec in lex] for k,model in self.heads.items()}
        probs=all_probs[self.choice.get('head','tydi')]
        ctx=describe(a,raw,view,sig,prior)
        if hasattr(self,'refine_swaps'):
            return self.refine_swaps(a,d,ctx,all_probs,raw,view,sem,lex)
        cands=assessment(ctx,probs)
        cfg=self.choice
        if 'nli' in cfg or self.regime in ('c','d','e'):
            nl=self.nli(a,d) if self.nli else [None]*len(lex)
            post=[evaluate(x,self.second) for x in matrix(a,raw,view,sem,lex,nl)]
            cut=([median(t) for t in zip(*cfg['cuts'])] if self.regime=='e' else median(cfg['cuts']))
            if self.regime in ('d','e'):
                mat=vector.features(self.encoder(a,d),[row for _,row in lex])
                dense=vector.posterior(mat,self.vector)
                if self.regime=='e':
                    sets=strata.options(ctx,cands,post,dense,cfg['mode'])
                    pred=strata.decode(ctx,sets,cut,cfg['extra'])
                else:
                    pred=decode(ctx,vector.propose(ctx,cands,post,dense,cfg),cfg,cut)
            elif self.regime=='c':
                state=joint.state(ctx,all_probs,post)
                sets=[joint.proposals(state,m) for m in self.joint]
                options=[dict(group[0],**{k:median([g[k] for g in group]) for k in
                         ('mass','exact','top')}) for group in zip(*sets)]
                items=joint.ranking(options,cfg['mode'],cfg['cost'])
                pred=joint.decode(ctx,items,cut,cfg['extra'])
            else:
                pred=decode(ctx,utility(ctx,cands,post,cfg),cfg,cut)
        else:
            pred=choose(ctx,cands,cfg.get('rule',cfg.get('source')))
        return result(a,d,pred,'study20-'+self.plan)

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--answer-file',required=True,type=Path)
    p.add_argument('--document-file',required=True,type=Path)
    p.add_argument('--plan',default='baseline')
    args=p.parse_args()
    print(json.dumps(Predictor(args.plan)(args.answer_file.read_text('utf8'),args.document_file.read_text('utf8')),
                     ensure_ascii=False))
if __name__=='__main__':
    main()
