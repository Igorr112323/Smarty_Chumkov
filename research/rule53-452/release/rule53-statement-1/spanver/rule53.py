"""Contextual confirmation inside rule53, after the unmodified selector."""
NAME = 'rule53-statement-1'
PARAM = (1, 451, 2, 0, 0, 0.6, 0.0)
HEADS = {'context65': '99d9a2d6804dfb29bd67cc3483da1d03b5f36a060dfa72e57de36d94604b0429', 'decoded': '9f745665a752e43debaf8742eba6787fb254f035eeb95b455501c9e0e3449ce9', 'size': 198165}

from functools import lru_cache
@lru_cache(maxsize=1)
def _context():
    import json
    from .decode65 import decode
    from pathlib import Path
    data=Path(__file__).with_name('context65.zlib').read_bytes()
    return json.loads(decode(data,HEADS['context65'],HEADS['decoded'],HEADS['size']))

def canon(s):
    return ' '.join(s.casefold().replace('ё','е').split())
def is_word(c):return c.isalnum() or c=='_'
def literal(text,doc):
    if not text:return False
    end=len(text)
    j=doc.find(text)
    while j!=-1:
        k=j+end
        ok=not (j and is_word(text[0]) and is_word(doc[j-1]) or k<len(doc) and is_word(text[-1]) and is_word(doc[k]))
        if ok:
            if text[0].isdigit() and j>=2 and doc[j-1] in ',.' and doc[j-2].isdigit():ok=False
            if text[-1].isdigit() and k+1<len(doc) and doc[k] in ',.' and doc[k+1].isdigit():ok=False
            if text[-1].isdigit() and k<len(doc) and doc[k] in '%₽$€£¥°':ok=False
        if ok:return True
        j=doc.find(text,j+1)
    return False
MERGE_G = 1
MERGE_B = None
def merge_adjacent(spans, G=MERGE_G, B=MERGE_B):
    """M-adjacent(G, B): merge adjacent predicted spans of one answer (plan release52 §1)."""
    if len(spans) < 2:
        return [dict(s) for s in spans]
    ordered = sorted((dict(x) for x in spans), key=lambda x: (int(x["start"]), int(x["end"])))
    out = [ordered[0]]
    added = 0
    for cur in ordered[1:]:
        prev = out[-1]
        gap = int(cur["start"]) - int(prev["end"]) - 1
        do = (G is not None and gap <= G) or (B is not None and added + max(0, gap) <= B)
        if do:
            added += max(0, gap)
            merged = dict(prev)
            merged["start"] = int(prev["start"])
            merged["end"] = max(int(prev["end"]), int(cur["end"]))
            best = prev
            if float(cur.get("risk", 0.0)) > float(prev.get("risk", 0.0)):
                best = cur
            merged["risk"] = best.get("risk", merged.get("risk"))
            merged["type"] = best.get("type", merged.get("type"))
            merged["confidence"] = best.get("confidence", merged.get("confidence"))
            out[-1] = merged
        else:
            out.append(cur)
    return out
def _direct(raw,answer,document):
    from . import evidence34 as ev
    if len(answer)>2500 or len(document)>24000:return None
    if literal(canon(answer),canon(document)):return []
    if raw and all(x.get('risk') in (.94,.95,.96,.98) and x.get('type') in
        ('number','temporal','entity','contradiction') for x in raw):
        direct=ev.direct(answer,document)
        if direct is not None and direct==raw:
            return merge_adjacent(direct,1,None)
    return None

def _vessel66(spans,answer,document,*,after=None):
    immediate=_direct(spans,answer,document)
    if immediate is not None:
        if immediate or answer.strip()!=document.strip():
            from . import resolve65b as verify_scope
            immediate=verify_scope.after_direct(immediate,answer,document)
        return immediate if after is None else after(immediate,answer,document)
    from .evidence34 import _FAST_PARAMS
    from . import integrate65 as post
    result=post.restore(spans,answer,document,PARAM,fast=(_FAST_PARAMS,_context))
    return result if after is None else after(result,answer,document)

OPTION66=('base', 0, 'V', 0.0, 0.0, 0.0, 0)
MODEL66='5f726fd2dbcf092bf1c373902765645f8cceddcf5a3c07d912b5a3ecebffe5fa'

def _baseline66(raw,a,d):
    if OPTION66[2]=='O':
        from .module import lexical_session
        from ._rules53.rule53 import transform as original
        with lexical_session():
            return original(raw,a,d)
    return _vessel66(raw,a,d)

@lru_cache(maxsize=1)
def _heads66():
    import hashlib,json
    from pathlib import Path
    blob=Path(__file__).with_name('learn66.json').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=MODEL66:raise ValueError('Отличаются параметры локализации.')
    obj=json.loads(blob)
    if tuple(obj['choice'])!=OPTION66:raise ValueError('Несогласованные параметры оценки.')
    return obj['heads']

def _selected66(raw,a,d):
    base=_baseline66(raw,a,d)
    if OPTION66[0]=='base'or len(a)>2500 or len(d)>24000:return base
    from .local66 import portable
    exact=literal(canon(a),canon(d))if a.strip()else False
    return portable(a,d,base,exact,_heads66(),*OPTION66[3:])

def transform(spans,answer,document,*,after=None):
    result=None
    if len(answer)<=2500 and len(document)<=24000:
        if not spans and answer.strip()==document.strip() and answer.strip():result=[]
        else:
            from .relation66 import resolve
            result=resolve(answer,document)
    if result is None:result=_selected66(spans,answer,document)
    return result if after is None else after(result,answer,document)
