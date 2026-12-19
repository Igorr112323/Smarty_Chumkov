"""CPU inference for study 22. All training and calibration data stay out of this process."""
import argparse,json,gzip
from pathlib import Path
from statistics import median
from tools.swap_predict import Predictor as Parent,DIR
from spanver.prec_meta import evaluate,matrix
from spanver.swap_committee import source_views
from spanver.compact_claims import span,result
from spanver.pivot_base import describe
from spanver.pivot_features import extract
from spanver.pivot_runtime import Example
from spanver.pivot_geometry import regions,propose
from spanver.pivot_frame import encoded,scores
from spanver.pivot_score import score
from spanver.pivot_fact import detect
from spanver.pivot_blend import apply
from spanver.pivot_retain import predict as retained
from spanver import pivot_veto as veto
from spanver.claim_policy import overlap

def load(n):
    f=DIR/f'pivot_{n}'
    if n.endswith('.gz'):
        with gzip.open(f,'rt',encoding='utf8') as stream:return json.load(stream)
    return json.loads(f.read_text('utf8'))

class Predictor(Parent):
    def __init__(self,plan='blend/fact-strict'):
        super().__init__('cover/unanimous')
        self.variant=plan
        self.books={k:{n:v['cfg'] for n,v in load(k+'_lock.json')['plans'].items()}
             for k in ('local','rank','transfer','rescue','style','geometry','blend','retain','veto')}
        self.lm=load('lm.json.gz')
        self.claims22={**load('heads.json.gz'),**load('transfer_release.json')}
        self.calib=load('rescue_heads.json')
        self.style_model=load('style.json.gz')
        self.trees22=load('forest.json.gz')

    def refine_swaps(self,a,d,ctx,p,raw,view,sem,lex):
        u=[evaluate(t,self.second) for t in matrix(a,raw,view,sem,lex,[None]*len(lex))]
        evidence=self.checker(a,d)
        v=[evaluate(t,self.alt) for t in matrix(a,raw,view,sem,lex,evidence)]
        c,base,opts=source_views(a,ctx,p,u,v,median(self.choice['cuts']),{'long'})['long']
        point=describe(a,d,c,ctx,base,opts,evidence,self.rules['budget'],self.swap_cfg,0)
        full,parts=extract(a,d,evidence,self.lm)
        estimates={n:score(point,full,parts,h) for n,h in self.claims22.items()}
        fr=scores(encoded(a,d),self.style_model)
        name=self.variant
        family,key=name.split('/',1)
        if family in ('target','cost','trim','conf','syntax','pool'):
            for group in ('target','cost','trim','conf','syntax','pool'):
                if group not in self.books:
                    self.books[group]={n:v['cfg'] for n,v in load(group+'_lock.json')['plans'].items()}
        cfg=self.books[family][key]
        offers=None
        if family in ('geometry','retain','veto','trim','conf','syntax','pool') or (family=='blend' and cfg['edge'].startswith(('soft','broad'))):
            models=[self.claims22[k] for k in ('all','extra','terra','plus')]
            offers=propose(a,regions(a,d,parts,self.lm,models))
        ex=Example(a,point,full,parts,estimates,fr,self.books,self.calib,offers=offers)
        detected=detect(a,d) if family in ('retain','veto','target','cost','trim','conf','syntax','pool') or (family=='blend' and cfg['fact']) else None
        if family in ('target','cost','trim','conf','syntax','pool'):
            from spanver.pivot_target import estimate,output
            from spanver.pivot_cost import choices,decide
            if not hasattr(self,'targets22'):self.targets22=load('target.json.gz')
            regions22=estimate(a,d,parts,self.lm,self.targets22)
            if hasattr(self,'custom_decision'):
                prediction=self.custom_decision(ex,regions22,detected,d)
            elif family=='pool':
                from spanver.pivot_pool import panels,vote
                prediction=vote(panels(ex,regions22,detected),detected,cfg)
            elif family=='syntax':
                from spanver.pivot_syntax import compile_views,join
                prediction=join(ex,compile_views(ex,regions22,detected),detected,cfg)
            elif family=='conf':
                from spanver.pivot_conf import run
                prediction=run(ex,regions22,detected,cfg)
            elif family=='trim':
                from spanver.pivot_trim import run
                prediction=run(ex,regions22,detected,cfg)
            elif family=='target':
                prediction=output(ex,regions22,detected,cfg)
            else:
                prediction=decide(ex,choices(ex,regions22,detected),detected,cfg)
        elif family=='veto':
            stats=veto.forest(veto.vec(full,veto.KEYS),self.trees22)
            prediction=veto.apply(ex,cfg,detected,stats)
        elif family=='retain':prediction=retained(ex,cfg,detected)
        elif family=='blend':prediction=apply(ex,cfg,detected)
        else:prediction=ex.run(name)
        def package(lr):
            if detected:
                return span(lr[0],lr[1],max(.5,estimates['extra']['local']))
            near=max(c,key=lambda x:overlap(x['lr'],lr),default=None)
            r=near['quality'] if near else estimates['all']['positive']
            return span(lr[0],lr[1],min(1.,max(0.,r)))
        reply=result(a,d,[package(lr) for lr in prediction],getattr(self,'study_id','study22-'+name))
        reply['meta']['measurement_rule']=bool(detected)
        return reply
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--plan',required=True)
    parser.add_argument('--document-file',required=True,type=Path)
    parser.add_argument('--answer-file',required=True,type=Path)
    opt=parser.parse_args()
    prediction=Predictor(opt.plan)(opt.answer_file.read_text('utf8'),opt.document_file.read_text('utf8'))
    print(json.dumps(prediction,ensure_ascii=False))
if __name__=='__main__':main()
