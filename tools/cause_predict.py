"""CPU inference for the locked error-recovery model. Never takes a query, ID or labels."""
import argparse,json
from pathlib import Path
from delivery117812.spanver.module import validate_input
from tools.claim_predict import Predictor as Base,DIR
from spanver.claim_decision import vote,blend,decide,raw_table
from spanver.aligned_facts import verified_alignment,align_facts
from spanver.compact_claims import result
from spanver.cause_rank import context,coords
from spanver.cause_choose import score
from spanver.cause_rescue import rescue
from spanver.cause_compete import compete
from spanver.cause_gain import predict_gain,choose_gain
from spanver.ground_score import Ground

class Predictor(Base):
    def __init__(self,ground='out/ground'):
        super().__init__()
        state=json.loads((DIR/'cause_release.json').read_text('utf8'))
        if state['schema']!='cause-1' or self.config['recipe']!='mean':
            raise ValueError('incompatible base models')
        self.state=state
        self.ground_path=ground
        self.engine=None

    def __call__(self,a,d):
        validate_input(a,d)
        if len(a)>5000 or len(d)>50000:
            raise ValueError('research limits 5000 answer / 50000 document')
        cfg=self.state['config']
        if cfg.get('rule',{}).get('start',{}).get('omit')!='quote':
            quick=verified_alignment(a,d)
            if quick is not None:
                return quick
        if self.engine is None:
            self.engine=Ground(self.ground_path)
        self.load()
        tab=raw_table(a,d,self.models[0])
        votes,risks=vote(a,d,tab,self.models)
        mixed=blend(a,tab,votes,risks)
        p=self.extent(a,d)
        base,q=decide(a,mixed,p,'balanced')
        view=dict(p=p,g=votes,v=risks,base=base,q=q,direct=align_facts(a,d),
                  allowed=[coords(u) for u in mixed['rows']])
        g=context(a,d,tab,view,list(self.engine.claims(a,d)))
        score(g,self.state['heads'])
        if cfg['family']=='gain':
            predict_gain(g,self.state['gain'])
            pred=[s for s,w in choose_gain(g,cfg['mode']) if w>=self.state['cut']]
        elif cfg['family']=='compete':
            pred=[s for s,w in compete(g,cfg['mode']) if w>=self.state['cut']]
        else:
            pred=rescue(g,self.state['cut'],cfg['rule'])
        return result(a,d,pred,'cause-1')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--answer-file',required=True,type=Path)
    p.add_argument('--document-file',required=True,type=Path)
    args=p.parse_args()
    pred=Predictor()(args.answer_file.read_text('utf8'),args.document_file.read_text('utf8'))
    print(json.dumps(pred,ensure_ascii=False))
if __name__=='__main__':
    main()
