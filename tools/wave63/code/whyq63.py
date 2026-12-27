"""Reasons for the coincident fixed OOF counters, using only archived training statistics."""
from common63 import *
import reach63 as core
PLAN='2db83ff4772df89c1104002a5232e165476db619a52f8661d631d4190d8d6186'
SPEC='77e099a302724d751f5b99fd56e23c715b8121b51ae4a43f72d1826c2f1673fa'
CHOICE=[1,3,3,.7,.25,3]
def pair(a,b):
    assert len(a)==len(b)
    total=len(a)
    d=[abs(x-y) for x,y in zip(a,b)]
    return dict(n=total,changed=sum(x>0 for x in d),max_abs=max(d,default=0),mean_abs=math.fsum(d)/max(1,total))
def points(a,b,cut,mask):
    assert len(mask)==len(a)==len(b)
    i=[k for k,v in enumerate(mask) if v]
    assert i
    u=[a[k] for k in i];v=[b[k] for k in i]
    res=pair(u,v)
    P=[x>=cut for x in u];Q=[x>=cut for x in v]
    res.update(cut=cut,first=sum(P),second=sum(Q),flips=sum(x!=y for x,y in zip(P,Q)),
       possible=sum(abs(x-cut)<=abs(x-y) for x,y in zip(u,v)),
       closest_first=min(abs(x-cut) for x in u),closest_second=min(abs(y-cut) for y in v))
    assert res['flips']<=res['possible']
    return res
def table(side,s,z,fixed):
    key,mod,term,cut,local,extent=CHOICE
    out=dict(blocks=[],segments=[],skip=[],raw=[],final=[],chosen=[],pair_count=0,full=[],hints=0,
              block_calls=0,raw_calls=0,copied=0,empty_by_rule=0,raw_changed=0,forced=0,all_out=0)
    for index,blocks in enumerate(z[s][side]):
        spans=()
        out['pair_count']+=1
        for row in blocks:
            bounds,delta,risks,values,m=row
            # JSON represents the original interval tuples as lists. Restore their archived order and type.
            m=(*m[:3],*(tuple(map(tuple,q)) for q in m[3:]))
            active=risks[key][mod]-delta[term]
            out['blocks'].append(active)
            out['segments'].extend(values[key])
            out['skip'].extend(bool(v[-1]) for v in bounds)
            out['copied']+=sum(bool(v[-1]) for v in bounds)
            high=active>=cut
            out['block_calls']+=high
            if high:
                inblock=core.base.offsets(bounds,core.options(bounds,values[key],local,m)[extent])
            else:inblock=()
            out['raw_calls']+=bool(inblock)
            decided=core.res.harmonize(inblock,m,0)
            out['raw_changed']+=inblock!=decided
            out['forced']+=bool(decided and not inblock)
            out['empty_by_rule']+=bool(inblock and not decided)
            out['hints']+=bool(m[4])
            out['all_out']+=bool(decided)
            out['raw'].append(inblock);out['final'].append(decided)
            spans+=decided
        out['full'].append(spans)
    assert out['pair_count']==551
    assert digest(out['full'])==digest(fixed[s+'.'+side]['18651'])
    return out
def run():
    folder=RUN/'publication/audit-gates'
    reg=read(folder/'registration.json')
    assert reg['plan']==PLAN==sha(folder/'plan.md')
    assert reg['freeze']==SPEC==sha(RUN/'frozen.json') and reg['bootstrap']==sha(RUN/'uncertainty.json')
    scope=read(RUN/'uncertainty.json')['scopes']
    source=read(RUN/'frozen.json')
    assert source['primary']=='Q-18651' and source['item']['recipe']==CHOICE
    q=RUN/'Q'
    for name,val in read(q/'start.json')['files'].items():assert sha(CODE/name)==val
    for name,val in read(RUN/'certificates/counts/Q.json')['checksums'].items():assert sha(q/name)==val
    base=read(RUN/'A/training.json')
    net=read(q/'training.json')
    full=read(q/'full.json')
    assert net['predecessor']==sha(RUN/'A/training.json')
    assert full['parent']==sha(RUN/'factory/A.json') and full['repeat']
    assert full['model']==source['item']['raw_weights']
    groups={}
    for key,proof in net['training'].items():
        weights=base['training'][key]
        assert proof['index']==weights['fit_rows'] and proof['parent']==weights['sha']
        assert proof['theta']==digest(weights['theta']) and proof['n_pairs']==weights['n_pairs']
        assert len(weights['theta'])==10
        groups[key]={k:proof[k] for k in ('index','theta','n_pairs')}
    unique=len(set(x['theta'] for x in groups.values()))
    assert len(set(x['index'] for x in groups.values()))==len(groups)==10
    assert source['item']['theta'] not in {x['theta'] for x in groups.values()}
    z=unpack(q/'signals.z')
    coordinates=unpack(q/'coords.z')
    assert digest(z)==net['signals']
    raw={}
    for s in SCHEMES:
        raw[s]=table('T',s,z,coordinates)
        assert digest(raw[s]['full'])==scope[s+'.T']['results']['Q-18651']['coordinates']
    a,b=[raw[s] for s in SCHEMES]
    assert a['skip']==b['skip']
    count=lambda x,y:sum(i!=j for i,j in zip(x,y,strict=True))
    extra={u+'-'+v:count(coordinates[u]['18651'],coordinates[v]['18651'])
        for u,v in itertools.combinations(['v7.C','v7.T','gkf.C','gkf.T'],2)}
    status=dict(blocks=points(a['blocks'],b['blocks'],CHOICE[3],[True]*len(a['blocks'])),
       segments=points(a['segments'],b['segments'],CHOICE[4],[True]*len(a['segments'])),
       eligible=points(a['segments'],b['segments'],CHOICE[4],[not x for x in a['skip']]),
       raw_changes=count(a['raw'],b['raw']),final_changes=count(a['final'],b['final']),full_changes=count(a['full'],b['full']),
       other=extra)
    for s in SCHEMES:
        row=raw[s]
        status[s]={k:v for k,v in row.items() if type(v)==int}
        status[s]['coordinates']=digest(row['full'])
    out=dict(utc=now(),registration=sha(folder/'registration.json'),program=sha(Path(__file__)),
        plan=PLAN,freeze=SPEC,name=source['primary'],signals=net['signals'],coordinates=sha(q/'coords.z'),
        groups=groups,distinct=unique,full_weights=full['model'],full_theta=source['item']['theta'],diagnostics=status)
    print('distinct',unique,flush=True)
    print(json.dumps(status,sort_keys=True,indent=2),flush=True)
    lock(folder/'checked.json',out)
if __name__=='__main__':
    assert __debug__
    run()
