"""Pure one-way source transform of the locked L47. Inputs unchanged on disk."""
from hashlib import sha256
BASE='d544cfe2495e30fcdf5f37f96306511f890f971879d8954cda072e8f194073aa'
PLUG='9f5f74c11f5fd32ffbb40f31d12552d79e0f24f887249fc525adccc30480d38b'
def transform(product:bytes,plugin:bytes)->tuple[bytes,bytes]:
    assert __debug__ and sha256(product).hexdigest()==BASE and sha256(plugin).hexdigest()==PLUG
    body=product.decode('utf-8').split('\n')
    changes={}
    def replace(first,last,key,code):
        assert key in body[first-1],(first,key,body[first-1][:60])
        assert not any(i in changes for i in range(first,last+1))
        for i in range(first,last+1):changes[i]=[]
        changes[first]=code.strip('\n').split('\n')
    # The same exact input need not be split twice if splitting it under
    # the smaller limit completed successfully.
    replace(1183,1183,'clauses = _split',"""            clauses = parts if doc == answer else _split(doc, 384)""")
    # Resolve computes the directed parse before matching. Its first result is
    # also the source of the numeric template. Reuse it only in the same call.
    replace(1527,1530,'def match(','''                def match(self, text, previous, pair=None):
                    if pair is None:
                        if text in self.literals or f.neutral(text):
                            return ('=', 4)
                        pair = _directional64(text, self.cache, self.patterns)''')
    replace(1620,1620,'item = _directional64',"""                        parsed50 = _directional64(text, src.cache, src.patterns)
                        item = parsed50[0]""")
    replace(1624,1624,'pending.append',"""                            pending.append((len(events), key, parsed50, l, r))""")
    replace(1629,1629,'src.match',"""                        (tag, v) = src.match(text, previous, parsed50)""")
    replace(1640,1642,'in pending',"""                for (index, key, parsed50, l, r) in pending:
                    if key not in memo:
                        memo[key] = src.match(*key,parsed50)""")
    # The events are ordered. For fixed l/r endpoints agree() only uses the
    # first and last intersecting non-neutral endpoint. No forced entries are
    # removed here. Preserve arbitrary order by retaining the original loop.
    replace(1817,1825,'clauses =',"""            clauses = _project(bounds)
            if m[1] and m[3]:
                return choices
            if m[2]:
                return choices
            if m[4] or any(x[1]>=y[0] for x,y in zip(events,events[1:])):
                for (j,(x,_)) in enumerate(clauses):
                    for (_,y) in clauses[j:]:
                        out = tuple(_bindings64()[2](((x,y),),m,events,2))
                        if out and out not in seen:
                            seen.add(out)
                            choices.append(out)
                return choices
            marked=[(a,b) for a,b,t,k in events if t!='=']
            ends=[]
            for _,y in clauses:
                hit=next((b for a,b in reversed(marked) if a<=y),-1)
                ends.append((y,hit))
            for j,(x,_) in enumerate(clauses):
                left=next((a for a,b in marked if b>=x),None)
                other=next((a for a,b,_,_ in events if b>=x),None)
                for y,hit in ends[j:]:
                    if left is not None and left<=y:
                        out=((left if left>x else x,hit if hit<y else y),)
                    elif other is not None and other<=y:
                        continue
                    else:
                        out=((x,y),)
                    if out not in seen:
                        seen.add(out)
                        choices.append(out)
            return choices
""")
    # Work in exact integer coordinates. Intersection test IoU>=1/2 is
    # equivalent to 3*overlap >= len(A)+len(B). Preserve all fsum orders.
    replace(1862,1875,'mark =',"""            mark=[];dice=[];hit50=[]
            length=b+1-a
            size=length/width
            for (c,d),p in dist:
                if d<a or c>b:continue
                hit=(b if b<d else d)-(a if a>c else c)+1
                span=d+1-c
                den=length+span
                if 3*hit>=den:mark.append(p)
                dice.append(p*(2.0*hit/den))
                if 2*hit>=span:hit50.append(p)
            return math.fsum(mark),math.fsum(dice),math.fsum(hit50),math.fsum(p*size for _,p in dist)""")
    # All candidates are nonempty whenever ae is nonempty. In the false arm
    # switch38 neither reads intervals nor computes evidence33. No call result
    # or model-dependent information is retained between requests.
    replace(1956,1961,'base = _new64',"""            if not ae:return (gate,())
            possible=context[2][0] not in ('add','clear') and not sem_apply(off,context[2])
            if not possible:
                if gate+.08<.70:return (gate,())
                if not (gate-.08>=.70):
                    from .plugin64 import switch38
                    if not switch38(a,pair,bounds,gate,ae,False,model,context,clean_document):return (gate,())
                if not initial or (m[1] and m[3]):return (gate,ae)
            base=_new64((state,margin,x),model,ae,_whole(state))
            if possible:
                from .plugin64 import switch38
                if not switch38(a,pair,bounds,gate,base,possible,model,context,clean_document):return (gate,())""")
    # Skip ratios with zero numerator. The count used in group 3
    # is unique within the block. Keeping any memoisation for that column is
    # unnecessary. Operations, intermediate floats and addition order stay fixed.
    replace(1659,1681,'def ratio(','''        def ratio(lm,pair):
            u,v=pair
            logs=[]
            exp=math.exp;log=math.log
            memo=[{}, {}, {}, None, {}]
            for row in lm:
                p=q=1/65536
                r=s=1.
                for i in (0,1,2,3,4):
                    k=row[i]
                    if not k:continue
                    group=memo[i]
                    weights=group.get(k) if group is not None else None
                    if weights is None:
                        weights=(exp(u[i]+u[i+5]/(1+k)),exp(v[i]+v[i+5]/(1+k)))
                        if group is not None:group[k]=weights
                    a,b=weights
                    r+=a
                    s+=b
                    y=row[i+5]
                    if y:
                        p+=a*y/k
                        q+=b*y/k
                logs.append((log(q)-log(s))-(log(p)-log(r)))
            return logs''')
    final='\n'.join(z for i,row in enumerate(body,1) for z in changes.get(i,[row]))
    compile(final,'product.py','exec',dont_inherit=True,optimize=0)
    return final.encode('utf8'),plugin
