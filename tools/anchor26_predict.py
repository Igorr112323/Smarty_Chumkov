"""Use the single validation-locked correction for new, unlabelled inputs."""
from tools.steady24_predict import ParentWithContrast,weights,DIR,run,json
from spanver.shape25_surface import features,predict
from spanver.steady24_coverage import topics,evaluate
from spanver.anchor26_policy import describe,apply
class Predictor(ParentWithContrast):
    def __init__(self):
        super().__init__()
        self.study_id='study26-anchor'
        lock=json.loads((DIR/'anchor26_lock.json').read_text('utf8'))
        if not lock['admitted']:raise ValueError('No policy admitted')
        self.cfg=lock['cfg']
        self.model25=weights('shape25_full.json.gz')
        self.cover26=weights('steady24_coverage.json.gz')
    def decision(self,a,d,z,rec):
        scores=predict(features(a,d,rec),self.model25)
        cov=evaluate(topics(a,d),self.cover26)
        profile=describe(a,d,z,scores,cov,self.cfg['prior'])
        return apply(profile,self.cfg['steps'])
if __name__=='__main__':run(Predictor)
