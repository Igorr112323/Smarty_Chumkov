"""Ablate claim scorers at a single prespecified threshold of 0.5."""
import argparse
from tools.scoreboard38 import *
from tools.corpus38 import get
from tools.encode38 import load
from tools.channels38 import subset
from spanver.grounds38 import scores,activate
from tools.guardvec38 import read
from spanver.support38 import attach


def main(group='val',view='top-224f',partial=False):
    m='gold' if group in ('val','train')else group
    if m=='gold':
        r,v,f,h=data()
        rows=r+v
        ix=np.arange(len(r)) if group=='train' else np.arange(len(r),len(rows))
    else:
        rows=get(group)
        ix=np.arange(len(rows))
    more=read(m,rows=rows,allow_partial=partial)
    checks=[more[i]for i in ix]
    assert all(x is not None for x in checks)
    inputs=subset(load(m,[view],rows),ix)
    cases=[rows[i]for i in ix]
    sensors=attach(scores(inputs),inputs,checks)
    all_scores={}
    for name in ('semantic','grounded','guard','consensus','hybrid','verify'):
        all_scores[name]={}
        for policy in ('whole','auto','local','delta','blend'):
            boxes=activate(inputs,sensors,name,policy,.5)
            info=report(cases,boxes,f if group=='train'else None,domains=group=='train')
            all_scores[name][policy]=info
        print(group,name,'claim',concise(all_scores[name]['local']['total']),
            'whole auto blend',[round(all_scores[name][k]['total']['span']['f1'],4)for k in ['whole','auto','blend']],flush=True)
    export(REPORT/('independent-'+view+'-'+group+'.json'),dict(view=view,group=group,cut=.5,channels=all_scores))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('group',choices=['val','train','authored','challenge'])
    ap.add_argument('view')
    ap.add_argument('--partial',action='store_true')
    main(**vars(ap.parse_args()))
