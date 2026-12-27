"""Exact quotation case. Every answer token still has five learned signals and a risk."""
def _citation(a,text,theta,name):
    src=[]
    dc,db,dt={}, {}, {}
    positions,pairs,triples={},{},{}
    prev=older=-1
    cache={}
    for match in _TOK.finditer(text):
        key=_norm(match.group(),cache)[2]
        pos=(len(src),0)
        src.append(key)
        dc[key]=dc.get(key,0)+1
        positions[key]=pos
        if prev>=0:
            pair=prev<<16|key
            db[pair]=db.get(pair,0)+1
            pairs[pair]=pos
            if older>=0:
                triple=older<<32|pair
                dt[triple]=dt.get(triple,0)+1
                triples[triple]=pos
        older,prev=prev,key
    index=(None,None,None,None,src,dc,db,dt,positions,pairs,triples,None,None)
    history=[{},{},0,-1,-1]
    sums=[0.]*5
    count=0
    risk=0.
    hits=_TOK.finditer(a)
    while True:
        items=[]
        for m in hits:
            items.append(_norm(m.group(),cache))
            if len(items)==256:break
        if not items:break
        signals=channels(_next_counts(index,items,history)[0],theta)
        for t in signals:
            sums[0]+=t[0];sums[1]+=t[1];sums[2]+=t[2];sums[3]+=t[3];sums[4]+=t[4]
            risk+=token_risk(t)
        count+=len(items)
    if not count:raise ValueError('Ответ не содержит токенов.')
    return [],dict(tokens=count,token_feature_means=[round(x/count,10) for x in sums],
        mean_token_risk=round(risk/count,10),token_features=NAMES,path='literal',
        attention='conditional-copy-lm-v1',method=name,score_is_probability=False,confidence_calibrated=False)

