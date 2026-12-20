"""Add cross-fitted predictions in strict development order.

OOF training scores come from one model per outer fold. Domain holdouts are
from a further set of fits excluding that entire source. For other data the
model is the very same compact readout subsequently packaged for inference.
"""
import argparse,json,time,zlib
import numpy as np
from tools.scoreboard38 import ROOT,REPORT,data
from tools.worlds38 import groups
from tools.statetest38 import score
from tools.portable38 import params,FEATURES
from spanver.explain38 import hypotheses,combined,predict
from spanver.fact38 import checksum

def recipes(members):
    weights={}
    for k in members:
        label,value=k.split('=')
        if label in weights or float(value)<=0:raise ValueError(k)
        weights[label]=float(value)
    assert abs(sum(weights.values())-1.)<1e-8
    return {'mix':weights}

def include(worlds,definitions,domain=True):
    names=sorted(set().union(*(set(v)for v in definitions.values())))
    if domain:
        cases,mat,z,_=worlds['train']
        worlds['domain']=(cases,mat,[dict(ch)for ch in z],None)
    arm_data={which:{} for which in worlds}
    for name in names:
        p=FEATURES/(name+'.npz')
        meta=json.loads((REPORT/('export-'+name+'.json')).read_bytes())
        assert checksum(p)==meta['archive']
        model=params(name)
        with np.load(p,allow_pickle=False)as scores:
            for which,(rows,m,z,_)in worlds.items():
                prefix='domain'if which=='domain'else 'standard'
                if which in ('train','domain'):
                    columns=tuple(scores[prefix+'_'+k][:len(m[a])]for k,a in [('head','X'),('unit','U')])
                else:
                    columns=predict(m,z,model)
                    if which=='val':
                        for k,a in zip(('head','unit'),columns):
                            assert np.abs(scores[prefix+'_'+k][-len(a):]-a).max()<1.e-10
                assert all(np.isfinite(x).all()for x in columns)
                arm_data[which][name]=columns
    for which,(_,m,z,_)in worlds.items():hypotheses(m,z,combined(arm_data[which],definitions))
    return worlds

def main():
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('members',nargs='+')
    p.add_argument('--extra',nargs='*',choices=['authored','challenge','contrast'],default=['authored','challenge'])
    p.add_argument('--modes',nargs='+',default=['raw','agree','relative','external-mix-own','external-mix-joined','external-mix-spare','external-mix-local'])
    opt=p.parse_args()
    recipe=recipes(opt.members)
    worlds,f=groups(opt.extra)
    score(opt.tag,opt.extra,include(worlds,recipe),f,heads=recipe,modes=opt.modes)

if __name__=='__main__':main()
