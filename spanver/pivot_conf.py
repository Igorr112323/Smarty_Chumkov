"""Retain more words when a broad error is independently supported."""
from .pivot_trim import prepare,contract
from .claim_policy import overlap

def clamp(x):return min(1.,max(0.,x))
def measures(e,src,rows,name):
    family,key=name.split('/')
    cfg=e.books[family][key]
    offers=src[0 if family=='cost' else 1]
    if not offers:return None
    score,lr=offers[cfg['key']]
    z=score-cfg['cut']
    loc=max(rows,key=lambda r:overlap(r[0],lr))[1]
    prior=e.scores['all']['broad']
    text=e.style[1]
    doc=e.x['phrase']
    values=dict(score=clamp(z*3),mass=clamp(loc[2]),
            broad=clamp(.5*(prior+text)),
            context=clamp(.40*doc[0]+.30*loc[2]+.30*text),
            joint=clamp(.3*clamp(z*3)+.3*loc[2]+.2*prior+.2*text))
    return lr,z,values

def resize(e,s,r,cfg):
    lr,z,v=r
    if not s[2]:return lr
    belief=v[cfg['signal']]
    rate=clamp(1.-cfg['penalty']*clamp(1.-belief/.65))
    return contract(len(e.a),s[3],lr,s[2][cfg['mode']],rate,'focus')
def decision(e,s,r,f,cfg):
    if f:return f
    if not r:return e.p['base']
    lr,z,v=r
    t=z+cfg.get('factor',0.)*(v[cfg.get('evidence','joint')]-.35)
    return [resize(e,s,r,cfg)] if t>=cfg.get('cut',0.) else []
def run(e,rows,f,cfg):
    s=prepare(e,rows,f)
    return decision(e,s,measures(e,s,rows,cfg['parent']),f,cfg)
