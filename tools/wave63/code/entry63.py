"""Local inference. No fitting, corpus access or cross-request text caches."""
import math
import ground63 as base
from spanver.module import predict_type
NAMES=('attention_entropy_normalized','document_attention_mass','context_cosine',
       'surprisal_nats','posterior_document_mass')

def token_risk(ch):
    a,b,c,d,e=ch
    return max(0.,min(1.,.14*a+.06*(1.-b)+.28*(1.-c)+.25*min(1.,d/14.)+.27*(1.-e)))

def tokens(answer,document,theta):
    import lean63 as lean
    for block,words in lean.prepare(answer,document):
        for pos,vector in zip(block['coords'],base.channels(block['lm'],theta),strict=True):
            yield {'start':pos[0],'end':pos[1],'features':vector,'risk':token_risk(vector)}

def _decode_A(a,b,w,z,e,model,r):
    forecasts,ch=base.predict(b,model)
    return base.decide(b['bounds'],forecasts,r),ch

def _decode_B(a,b,w,z,e,model,r):
    import witness63 as wit
    forecasts,ch=wit.prediction(b,z,model)
    return wit.decide(b['bounds'],forecasts,r),ch

def _decode_C(a,b,w,z,e,model,r):
    import lean63 as lean
    import monotone63 as mon
    ch=base.channels(b['lm'],model['theta'])
    x=lean.design(a,b,ch,w,r[0]=='R')
    return mon.decide(x[0],{r[0]:mon.predict(x,model,r[0])},r),ch

def _decode_D(a,b,w,z,e,model,r):
    import locate63 as loc
    x,ch=loc.design(a,b,model['theta'])
    return loc.decide(loc.predict(x,model),r),ch

def _decode_E(a,b,w,z,e,model,r):
    import lean63 as lean
    import style63 as st
    ch=base.channels(b['lm'],model['theta'])
    d=lean.design(a,b,ch,w,True)
    return st.decide(d[0],st.predict(st.phrases(a,b),d,model),r),ch

def _decode_F(a,b,w,z,e,model,r):
    import lean63 as lean
    import density63 as den
    f,ch=lean.data(a,b,w,model['theta'])
    return den.decide(f,r),ch

def _decode_G(a,b,w,z,e,model,r):
    import lean63 as lean
    import resolve63 as res
    f,ch=lean.data(a,b,w,model['theta'])
    return res.decide(res.features(f,e),r),ch

def _decode_H(a,b,w,z,e,model,r):
    import residual63 as rt
    x,ch=rt.representation(a,b,w,e,model['theta'])
    return rt.decide(rt.infer(x,model,only=r[0]),r),ch

def _decode_J(a,b,w,z,e,model,r):
    import chain63 as crf
    x=crf.structure(a,b,w,e,model['theta'])
    return crf.decide(crf.data(x,model),r),base.channels(b['lm'],model['theta'])

def _decode_K(a,b,w,z,e,model,r):
    import local63 as rt
    x,ch=rt.features(a,b,w,e,model['theta'])
    return rt.decide(rt.predict(x,model,only=r[0]),r),ch

def _decode_L(a,b,w,z,e,model,r):
    import lean63 as lean
    import trace63 as rt
    f,ch=lean.data(a,b,w,model['theta'])
    return rt.decide(rt.features(a,f,e),r),ch

def _decode_PH(a,b,w,z,e,model,r):
    return (),base.channels(b['lm'],model['theta'])

def evidence(a,d,stage):
    if stage.startswith('P'):
        import facts63 as facts
        detailed=facts.inspect(a,d)
        return [(l,r,s,2 if s and s!='=' else 4 if s=='=' else 0) for (l,r),s in detailed]
    if stage in ('G','H','J','K'):
        import resolve63 as res
        return res.statements(a,d)
    if stage=='L':
        import trace63 as rt
        return rt.material(a,d)
    return []

def _feed(a,d,op):
    if op=='A':
        for b in base.prepare(a,d):yield b,None,None
    elif op=='B':
        import witness63 as wit
        blocks=list(base.prepare(a,d))
        for b,z in zip(blocks,wit.augment(a,d,blocks),strict=True):yield b,None,z
    else:
        import lean63 as lean
        for b,w in lean.prepare(a,d):yield b,w,None

def _render(a,raw,events,left,right,risks):
    out=[]
    source=0
    i=0
    for l,h in raw:
        if l<0 or h<l or h>=len(a) or out and l<=out[-1]['end']:
            raise ValueError('Нарушены границы фрагмента.')
        while source<len(events) and events[source][1]<l:source+=1
        j=source
        label=''
        overlap=0
        while j<len(events) and events[j][0]<=h:
            s,t,tag=events[j][:3]
            share=min(h,t)+1-max(l,s)
            if tag and tag!='=' and share>overlap:label,overlap=tag,share
            j+=1
        while i<len(right) and right[i]<l:i+=1
        j=i
        acc=0.
        while j<len(left) and left[j]<=h:
            acc+=risks[j]
            j+=1
        rv=.50+.44*acc/max(1,j-i)
        if label:rv=max(.8,rv)
        else:label=predict_type(a[l:h+1],0.)
        out.append(dict(start=l,end=h,type=label,risk=round(rv,8),confidence=round(.45+.5*rv,8)))
    return out

def analyze(a,d,cfg):
    stage=cfg['stage']
    op=stage[1:] if stage.startswith('P') and stage!='PH' else stage
    r=cfg['recipe']
    model=cfg['weights']
    literal=a.strip() in base._HDR.sub('\n',d)
    left=right=rt=None
    if not literal:
        from array import array
        left=array('I');right=array('I');rt=array('d')
        ev=evidence(a,d,stage)
        decode=globals()['_decode_'+op]
    else:ev=[]
    totals=[0.]*5
    count=0
    total_risk=0.
    raw=[]
    ptr=0
    for b,w,z in _feed(a,d,'literal' if literal else op):
        if literal:ch=base.channels(b['lm'],model['theta'])
        else:
            first=b['bounds'][0][2];last=b['bounds'][-1][3]
            while ptr<len(ev) and ev[ptr][1]<first:ptr+=1
            local=[]
            while ptr<len(ev) and ev[ptr][0]<=last:
                l,h,*q=ev[ptr]
                local.append((max(first,l),min(last,h),*q))
                if h>last:break
                ptr+=1
            items,ch=decode(a,b,w,z,local,model,r)
            raw.extend(items)
        for (l,h),t in zip(b['coords'],ch,strict=True):
            totals[0]+=t[0];totals[1]+=t[1];totals[2]+=t[2];totals[3]+=t[3];totals[4]+=t[4]
            value=token_risk(t)
            total_risk+=value
            if not literal:left.append(l);right.append(h);rt.append(value)
        count+=len(ch)
    if not count:raise ValueError('Ответ не содержит токенов.')
    if not literal and stage.startswith('P'):
        import facts63 as facts
        raw=facts.refine(raw,[((l,h),tag) for l,h,tag,_ in ev])
    items=_render(a,raw,ev,left,right,rt) if raw else []
    meta=dict(tokens=count,token_feature_means=[round(x/count,10) for x in totals],
              mean_token_risk=round(total_risk/count,10),token_features=NAMES,
              path='literal' if literal else 'stream',attention='conditional-copy-lm-v1',
              method=cfg['name'],score_is_probability=False,confidence_calibrated=False)
    return items,meta

