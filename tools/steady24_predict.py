"""Offline full-training inference. Never used to score the training corpus."""
import argparse,gzip,json
from pathlib import Path
import numpy as np
from tools.cross23_predict import Predictor as Parent
from spanver.cross23_view import observe
from spanver.cross23_span import anatomy,posterior
from spanver import cross23_cond as cond,cross23_align as align
from spanver.steady24_context import Contrast
from spanver.steady24_features import estimate,text_features
from spanver.steady24_coverage import topics,evaluate
from spanver.steady24_policy import prepare
from spanver.steady24_pipeline import sources,decide
DIR=Path(__file__).resolve().parent
def weights(filename):
    with gzip.open(DIR/filename,'rt',encoding='utf8') as f:return json.load(f)
class ParentWithContrast(Parent):
    def __init__(self):
        super().__init__('snap/robust-rank-soft')
        self.encoder=Contrast.__new__(Contrast)
        for name in ('tok','torch','model'):
            setattr(self.encoder,name,getattr(self.checker,name))
        self.calls=0
    def custom_decision(self,e,regions,force,d):
        if force:return force
        a=e.a;p=observe(e,regions,force)
        fields=list(anatomy(a,d,e.parts,self.lm))
        if not fields:return p['safe']
        lr,x=zip(*fields)
        X=np.asarray(x,np.float32).astype(float)
        post=[(q,[round(posterior(vec,w),7) for w in self.extra23['heads']['plain']]) for q,vec in zip(lr,X)]
        cls=cond.compute(X,lr,self.extra23['cond'])
        wrd=align.predict(align.describe(a,d),self.extra23['align']['natural'])
        z=prepare(a,d,p,post,cls,wrd,self.cut23,self.jury23)
        rec=self.encoder.encode([(a,d)])[0]
        self.calls+=1
        return self.decision(a,d,z,rec)
class Predictor(ParentWithContrast):
    def __init__(self):
        super().__init__()
        self.study_id='study24-endpoints'
        self.cfg=json.loads((DIR/'steady24_lock.json').read_text('utf8'))['chosen']['cfg']
        self.head24={n:weights('steady24_'+n+'.json.gz') for n in sources(self.cfg)}
        self.cover=weights('steady24_coverage.json.gz')
    def decision(self,a,d,z,rec):
        x=text_features(a,d,rec)
        pred={key:estimate(x,head) for key,head in self.head24.items()}
        return decide(a,d,z,pred,evaluate(topics(a,d),self.cover),self.cfg)
def smoke(p):
    d='В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.'
    a='Мост открыли для пешеходов в 2020 году. Его высота составила 840 метров.'
    assert not p(d,d)['spans']
    for key,answer,document in [('missing',a,d),('supported',a,d+' Высота моста составила 840 метров.'),
          ('text','Мост был открыт для грузового транспорта. Его опоры сделаны из мрамора.',d)]:
        result=p(answer,document)
        coords=[(s['start'],s['end']) for s in result['spans']]
        print(key,coords,result['meta'].get('measurement_rule'),flush=True)
        assert all(0<=l<=h<len(answer) for l,h in coords)
        if key=='missing':assert coords==[(40,71)] and result['meta']['measurement_rule']
        if key=='supported':assert not result['meta'].get('measurement_rule')
    assert p.calls>=1
    print('statistical calls',p.calls,flush=True)
def run(factory):
    ap=argparse.ArgumentParser()
    ap.add_argument('--document-file',type=Path)
    ap.add_argument('--answer-file',type=Path)
    ap.add_argument('--smoke',action='store_true')
    opt=ap.parse_args()
    if opt.smoke:return smoke(factory())
    if not (opt.answer_file and opt.document_file):ap.error('supply both UTF-8 files')
    print(json.dumps(factory()(opt.answer_file.read_text('utf8'),opt.document_file.read_text('utf8')),ensure_ascii=False))
if __name__=='__main__':run(Predictor)
