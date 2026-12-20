"""Two regimes: a single unsupported response, or separate checkable statements.
The router has no access to a data source, example id or label distribution.
"""
import numpy as np
from .grounds38 import within
from .statement38 import local,gates,bounded,parts,select
from .anchors38 import infer as anchors

def boundaries(m,z):
    options={}
    options['broad']=[[(int(a),int(b))]for a,b in m['F']]
    for name,anchor,margin,style in [('coupled',.76,.12,'together'),('largest',.68,.19,'single')]:
        cfg=dict(heuristic='sensitive',gate='strict',shape=dict(anchor=anchor,margin=margin,style=style,minimum=.47),threshold=0.)
        options[name]=anchors(m,z,cfg)[1]
    return options

def gate_map(m,z):
    base=gates(m,z)
    x,u=z
    i=m['I']
    broad=.55*base['strict']+.45*base['remedy']
    risk=.42*base['attested']+.34*base['half']+.24*base['dual']
    soft=.4*risk+.6*base['concrete']
    response={
        'half':base['half'],'strict':base['strict'],'concrete':base['concrete'],
        'robust':risk,'linked':broad,'soft':soft,
        'concur':.62*broad+.38*base['attested']}
    if 'learned-mix-source' in base:
        response.update({'fit':base['learned-mix-source'],'blend':base['learned-mix-blend'],
            'confirm':.68*base['learned-mix-pair']+.32*base['strict'],
            'dual':.47*base['learned-mix-neutral']+.53*base['concrete'],
            'both':.69*base['learned-mix-gated']+.31*base['strict']})
    return response

def routes(m,z):
    i=m['I'];n=np.bincount(i)
    x,u=z
    longest=np.bincount(i,weights=(m['B'][:,1]-m['B'][:,0]>=50))
    coherent=u['declarative']*(1.-u['answer_list'])*(u['content_claim']>=.5)
    count=np.bincount(i,weights=coherent)
    independent=np.bincount(i,weights=(u['independent']>=.40)*coherent)
    support=(1.-.46*u['guard']-.54*u['semantic'])*u['content_claim']
    backed=within(support,i)
    clarity=within(u['asserted_fact'],i)-within(u['asserted_fact'],i,'min')
    majority=within(u['grounding'],i,'mean')
    mixed=(backed>.48)&(clarity>.33)
    new_view=(within(u['subjective'],i)>.42)|(within(u['contrary']*u['guard'],i)>.53)
    prose=(x['whole_list']<.34)
    rich=prose&(count>=3)
    serial=prose&(count>=4)
    plain=prose&(count>=2)
    detailed=prose&(independent>=2)&(longest>=2)
    credible=prose&((backed>.34)|(majority>=.41))
    question=(x['disc_missing_context']<.5)
    return {
       'few':prose&(n>1),
       'two':plain,
       'prose':rich,
       'extended':serial,
       'varied':detailed,
       'clear':detailed&credible,
       'linked':plain&(mixed|new_view|serial),
       'calibrated':rich|(plain&mixed&question),
       'independent':serial|(detailed&new_view),
       'evidence':(plain&mixed)|(serial&question),
       'conservative':(serial&credible)|(plain&mixed&new_view),
       'distinct':rich&question&(credible|new_view),
       'marked':plain&new_view,
       'technical':rich&((longest>=3)|mixed),
       'unified':n<0,
       'detailed':rich&(count>=5),
       'flat':n>0,
    }

def unit_map(m,z):
    x,u=z
    i=m['I']
    n=np.bincount(i)
    g=u['guard']
    e=u['semantic']
    h=u['hybrid']
    alignment=u['grounding']
    c=(.20+.80*u['content_claim'])*(.46+.54*u['grant'])
    v=u['detail_mass']
    y=local(u,'assertion')
    agree=local(u,'agree')
    linguistics=local(u,'language')
    specific=local(u,'specific')
    margin=within(u['asserted'],i,'mean')
    vote=bounded((e-.48)*1.7)+bounded((g-.48)*1.7)+bounded((u['asserted']-.32)*2.)
    local_detail=np.maximum(u['disc_ungrounded'],v)
    opinion=bounded(u['modifier']*.68+.25*u['lift_reported']+.15*u['lift_adjective']+.17*u['lift_total'])
    conflict=bounded(np.maximum(u['contrary'],u['slot_missing']*.77)*(.35+.65*g))
    actual=.18*h+.24*u['agree']+.18*g+.20*local_detail+.10*opinion+.10*conflict
    surprise=.37*v+.19*u['disc_uninterrupted']+.17*u['disc_contrast']+.27*opinion
    general=.58*actual+.24*surprise+.18*u['asserted_fact']
    context=bounded(.49*actual+.28*surprise+.10*conflict+.13*(u['asserted']-margin[i]+.5))
    level=bounded(.42*general+.38*(vote/3.)+.20*conflict)
    summary=bounded(.50*u['asserted_fact']+.18*u['novel_claim']+.15*opinion+.17*conflict)
    # A citation, an introductory question or a word-for-word copy should
    # not gain from neighbouring unsupported content.
    ref=(u['content_claim']>.12)&(u['short_query']==0)&(u['unchanged']==0)
    options={'hybrid':h*ref,'explicit':y,'agreement':agree,'language':linguistics,
        'doubt':specific,'semantic':c*actual,'emphasis':c*general,'omitted':c*context,'corroborated':c*level,
        'contrasts':c*summary,'fact':local(u,'counter'),'relative':local(u,'relative')}
    if 'external-mix-spare' in u:
        joint=local(u,'external-mix-joined')
        own=local(u,'external-mix-own')
        options.update({'specialist':own,'weighted':joint,
            'guided':.60*general*c+.40*joint,'hybrid_fit':.52*h*ref+.48*own,
            'votes':.37*own+.38*actual*c+.25*agree})
    return options

def decode(m,score,t):
    boxes=[[]for _ in m['F']]
    for j in np.where(score>=t)[0]:
        boxes[m['I'][j]].append(tuple(map(int,m['B'][j])))
    return boxes

def infer(m,z,policy):
    left=policy['response']
    right=policy['units']
    route=routes(m,z)[policy['switch']]
    gate=gate_map(m,z)[left['gate']]
    options=boundaries(m,z)
    y=unit_map(m,z)[right['score']]
    boxes=decode(m,y,right['threshold'])
    all_regions=[]
    for i,flag in enumerate(route):
        if flag:all_regions.append(boxes[i])
        elif gate[i]>=left['threshold']:all_regions.append(options[left['shape']][i])
        else:all_regions.append([])
    return all_regions

def classify(m,z,policy):
    assert len(m['F'])==1
    if routes(m,z)[policy['switch']][0]:
        right=policy['units']
        values=unit_map(m,z)[right['score']]
        return [(int(l),int(h),float(t))for (l,h),t in zip(m['B'],values)if t>=right['threshold']]
    left=policy['response']
    gate=gate_map(m,z)[left['gate']][0]
    boxes=boundaries(m,z)[left['shape']][0] if gate>=left['threshold']else []
    return [(l,h,float(gate))for l,h in boxes]
