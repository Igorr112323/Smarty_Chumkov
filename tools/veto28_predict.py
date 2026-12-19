"""A separate inference client for new files. No fitted full model is scored on its training set."""
import argparse,json
from pathlib import Path
import numpy as np
from tools.shape25_predict import Predictor as Prior
from tools.steady24_predict import DIR,weights,smoke
from tools.extent_predict import attention
from spanver.shape25_policy import select
from spanver.shape25_surface import features,predict
from spanver.veto28_mask import Masked
from spanver.veto28_policy import semantic,classify,risk,apply
class Predictor(Prior):
    def __init__(self,mode='chosen'):
        super().__init__()
        lock=json.loads((DIR/'veto28_lock.json').read_text('utf8'))
        self.selection=lock['chosen'] if mode=='chosen' else mode
        self.rule=lock['plans'][self.selection]
        self.study_id='research-only-28-'+self.selection
        self.experts={k:weights('veto28_'+k+'.json.gz') for k in ('plain','hard','mask')}
        self.masker=None
        self.diagnostic=None
    def __call__(self,a,d):
        self.diagnostic=None
        reply=super().__call__(a,d)
        if self.diagnostic is not None:reply['meta']['veto28']=self.diagnostic
        return reply
    def decision(self,a,d,z,rec):
        surfaces=features(a,d,rec)
        prob=predict(surfaces,self.model25)
        raw=select(a,d,z,prob,self.cfg)
        if not raw or z['force']:return raw
        if self.masker is None:self.masker=Masked()
        extra=semantic(a,d,list(self.ground.claims(a,d)),self.checker(a,d),attention(self.bundle,a,d))
        xs=[np.asarray(x,dtype='f4').astype(float) for x in surfaces+[extra,self.masker.one(a,d)]]
        heads={k:classify(xs,m) for k,m in self.experts.items()}
        scores=risk(z,prob,heads)
        final=apply(raw,scores,self.rule)
        self.diagnostic=dict(rule=self.selection,risk_scores=scores,muted=bool(raw and not final))
        return final
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mode',default='chosen',choices=['chosen','hard-half','mask-limited'])
    p.add_argument('--smoke',action='store_true')
    p.add_argument('--document-file',type=Path)
    p.add_argument('--answer-file',type=Path)
    args=p.parse_args()
    if not args.smoke and not (args.document_file and args.answer_file):p.error('supply both files')
    model=Predictor(args.mode)
    if args.smoke:
        smoke(model)
        assert model.diagnostic is not None
        print(model.diagnostic,flush=True)
        return
    print(json.dumps(model(args.answer_file.read_text('utf8'),args.document_file.read_text('utf8')),ensure_ascii=False))
if __name__=='__main__':main()
