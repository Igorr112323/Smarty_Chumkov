"""Recount the fixed previous extent predictor on validation using the P11 definition."""
from pathlib import Path
import json
import numpy as np
from tools.check_ranks import read
from tools.extent_predict import DEFAULT, probability, apply_gate, verify
from tools.extent_full5 import counts, metrics

def main():
    val = read('val')
    head = json.loads(DEFAULT.read_text('utf8'))
    design = np.load('out/extent-design.npy',allow_pickle=False)[551:]
    pred = []
    for row,x in zip(val,design,strict=True):
        result = verify(row['model_output'],row['document_text'])
        pred.append(apply_gate(result,probability(x,head),head['cut'])['spans'])
    total = metrics(np.sum([counts(r,p) for r,p in zip(val,pred)],axis=0).tolist())
    print(total)
    Path('out/windows-control.json').write_text(json.dumps(total,indent=2)+'\n','utf8')

if __name__=='__main__':
    main()
