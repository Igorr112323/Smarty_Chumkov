"""Full-TRAIN release of the selected policy; local CPU, no network calls."""
import argparse
import gzip
import json
from pathlib import Path
from delivery117812.spanver.module import validate_input
from spanver.aligned_facts import verified_alignment
from spanver.compact_claims import result,probability
from spanver.claim_decision import raw_table, vote, blend, decide

DIR = Path(__file__).parent

class Predictor:
    def __init__(self,model_file=None,settings=None):
        self.config = settings or json.loads((DIR/'claim_release.json').read_text('utf8'))
        self.path = Path(model_file) if model_file else DIR/'claim-models.json.gz'
        self.models = None
        self.bundle = None

    def load(self):
        if self.models is not None:
            return
        from spanver.ranker import _model
        models = [_model()] if self.config['recipe']!='reweighted' else []
        if self.config['recipe']!='d1':
            models.extend(json.loads(gzip.decompress(self.path.read_bytes())))
        self.head = json.loads((DIR/'extent_attention.json').read_text('utf8'))
        self.models = models

    def extent(self,a,d):
        from spanver.model_features import load_model
        from tools.extent_predict import design,attention
        if self.bundle is None:
            b = load_model(self.config['weights'])
            if self.head['encoder']!=b['sha']:
                raise ValueError('wrong encoder')
            b['torch'].set_num_threads(2)
            self.bundle = b
        return probability(design(a,d,attention(self.bundle,a,d)),self.head)

    def __call__(self,a,d):
        validate_input(a,d)
        if len(a)>5000 or len(d)>50000:
            raise ValueError('research limits 5000 answer / 50000 document')
        quick = verified_alignment(a,d)
        if quick is not None:
            return quick
        self.load()
        tab = raw_table(a,d,self.models[0])
        mixed = blend(a,tab,*vote(a,d,tab,self.models))
        p = self.extent(a,d)
        spans,q = decide(a,mixed,p,self.config['policy'])
        return result(a,d,spans if q>=self.config['cut'] else [],'claim-ensemble-1')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--answer-file',required=True,type=Path)
    parser.add_argument('--document-file',required=True,type=Path)
    parser.add_argument('--models',type=Path)
    args=parser.parse_args()
    print(json.dumps(Predictor(args.models)(args.answer_file.read_text('utf8'),args.document_file.read_text('utf8')),
                     ensure_ascii=False))
if __name__=='__main__':
    main()
