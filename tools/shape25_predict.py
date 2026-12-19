"""Single direct shape model for new documents only."""
from tools.steady24_predict import ParentWithContrast,weights,DIR,run,json
from spanver.shape25_policy import select
from spanver.shape25_surface import features,predict
class Predictor(ParentWithContrast):
    def __init__(self):
        super().__init__()
        self.study_id='study25-shape'
        self.cfg=json.loads((DIR/'shape25_lock.json').read_text('utf8'))['prior']
        self.model25=weights('shape25_full.json.gz')
    def decision(self,a,d,z,rec):
        return select(a,d,z,predict(features(a,d,rec),self.model25),self.cfg)
if __name__=='__main__':run(Predictor)
