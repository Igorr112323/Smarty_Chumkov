"""Equivalent cache of regex nonmatches. Never a cache of predictions or cross-request inputs.

The guarded patterns have only digit classes, never a specific digit or back-reference
in their matching conditions. Mapping ASCII digits to the same ASCII class preserves
locations, word boundaries, lengths and all the audited matches. Values of numbers,
numbers in the document, case and word identity still enter the original calculations.
"""
from engine63 import *
import re
_PROOF='proof'
def change(text,src,dst):
    assert text.count(src)==1,src
    return text.replace(src,dst)
START="""    fast=_shape_cache.get()
    mask=_mask(text) if fast is not None else None
    simple=(fast is not None and mask in fast[0])
    if simple:s=text
    else:
        s=_CITATION.sub(lambda m:m.group(1),_LIST.sub('',text)).replace('ё','е').replace('Ё','Е')
        for pat,new in _ALIASES:s=pat.sub(new,s)
        s=s.replace('№',' ')
"""
END="""        if (not simple and fast is not None and len(fast[0])<8192 and s==text and
                not m and not back and not cause):fast[0].add(mask)
"""
DIRECTION="""    fast=_shape_cache.get()
    mask=_mask(raw) if fast is not None else None
    if fast is not None and mask in fast[1]:return parsed,frozenset()
    p = _PASSIVE.search(raw)
"""
DIRECTION_END="""    if fast is not None and len(fast[1])<8192 and not p and not action and not targets:fast[1].add(mask)
"""
FLAGS="""def flags(t):
    fast=_shape_cache.get()
    if fast is None:return _old_flags(t)
    memo=fast[2]
    key=_mask(t)
    val=memo.get(key)
    if val is not None:return (val[0],('',t),*val[1:])
    result=_old_flags(t)
    if not result[1][0] and len(memo)<8192:memo[key]=(result[0],*result[2:])
    return result
"""
def adapt(text,tag):
    old,ops=material(text,tag)
    lines=old.splitlines(True)
    tasks=[]
    for mod,node in functions(old):
        region=mod.removeprefix('_assemble_')
        n=node.name
        s=textwrap.dedent(''.join(lines[node.lineno-1:node.end_lineno]))
        if region=='outer' and n=='analyze':
            s=change(s,'saved=_seg_request.set({})','saved=_seg_request.set({})\n    extra=_shape_cache.set((set(),set(),{}))')
            s=change(s,'finally:_seg_request.reset(saved)','finally:\n        _seg_request.reset(saved)\n        _shape_cache.reset(extra)')
        elif region=='facts' and n=='parse':
            start=s.index('    s = _CITATION.sub(');end=s.index('    raw = _SYMS.findall(s)')
            s=s[:start]+START+s[end:]
            s=change(s,'    if relations:\n        m = _CAUSE','    if relations and not simple:\n        m = _CAUSE')
            s=change(s,"    if 'ban' in ops:",END+"    if 'ban' in ops:")
        elif region=='scope' and n=='directional':
            s=change(s,'    p = _PASSIVE.search(raw)\n',DIRECTION)
            s=change(s,'    if _ACTION.search(raw) and','    action=_ACTION.search(raw)\n    if action and')
            s=change(s,'    return ((terms, nums,',DIRECTION_END+'    return ((terms, nums,')
        elif region=='scope' and n=='quantity':
            s=change(s,'    text = _DATE.sub(convert, text)',"    if text.count('.')+text.count('/')>=2:text = _DATE.sub(convert, text)")
            s=change(s,'value = f.number(z, 0)[1:]',"value = (z.lstrip('0') or '0') if z.isdecimal() else f.number(z, 0)[1:]")
        elif region=='proof' and n=='flags':
            s=change(s,'def flags(t):','def _old_flags(t):')+'\n'+FLAGS
        elif region=='ground' and n=='_next_counts':
            s=change(s,'        lm.append((n, dn, tn, total, an, hits, du, dv, hist.get(h, 0), pairs.get(p, 0), cosine))',
                '        count=hist.get(h,0)\n        joint=pairs.get(p,0)\n        lm.append((n,dn,tn,total,an,hits,du,dv,count,joint,cosine))')
            s=change(s,'hist[h] = hist.get(h, 0) + 1','hist[h]=count+1')
            s=change(s,'pairs[p] = pairs.get(p, 0) + 1','pairs[p]=joint+1')
        elif region=='outer' and n=='_next_counts':
            s=change(s,'        lm.append((n,dn,tn,total,an,hits,du,dv,hist.get(h,0),pairs.get(p,0),cosine))',
                '        count=hist.get(h,0)\n        joint=pairs.get(p,0)\n        lm.append((n,dn,tn,total,an,hits,du,dv,count,joint,cosine))')
            s=change(s,'hist[h]=hist.get(h,0)+1','hist[h]=count+1')
            s=change(s,'pairs[p]=pairs.get(p,0)+1','pairs[p]=joint+1')
        else:continue
        tasks.append((node.lineno-1,node.end_lineno,textwrap.indent(s,' '*node.col_offset)))
        ops.append([region,n,'E2'])
    for i,j,repl in reversed(tasks):lines[i:j]=[repl]
    a=''.join(lines)
    if tag=='entry63.py':
        a+="""\nimport re as _re
_shape_cache=ContextVar('per_call_predicates',default=None)
_mask_chars=_re.compile('[1-9]')
def _mask(text):
    return _mask_chars.sub('0',text)
"""
    compile(a,tag,'exec')
    return a,ops
def make(it):
    return compile_pair(it,'E2',adapt,dict(engine=sha(Path(__file__))))
def main(stages):
    from compat63 import catalog
    for it in ([selected()[0]] if stages==['--selected'] else [catalog(s)[0] for s in stages]):
        p=make(it)
        assert p['bytes']>0
if __name__=='__main__':main(sys.argv[1:] or TRIALS)
