"""CPU compact estimator. Model loaded once, no memoization of input or output."""
import argparse
import json
from pathlib import Path
from delivery117812.spanver.module import validate_input
from spanver.compact_claims import compact

class Predictor:
    def __init__(self,model=None):
        self.model=json.loads((Path(model) if model else Path(__file__).with_name('compact_claims.json')).read_text('utf8'))

    def __call__(self,answer,document):
        validate_input(answer,document)
        return compact(answer,document,self.model)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--answer-file',type=Path,required=True)
    parser.add_argument('--document-file',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(Predictor()(args.answer_file.read_text('utf8'),args.document_file.read_text('utf8')),ensure_ascii=False))
