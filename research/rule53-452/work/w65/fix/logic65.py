"""The released rule53 logic with three explicit, orthogonal corrections."""
if __package__ and __package__.startswith('spanver'):
    from ._rules53 import rule43b,rule44,rule47,rule48,rule53
else:
    from tools import rule43b,rule44,rule47,rule48,rule53

def decimal(s):
    """Canonicalise a non-negative decimal token without changing its integer magnitude."""
    whole,_,part=s.replace(',','.').partition('.')
    whole=whole.lstrip('0') or '0'
    part=part.rstrip('0')
    return whole+('.'+part if part else '')

def corrected(text):
    out={decimal(m.group()) for m in rule43b.NUM_RE.finditer(text)}
    out.update(str(rule43b.WORDNUM[t]) for t in rule43b._LETTERS_RE.findall(text.lower()) if t in rule43b.WORDNUM)
    return out

def annotated(spans,answer,document,mask=0,*,score=None,veto=.14,whole=.82,share=.70,span=.30,loc=.805):
    if type(mask)!=int or not 0<=mask<8:raise ValueError('rule53 correction mask')
    numbers=corrected if (mask&1) else rule43b.numbers
    if not spans:
        vals=numbers(answer)
        if vals and vals.isdisjoint(numbers(document)):
            predicted=rule43b.add_side_span(answer)
            if predicted is not None:return [predicted],'number'
        return [],'empty'
    if score is None:score=rule48.DocScore(document)
    u=score.wu(answer)
    if u<veto:return [],'answer_veto'
    if u>=whole or (share is not None and rule48.pshare_of(spans,answer)>=share):
        expanded=rule44.whole_span_from_product(spans,answer)
        if expanded is not None:return [expanded],'whole'
    docnums=numbers(document)
    scored=[]
    for l,r,text in rule44.answer_sentences(answer):
        penalty=rule47.WEIGHT_NUM if numbers(text)-docnums else 0.0
        scored.append((l,r,score.wu(text)-penalty))
    kept=[]
    for item in spans:
        left,right=int(item['start']),int(item['end'])
        relevant=[v for l,r,v in scored if l<=right and left<=r]
        if span is None or max([0.]+relevant)>=span or ((mask&2) and not relevant):
            kept.append(dict(item))
    # rule44.answer_sentences returns non-overlapping sentences with unique offsets.
    candidates=sorted(((l,r,v) for l,r,v in scored if v>=loc and (span is None or v>=span)),key=lambda x:(-x[2],x[0],x[1]))
    action='kept' if kept else 'span_veto'
    for l,r,v in candidates:
        if any(l<=int(s['end']) and int(s['start'])<=r for s in kept):
            if mask&4:continue
            break
        attrs=rule44.top_risk_span(kept) if kept else dict(risk=.5,type='unsupported_addition',confidence=.5)
        kept.append(dict(start=l,end=r,risk=attrs['risk'],type=attrs['type'],confidence=attrs['confidence']))
        action='added'
        break
    return kept,action

def transform(spans,answer,document,mask=0,**options):
    output,_=annotated(spans,answer,document,mask,**options)
    return rule53.merge_adjacent(output,1,None)
