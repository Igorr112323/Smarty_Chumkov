"""Deferred scoring paths, with the original support_windows import in shape."""
from .evidence34 import _regex66
_rx66=_regex66((('документ|контекст|предоставлен|представлен|в тексте|источник|материал|на ваш вопрос|запрос|отрывк', 2), ('однако|тем не менее|например|при этом|в частности|кроме того|можно|но |хотя|также|чтобы|таким образом|если|исходя из', 2), ('(?<!\\w)(?:не|нет|никогда|без|ни)(?!\\w)', 2), ('(?:[^.!?\\n]|\\.(?=\\d)){1,1400}(?:[.!?]+|$)?', 0)),((34, 0, 404), (34, 0, 429), (34, 0, 92), (32, 0, 75)),'78daed53cd6ed340109e2d9b38294de2b44db2816d494bd36454b5981f27567e8801a12255a8171e0109891b372e48e5ef8038f116dcb8f116bc008fc225cc3ab1bdf6c6a117a41e3291b39ed96ffebe196f54aab5ba903b7bed4e178bebe58a5dddaa8b66fbb0502c91b2596b884eb7ce215fb20eba79f940be073a1eca0f80037c82237471dc2dc8c7f293fc0ce2f5110ec2ebd84c18657d243f420c9df470823ebac9a069183a64b9272f00872a9328de497b2d85ff3e9aebb2b5b41a74c58f03f4d2e6b095531ca38703f1f50635ece8917cb23b38146f7a047128cb3cbd83cf22258c428527bb14c326f6096a5eecb7424394cbc7b330f840ac01a3995c2b59bbb1a3e24315114d407cd9d74b1dc9165dbbf41f0c8d1e57bcda0a3c26411fcaec8b17b7662ae19e1b448c843b8c18255a1c83c871d6203df1e79856c68f42a9528c04f7c3da7f3570141a7b5154f1b31cbdcb96f8dec0a70651e7e2dbb6b61094b3479dbe6be2a991ed2e9e89972749b0a7888a013e19fb71fb3d3bd83dd51aad98270ee3ad894b99cfe29c28f2b03f1fd69a952bb01aaf94815996a25f8c6d75c45fc4f1cdd99ae95c04811cb159a4525c8a5554ae1e85cc1560164cc566d3f66df6d6b26b1b7b5558839908bb2c4f78005b07462e3bed5dcabdddb1d9b4763dc63161e5f23975cf20120e323a78f49b19c8c420d274738c49418d0b03c693d9967a9970bde6a5d5f0d97bda9cea1420d92e376f348f457ca5cb4e51a8576b5498601696cd64aeb005ee1cf4b299ae2c60d824822532f2ec016430cc1731a427d0a959445ce21db246698c28a39d4c707af0dcdc126ee8e9596819203d33739b00cc6c3c415d62cf7499d2939b47f6e19fa2e07009dc4a56b2922b24d3ff0a5fc94a5672d5bef38b4bc217e0fe02ba8abe29')
import re,math
from collections import Counter
from .evidence34 import _WORD,_HEADER,STOPWORDS,predict_type,stem,claims,roots,span,align,direct
from .lean_terms65 import NOTICE,DIGIT
META = _rx66[0]
TURN = _rx66[1]
NEG = _rx66[2]
def ngrams(seq, n):
    return set(zip(*(seq[k:] for k in range(n))))
def shape(answer, document, semantic=None):
    from .support_windows import _signal_flags65, divide, run
    """Describe support, dependence on one source passage, and local changes of topic."""
    from .feat65 import _aligned65
    n, token = _aligned65(answer, document, align)
    paragraphs = [roots(t) for t in _HEADER.split(document) if t.strip()]
    doc = [w for p in paragraphs for w in p]
    freq = Counter(doc)
    sets = list(map(set, paragraphs))
    bigrams = ngrams(doc, 2)
    trigrams = ngrams(doc, 3)
    nums = set(DIGIT.findall(_HEADER.sub('',document)))
    semantic = semantic or {}
    size = len(answer)
    parts = claims(answer)
    def block(s, begin, end, rows):
        ws = roots(s)
        vocab = set(ws)
        missing = [w not in freq for w in ws]
        digits = set(DIGIT.findall(s))
        overlapping = sorted((len(vocab & p) for p in sets),reverse=True) + [0,0]
        nb = ngrams(ws,2)
        nt = ngrams(ws,3)
        words = _WORD.findall(s)
        names = [w[:5].lower().replace('ё','е') for w in words[1:] if w[0].isupper()]
        refusal = NOTICE.search(s)
        intro = META.search(s)
        link = TURN.search(s)
        f = [len(s),len(ws),len(words),len(vocab),len(words)-len(vocab),len(names),
             sum(w not in freq for w in names),len(digits),len(digits-nums),
             sum(missing),divide(sum(missing),len(ws)),run(missing),run(not m for m in missing),
             divide(len(vocab-freq.keys()),len(vocab)),divide(run(missing),len(ws)),
             len(nb & bigrams),divide(len(nb & bigrams),len(nb)),
             len(nt & trigrams),divide(len(nt & trigrams),len(nt)),
             sum(freq[w] for w in ws),divide(sum(freq[w] for w in ws),len(ws)),
             overlapping[0],overlapping[1],divide(overlapping[0],len(vocab)),
             len(vocab & freq.keys())-overlapping[0],divide(overlapping[1],overlapping[0]),
             len(NEG.findall(s)),s.count('*'),s.count('.'),s.count(','),s.count('\n'),
             int(bool(refusal)),int(bool(intro)),int(bool(link)),
             len(s)-refusal.end() if refusal else 0,refusal.start() if refusal else -1,
             int(bool(refusal and intro)),int(bool(refusal and link)),len(s.split('\n')[0]),
             sum(bool(c.isupper()) for c in s),sum(c.isdigit() for c in s)]
        f += _signal_flags65(s)
        for j in range(5):
            values = [t[1][j] for t in rows]
            mean = divide(sum(values),len(values))
            f.extend([mean, min(values,default=0), max(values,default=0),
                      divide(sum((v-mean)**2 for v in values),len(values))])
        if semantic:
            f += [semantic.get((begin,end),semantic[(0,size-1)])]
        return f

    full = block(answer,0,size-1,token)
    units = []
    pos = 0
    for a,b,s in parts:
        start = pos
        while pos < len(token) and token[pos][0] <= b:
            pos += 1
        if len(s)>=10:
            units.append((a,b,block(s,a,b,token[start:pos]) if len(s)<size else full))
    summary = []
    columns = [0,8,9,10,11,13,16,18,23,24,31,53,57,61,65]
    if semantic:
        columns.append(-1)
    for j in columns:
        values = [x[j] for _,_,x in units] or [full[j]]
        lo,hi = min(values),max(values)
        summary.extend([lo,hi,hi-lo,sum(values)/len(values),values[0],values[-1]])
    group = full + [n,len(parts),len(sets),len(nums),divide(size,len(document)),divide(len(token),n),
                    sum(bool(NOTICE.search(s)) for _,_,s in parts),
                    len(document),len(doc),divide(len(doc),len(freq))] + summary
    return group, [(a,b,x+[a/size,(b+1)/size,(b-a+1)/size,int(a==0),int(b==size-1)]
                     +[x[j]-full[j] for j in columns]+group) for a,b,x in units if b-a+1<size]
def forest(trees, x):
    # Internal node [feature, cutoff, right child], left child follows in preorder.
    totals = None
    for tree in trees:
        i = 0
        while tree[i][0] >= 0:
            key, limit, right = tree[i]
            i = i+1 if x[key] <= limit else right
        if totals is None:
            totals = [0.] * (len(tree[i])-1)
        for j,v in enumerate(tree[i][1:]):
            totals[j] += v
    return [a/len(trees) for a in totals]
def style(answer):
    terms = [w[:6] if w[0].isalpha() else '#' for w in _WORD.findall(answer.casefold())]
    return set(terms) | {a+' '+b for a,b in zip(terms,terms[1:])}
def adjust(y, x, keywords, head):
    z = [min(3.,max(-3.,(v-m)/s)) for v,m,s in zip(x,head['mu'],head['sd'])]
    alpha = head['alpha']
    out = list(y)
    for j,(b,coef,lexicon) in enumerate(head['weights']):
        score = b+sum(a*w for a,w in zip(z,coef))+math.fsum(lexicon.get(k,0) for k in keywords)
        out[j] = (1-alpha)*y[j]+alpha/(1+math.exp(-max(-40.,score)))
    return out
def estimate(answer, document, head, semantic=None):
    x, units = shape(answer,document,semantic)
    y = forest(head['global'],x)
    if 'style' in head:
        y = adjust(y,x,style(answer),head['style'])
    local = [(a,b,forest(head['local'],z)[0]) for a,b,z in units]
    return y, local
def decode(answer, document, scores, cut, policy='adaptive', checked=False):
    if not checked:
        special = direct(answer,document)
        if special is not None:
            return special
    (p,whole,mass), items = scores
    risk = .6*p+.2*whole+.2*mass
    n = len(answer)
    if risk < cut:
        return []
    i,j,local = max(items,key=lambda z:z[-1],default=(0,n-1,0.))
    if policy=='full' or local<.04 or n<74:
        i,j=0,n-1
    elif policy=='local' and 2*local<whole:
        i,j=0,n-1
    elif policy not in ('local','full'):
        # High support for the whole statement widens the selected context.
        ratio = .51 if policy=='hybrid' else min(1.,.51+max(0.,mass-.37)*.96)
        if policy=='context':
            ratio=min(.94,.504+max(0.,mass-.46)*.95)
        width = min(n, math.ceil(n*ratio))
        if j-i+1 < width:
            i = min(max(0,(i+j-width+1)//2),n-width)
            j = i+width-1
            while i>0 and answer[i].isalnum() and answer[i-1].isalnum():
                i-=1
            while j+1<n and answer[j].isalnum() and answer[j+1].isalnum():
                j+=1
    while i<j and answer[i].isspace():
        i+=1
    while i<j and answer[j].isspace():
        j-=1
    return [span(i,j,risk,predict_type(answer[i:j+1],.2))]
def long_spans(answer,document):
    """Linear pass. No cross product of document windows and answer windows."""
    if not answer.strip() or answer.strip() in document:
        return []
    vocab, numbers = set(), set()
    for m in _WORD.finditer(document):
        w = m.group().lower().replace('ё','е')
        if w[0].isdigit():
            numbers.add(w.replace(',','.'))
        elif len(w)>2 and w not in STOPWORDS:
            vocab.add(w[:5])
    spans = []
    for m in _rx66[3].finditer(answer):
        s = m.group().strip()
        if not s or NOTICE.search(s):
            continue
        base = m.start()+m.group().index(s)
        missing = [x for x in DIGIT.finditer(s) if x.group().replace(',','.') not in numbers]
        if missing:
            spans.extend(span(base+x.start(),base+x.end()-1,.90,'number') for x in missing)
        else:
            ws = roots(s)
            if ws and sum(w not in vocab and not w.isdigit() for w in ws)/len(ws) >= .68:
                spans.append(span(base,base+len(s)-1,.79,'unsupported_addition'))
    return spans
def fast_vector(x):
    """Fixed-scale evidence for one whole response or one sentence."""
    log = math.log1p
    return [1., log(x[0]), log(x[1]), log(x[4]), log(x[6]), log(x[8]),
            log(x[9]), x[10], log(x[11]), log(x[12]), x[14], x[16], x[18],
            x[23], x[25], log(x[26]), log(x[28]+x[30]), x[31], x[32], x[33],
            x[36], x[37], log(max(0,x[34])), log(max(0,x[35])),
            *x[43:53], x[53], x[57], x[61], x[65], x[69]]
def fast_features(answer, document):
    from .feat65 import _bound65
    frame = _bound65(answer, document)
    if frame is not None and frame.fast is not None:
        whole, parts = frame.fast
        return list(whole), [(i, j, list(row)) for i, j, row in parts]
    group, units = shape(answer, document)
    vec = fast_vector(group)
    vec.extend([math.log1p(group[73]), math.log1p(group[74]), math.log1p(group[77]),
                math.log1p(group[79]), group[82], group[96], group[102], group[108],
                math.log1p(group[114]), group[120], group[126], group[132], group[138]])
    candidates = [(a,b,fast_vector(row) + row[73:78] + [group[10],group[16],group[31]])
                  for a,b,row in units]
    if frame is not None:
        frame.fast = tuple(vec), tuple((i, j, tuple(row)) for i, j, row in candidates)
    return vec, candidates
def fast_scores(features, params):
    whole, units = features
    def score(x, weights):
        logit = sum(a*b for a,b in zip(x, weights, strict=True))
        return 1 / (1 + math.exp(-max(-40., min(40., logit))))
    return ([score(whole,w) for w in params[:3]],
            [(i,j,score(v,params[3])) for i,j,v in units])
def aligned_spans(answer,document):
    """Group evidence in one pass over five lexical channels per token."""
    from .feat65 import _aligned65
    n,points=_aligned65(answer,document,align)
    digits={x.replace(',','.') for x in DIGIT.findall(document)}
    positions=0
    out=[]
    units=claims(answer)
    for i,j,s in units:
        initial=positions
        while positions<len(points) and points[positions][0]<=j:
            positions+=1
        if not s or s in document or NOTICE.search(s):
            continue
        nums=[m for m in DIGIT.finditer(s) if m[0].replace(',','.') not in digits]
        if nums:
            out.extend(span(i+m.start(),i+m.end()-1,.92,'number') for m in nums)
            continue
        words=[values for _,values,size,number,_ in points[initial:positions] if size>3 and not number]
        if not words:
            continue
        entropy,attention,proximity,unknown,paired=[sum(v)/len(v)for v in zip(*words)]
        missing=.46*unknown+.27*(1-proximity)+.13*(1-attention)+.14*(1-paired)
        # An uncertain alignment alone is insufficient to reject a supported statement.
        score=missing*(1-.04*min(1.,entropy/max(1.,math.log1p(n))))
        if len(words)>=3 and score>=.56:
            out.append(span(i,j,score,'unsupported_addition'))
    return out
