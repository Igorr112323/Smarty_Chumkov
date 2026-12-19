"""Frozen released D1 predictions for development only."""
from pathlib import Path
import json
from tools.check_ranks import read
from spanver.module import verify
from tools.extent_full5 import counts,metrics
import numpy as np

def main():
    rows = read('val')
    values = [verify(r['model_output'],r['document_text'])['spans'] for r in rows]
    report = metrics(np.sum([counts(r,v) for r,v in zip(rows,values)],axis=0).tolist())
    print(report)
    Path('out/claim-control.json').write_text(json.dumps(values),'utf8')

if __name__=='__main__':
    main()
