"""Exact local statement reuse and bounded control flow for the pinned common implementation."""
from pathlib import Path
import re,textwrap
PLAN='6ddf3883d224393fafaf31c7d3fa109402f2a32eb46cb7304adaf53a40880110'
def exact(text,a,b):
    if text.count(a)!=1:raise ValueError('Revision mismatch: '+a[:64])
    return text.replace(a,b)
def segment(text,left,right,body):
    return text[:text.index(left)]+body+'\n'+text[text.index(right,text.index(left)):]
def semantic(raw):
    s=raw.decode('utf8')
    a="""        row=_wordlist(text)
        if '?' in row[1] or _NEUTRAL.match(text):continue
        if text in labels:
            positives+=1
            continue"""
    b="""        if text in labels:
            positives+=1
            continue
        row=_wordlist(text)
        if '?' in row[1] or _NEUTRAL.match(text):continue"""
    return exact(s,a,b).encode('utf8')

def witness(s):
    s=exact(s,'        self.units=[]','        self.units=[]\n        self.facts=[]')
    s=exact(s,'            self.units.append(packet)','            self.units.append(packet)\n            self.facts.append((frozenset(packet[1]),frozenset(packet[2]),len(packet[0])))')
    s=exact(s,'        roots,actors,nums,neg,order=_summary(rows)\n','')
    s=exact(s,'        counts={}\n        for _,k in sorted','''        roots,actors,nums,neg,order=_summary(rows)
        digits=frozenset(nums)
        participants=frozenset(actors)
        nroots=len(roots)
        denom=max(1,nroots)
        counts={}
        for _,k in sorted''')
    s=exact(s,'            shared=len(terms&roots)','            alignment,quantities,nterms=self.facts[j]\n            shared=len(terms&roots)')
    s=exact(s,'            absent=len(roots)-shared','            absent=nroots-shared')
    s=exact(s,'            outside=len(terms)-shared','            outside=nterms-shared')
    s=exact(s,'            support=shared/max(1,len(roots))','            support=shared/denom')
    s=exact(s,'            fit=shared/max(1,len(terms|roots))','            fit=shared/max(1,nterms+absent)')
    s=exact(s,'not set(nums)<=set(values)','not digits<=quantities')
    s=exact(s,'extra_name=bool(set(actors)-set(names))','extra_name=not participants<=alignment')
    prefix='                support=(0.,0.,0.,0.)\n                for j in locs[:12]:'
    a=s.index(prefix)
    b=s.index('                tri=1.',a)
    extra='''                pending=(k,keys[prev[i]] if prev[i]>=0 else None,keys[nxt[i]] if nxt[i]>=0 else None)
                support=cache.get(pending)
                if support is None:
'''+textwrap.indent(s[a:b],'    ')+'''                    cache[pending]=support
'''
    s=s[:a]+extra+s[b:]
    s=exact(s,'        result=[]\n        for i,row in enumerate(rows):','        result=[]\n        cache={}\n        for i,row in enumerate(rows):')
    s=exact(s,'def _next_counts(doc,rows,history):','_ROOTS64=tuple(math.sqrt(j) for j in range(26))\ndef _next_counts(doc,rows,history):')
    return exact(s,'cosine=equal/math.sqrt(al*dl)','cosine=equal/_ROOTS64[al*dl]')

BRANCH=r'''
def _block_result64(b,states):
    if not states:return None
    if all(s[6] for s in states):return ()
    if all(s[7] and not s[6] for s in states):
        coords=b['coords']
        return ((coords[0][0],coords[-1][1]),)
    return None

def _lazy_blocks64(doc,answer,theta):
    for b,rows in prepare(answer,doc):
        doc0=b['witness']
        states=[]
        for lo,hi,l,h,copied in b['bounds']:
            states.append(doc0.compare(rows[lo:hi],copied,False if copied else abstains(answer[l:h+1])))
        fixed=_block_result64(b,states)
        if fixed is not None:
            yield fixed,channels(b['lm'],theta)
        else:
            yield _joint_design64(answer,(b,rows,states,doc0.anchors(rows)),theta)

def _xa64(rows,model):
    result=[]
    for get,_ in rows:
        if isinstance(get,tuple):result.extend(get)
        else:result.extend(_a_choose64(_a_scores(get(False),model),model['recipe']))
    return tuple(result)

def _xc64(rows,model):
    result=[]
    delta,*recipe=model['recipe']
    heads=model['heads'][str(delta)]
    for get,_ in rows:
        if isinstance(get,tuple):result.extend(get)
        else:result.extend(_c_choose64(_c_scores(get(True),heads),recipe))
    return tuple(result)

def _replaced64(answer,ap,cp,op):
    if op[0]!='add' or not ap or not cp:return False
    if not all(op[1]<=l<=r<op[2] for hyp in (ap,cp) for l,r in hyp):return False
    return bool(xd64._vote(answer,(ap,cp),2))
'''
ACC=r'''        out[0]+=val[1]
        if dimension>=3:
            out[1]+=val[2]
            out[2]+=val[3]
            if dimension==4:out[3]+=val[4]
        if dimension not in (1,3,4):
            for k in range(3 if dimension>3 else 1,dimension):out[k]+=val[k+1]'''
def tree(packed):
    head='def _tree(ensemble,x):\n'
    if packed:
        head+='''    if len(ensemble)==4:
        base,starts,rows,stride=ensemble
        out=base.copy()
        dimension=len(out)
        for first in starts:
            j=first
            val=rows[j]
            while val[0]>=0:
                j=j+1 if x[val[0]]<=val[1] else first+val[2]
                val=rows[j]
'''+textwrap.indent(ACC,'    ')+'''
        return tuple(z/1000000. for z in out)
'''
    return head+'''    base,trees=ensemble
    out=base.copy()
    dimension=len(out)
    for t in trees:
        j=0
        val=t[j]
        while val[0]>=0:
            j=j+1 if x[val[0]]<=val[1] else val[2]
            val=t[j]
'''+ACC+'''
    return tuple(z/1000000. for z in out)

'''
def attach(raw,packed):
    s=witness(raw.decode('utf8'))
    s=segment(s,'def _tree(ensemble,x):','def _logistic(model,x):',tree(packed))
    s=exact(s,"    pl=_logistic(model['linear'],global_x)","    pl=0.0 if MIX[model['recipe'][0]][2]==0.0 else _logistic(model['linear'],global_x)")
    s=segment(s,'def _xa64(rows,model):','def _no_q64(answer,ap,cp):',BRANCH)
    s=exact(s,"    if lazy and op[0]=='clear':\n        return (),(),_channels64(doc,answer,theta)",
        """    if lazy and (op[0]=='clear' or (op[0]=='add' and op[1]==0 and op[2]==len(answer))):
        return xd64.finalize64((),op),(),_channels64(doc,answer,theta)""")
    s=exact(s,"    rows=tuple(_joint_design64(answer,block,theta) for block in prepare64(doc,answer))",
             "    rows=tuple(_lazy_blocks64(doc,answer,theta))")
    s=exact(s,"    qp=() if lazy and _no_q64(answer,ap,cp)","    qp=() if lazy and (_no_q64(answer,ap,cp) or _replaced64(answer,ap,cp,op))")
    compile(s,'joined.py','exec')
    return s.encode('utf8')
def rows(source):
    return exact(source,'            result=(base,starts,source,stride)',
       """            result=(base,tuple(j//stride for j in starts),tuple(struct.iter_unpack('<%di'%stride,data)),stride)""")
