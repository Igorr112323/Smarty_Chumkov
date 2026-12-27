"""Equivalent loop expansions for CPython. Order of all floating point additions is retained."""
def _walk_segments(a):
    st=0
    locations=[]
    units=[]
    last=n=0
    has_breaks=('\n' in a or '\r' in a)
    for m in _TOK.finditer(a):
        start,end=m.span()
        token=m.group()
        if n>st and has_breaks and (a[last] in '\n\r' if start==last+1 else _SPLIT.search(a,last,start)):
            units.append((st,n))
            st=n
        n+=1
        locations.append((start,end,token))
        last=end
        ch=token[-1]
        if n-st>=96 or ((ch in '.!?…' or (ch in "\"»')]" and _END.search(token))) and
                       not (token.lower() in _ABBR or (len(token)==2 and token[0].isupper() and ch=='.'))):
            units.append((st,n));st=n
        if n==256:
            if st<n:units.append((st,n))
            yield locations,units
            st=n=0
            locations=[];units=[]
    if n:
        if st<n:units.append((st,n))
        yield locations,units

def _segments(a):
    # Immutable views shared by text and feature analysis during one operation.
    memo=_seg_request.get()
    if memo is None or len(a)>262144:return _walk_segments(a)
    prior=memo.get(a)
    if prior is None:
        if len(memo)>=2:return _walk_segments(a)
        prior=memo[a]=tuple(_walk_segments(a))
    return iter(prior)

def analyze(a,d,cfg):
    saved=_seg_request.set({})
    try:return _analyze_once(a,d,cfg)
    finally:_seg_request.reset(saved)

def number(x,k):
    if not k and x.isdecimal():return '#'+(x.lstrip('0') or '0')
    return _general_number(x,k)

def _words_to_tables():
    months=dict(_ABBR)
    for j,root in enumerate(_MONTHS,1):
        for end in ('','я','ь','а','е','ю','ем','ом'):
            months.setdefault(root+end,j)
    units={}
    for start,abbr,scale,name in _UNITS:
        units.setdefault(abbr,(scale,name))
        for end in ('','ь','ы','а','ов','ок','я','е','у','ах','ам','ами','ой','и','ек','ей','ом','ях','ем','ю','у','ка','ки'):
            units.setdefault(start+end,(scale,name))
    return months,units
def unit(s):return _unit_table.get(s,(0,''))
def month(s):return _month_table.get(s)

def channels(lm,theta):
    log=math.log;exp=math.exp
    o0,o1,o2,o3,o4=theta[:5]
    s0,s1,s2,s3,s4=theta[5:10]
    n0=lm[0][0] if lm else 0
    # The document token count is invariant across a single answer block.
    if n0:
        z=o0+s0/(1+n0)
        w0=exp(z)
        h0=w0*(log(n0)-z)
    else:w0=h0=0.
    features=[]
    for row in lm:
        assert row[0]==n0
        norm=1.+w0
        mass=w0
        pd=w0*row[5]/n0 if n0 else 0.
        pa=1./65536
        entropy=h0
        outputs=1+n0
        n=row[1]
        if n:
            z=o1+s1/(1+n)
            weight=exp(z)
            norm+=weight
            entropy+=weight*(log(n)-z)
            outputs+=n
            mass+=weight
            pd+=weight*row[6]/n
        n=row[2]
        if n:
            z=o2+s2/(1+n)
            weight=exp(z)
            norm+=weight
            entropy+=weight*(log(n)-z)
            outputs+=n
            mass+=weight
            pd+=weight*row[7]/n
        n=row[3]
        if n:
            z=o3+s3/(1+n)
            weight=exp(z)
            norm+=weight
            entropy+=weight*(log(n)-z)
            outputs+=n
            pa+=weight*row[8]/n
        n=row[4]
        if n:
            z=o4+s4/(1+n)
            weight=exp(z)
            norm+=weight
            entropy+=weight*(log(n)-z)
            outputs+=n
            pa+=weight*row[9]/n
        l=log(norm)
        total=pd+pa
        features.append(((l+entropy/norm)/log(outputs) if outputs>1 else 0.,mass/norm,row[10],-log(total/norm),pd/total))
    return features

def _log_values(lm,theta):
    log=math.log;exp=math.exp
    o0,o1,o2,o3,o4=theta[:5]
    s0,s1,s2,s3,s4=theta[5:10]
    n=lm[0][0] if lm else 0
    w0=exp(o0+s0/(1+n)) if n else 0.
    for row in lm:
        assert row[0]==n
        a=1./65536
        s=1.+w0
        if n:a+=w0*row[5]/n
        k=row[1]
        if k:
            w=exp(o1+s1/(1+k))
            s+=w
            a+=w*row[6]/k
        k=row[2]
        if k:
            w=exp(o2+s2/(1+k))
            s+=w
            a+=w*row[7]/k
        k=row[3]
        if k:
            w=exp(o3+s3/(1+k))
            s+=w
            a+=w*row[8]/k
        k=row[4]
        if k:
            w=exp(o4+s4/(1+k))
            s+=w
            a+=w*row[9]/k
        yield log(a)-log(s)
def ratio(lm,pair):
    u,v=pair
    return [z-p for z,p in zip(_log_values(lm,v),_log_values(lm,u),strict=True)]
