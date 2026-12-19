"""Recount frozen study intervals with the original development split only.

Run from the repository root with python -m tools.audit35 [audit_directory].
Requires the authorized development freeze in out/data. No training or downloads.
"""
from pathlib import Path
import argparse
import hashlib
import json
from tools.replay34 import development, summarize


def audit(folder):
    def read(path):
        return json.loads((folder/path).read_bytes())
    lock=read('lock.json')['files']
    expected=read('results.json')
    for actual,label in [(folder/'locked.json','out/series35/locked.json'),
                         (Path('spanver/measurement.py'),'spanver/measurement.py')]:
        if hashlib.sha256(actual.read_bytes()).hexdigest()!=lock[label]:
            raise ValueError('Wrong snapshot '+str(actual))
    rows,_,folds=development()
    stages=['original','filter','recover','snap','extent']
    locked=read('locked.json')
    if set(locked)!=set(expected) or len(locked)!=4:
        raise ValueError('Missing rotation')
    for key,record in locked.items():
        for name,by_pair in zip(stages,record['outputs'],strict=True):
            predictions=[[{'start':a,'end':b} for a,b in pair] for pair in by_pair]
            result=summarize(rows,predictions,folds)
            if any(result[k]!=expected[key][name][k] for k in ['total','folds']):
                raise ValueError('Wrong counts for '+key+' '+name)
            s=result['total']
            print(key,name,s['n'],*(f"{s[t]['f1']:.6f}" for t in ('span','token','answer')))
    print('All 20 aggregate tables and 100 fold tables agree.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path,nargs='?',default=Path('docs/reports/release35'))
    audit(parser.parse_args().folder)
