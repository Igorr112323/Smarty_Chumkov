"""Stateless text-only features and compact forest inference. No fitted corpus IDs."""
import json
import math
import re
import zlib
from collections import Counter
from functools import lru_cache
from pathlib import Path

from .claim_inference import claims
from .compact_claims import align
from .support_windows import _HEADER, _SIGNALS, _WORD, divide, run
from .module import STOPWORDS, predict_type, stem

WEIGHTS = Path(__file__).with_name('evidence34.zlib')
NOTICE = re.compile(r'нет (?:\w+ ){0,3}(?:информац|сведен|ответ|данн|упомин)|не (?:указ|содерж|упом|говор|привед|привод|дан[аоы]? |сообщ|найден|удалось|наш[её]л|представ|раскры|опис|присутств)|отсутству|недостаточн|нельзя (?:сказ|опред)|невозможно|[уУ]точнит', re.I)
META = re.compile(r'документ|контекст|предоставлен|представлен|в тексте|источник|материал|на ваш вопрос|запрос|отрывк', re.I)
TURN = re.compile(r'однако|тем не менее|например|при этом|в частности|кроме того|можно|но |хотя|также|чтобы|таким образом|если|исходя из', re.I)
DIGIT = re.compile(r'\b\d+(?:[.,]\d+)?\b')
NEG = re.compile(r'(?<!\w)(?:не|нет|никогда|без|ни)(?!\w)', re.I)


def roots(text):
    return [w[:5] for w in _WORD.findall(text.lower().replace('ё','е'))
            if w.isdigit() or (len(w)>2 and w not in STOPWORDS)]


def ngrams(seq, n):
    return set(zip(*(seq[k:] for k in range(n))))


def shape(answer, document, semantic=None):
    """Describe support, dependence on one source passage, and local changes of topic."""
    n, token = align(answer, document)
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
        f += [int(bool(rule.search(s))) for rule in _SIGNALS]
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


@lru_cache(maxsize=2)
def load(path=WEIGHTS):
    data = json.loads(zlib.decompress(Path(path).read_bytes()))
    if data['schema'] != 'evidence-34':
        raise ValueError('Unsupported evidence weights')
    return data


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


def span(a,b,p,kind):
    value = round(min(1.,max(0.,p)), 6)
    return dict(start=a,end=b,risk=value,confidence=value,type=kind)


def replace_one(s, sentences):
    """One substituted token in a near-exact source sentence, including swapped dates."""
    words = list(_WORD.finditer(s))
    if len(words)<3:
        return None
    terms = [w.group().casefold().replace('ё','е') for w in words]
    for original in sentences.get(len(words),()):
        if terms == original:
            return ()
    for original in sentences.get(len(words),()):
        diff = [i for i,(x,y) in enumerate(zip(terms,original)) if x!=y]
        if len(diff)!=1:
            continue
        i=diff[0]
        token = words[i]
        if terms[i][0].isdigit() and original[i][0].isdigit():
            if terms[i].replace(',','.')==original[i].replace(',','.'):
                return ()
            kind='number'
        elif terms[i][:4]==original[i][:4] and len(terms[i])>=5:
            continue
        elif token.group()[0].isupper():
            kind='entity'
        elif terms[i] in ('января','февраля','марта','апреля','мая','июня','июля',
                           'августа','сентября','октября','ноября','декабря'):
            kind='temporal'
        elif terms[i] in ('разрешено','запрещено','открыт','закрыт','включена','отключена'):
            kind='contradiction'
        else:
            continue
        return token.start(),token.end()-1,kind
    return None


_QUANTITIES = {
    **dict.fromkeys(('стоит','стоят','стоил','стоило','стоила','цена','стоимость','стоимостью'),'@price'),
    **dict.fromkeys(('длится','занимает','продолжительность','длительность'),'@duration'),
    **dict.fromkeys(('весит','вес','масса'),'@weight'),
    **dict.fromkeys(('протяжённость','протяженность','длина'),'@length'),
}
_LINKS = {'составляет','составляла','составлял','составило','равен','равна','равно','равняется','это','на','в','у','за'}
_QUALIFIED = re.compile(r'\b(?:не|нет|около|примерно|менее|более|больше|меньше|до|от|максимум|минимум|может|или|без)\b',re.I)


def same_quantity(answer,document):
    """Conservative paraphrase check for one unqualified measurement and its entity."""
    if len(answer)>200 or len(document)>420 or not DIGIT.search(answer):
        return False
    if _QUALIFIED.search(answer) or _QUALIFIED.search(document):
        return False
    def normalize(s):
        words = _WORD.findall(s.casefold())
        relation = [_QUANTITIES[w] for w in words if w in _QUANTITIES]
        nums = [x.replace(',','.') for x in DIGIT.findall(s)]
        terms = [stem(w) for w in words if w not in _QUANTITIES and w not in _LINKS and not w[0].isdigit()]
        return relation,nums,terms
    rel,values,words = normalize(answer)
    if len(rel)!=1 or len(words)<2:
        return False
    links,nums,terms = normalize(document)
    if links!=rel or values!=nums or len(nums)>2 or not Counter(words)<=Counter(terms):
        return False
    # The measurement and its unit must remain together, including any currency.
    target = re.escape(values[-1]).replace(r'\.',r'[.,]')
    unit = re.compile(r'(?<!\d)'+target+r'(?!\d)\s*([а-яёa-z%₽]+)',re.I)
    left,right = unit.search(answer),unit.search(document)
    return bool(left and right and stem(left[1].lower())==stem(right[1].lower()))


def direct(answer, document):
    """Resolve small literal substitutions only with a common sentence frame."""
    if not answer.strip():
        return []
    if answer.strip() in document:
        return []
    if not document.strip():
        return [span(0,len(answer)-1,1.,'unsupported_addition')]
    if len(answer)>2500 or len(document)>24000:
        return None
    if same_quantity(answer,document):
        return []
    actual = {x.replace(',','.') for x in DIGIT.findall(document)}
    parts = claims(answer)
    spans = []
    source = document.casefold()
    masked = DIGIT.sub('#',source)
    frames = {}
    if len(document)<=4000:
        for _,_,text in claims(document):
            seq = _WORD.findall(text.casefold().replace('ё','е'))
            frames.setdefault(len(seq),[]).append(seq)
    copied = sum(s in document for a,b,s in parts)
    exact = 0
    for a,b,s in parts:
        if s in document or NOTICE.search(s):
            continue
        sub = replace_one(s,frames) if frames and len(s)<280 else None
        if sub is not None:
            if sub:
                left,right,kind=sub
                spans.append(span(a+left,a+right,.96,kind))
            else:
                exact+=1
            continue
        numbers = [x for x in DIGIT.finditer(s) if x.group().replace(',','.') not in actual]
        if numbers:
            low = s.casefold()
            before = low[:numbers[0].start()].strip()
            after = low[numbers[-1].end():].strip(' .!?')
            frame = DIGIT.sub('#',low).strip(' .!?')
            literal = len(before)+len(after)>=5 and frame in masked
            if literal or (len(document)<=400 and len(s)<=180 and len(roots(s))>=2) or copied>=max(1,len(parts)-2):
                for m in numbers:
                    spans.append(span(a+m.start(),a+m.end()-1,.98 if literal else .86,'number'))
                continue
        if len(document)<=600 and len(s)<240:
            target = s.lower().strip('.!?')
            if len(target)>9:
                if ' не ' in target and target.replace(' не ',' ',1) in document.lower():
                    pos = a+target.index(' не ')+1
                    spans.append(span(pos,pos+1,.95,'contradiction'))
                elif any(t.replace(' не ',' ',1).strip() == target and ' не ' in t
                         for t in re.split(r'[.!?\n]',document.lower())):
                    spans.append(span(a,b,.94,'contradiction'))
                elif len(roots(s))>=3 and not set(roots(s)).intersection(roots(document)):
                    spans.append(span(a,b,.87,'unsupported_addition'))
    if copied+exact==len(parts) and parts:
        return spans
    return spans or None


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
    for m in re.finditer(r'(?:[^.!?\n]|\.(?=\d)){1,1400}(?:[.!?]+|$)?',answer):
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


# Interpretable ridge-logistic slopes fitted on development train only.
# Ordered by fast_vector, followed by the whole-only and sentence-only terms.
# Factor                       any       whole     coverage    sentence
_FAST_FACTORS = (
    ('bias',                      -1.86156,  -1.02392,  -1.15010,  -4.30655),
    ('chars',                      0.14557,   0.06823,   0.08754,   0.05947),
    ('words',                      0.15779,   0.01488,   0.05507,   0.11195),
    ('repetitions',                0.00687,  -0.04558,  -0.00354,   0.02260),
    ('missing_names',              0.14586,   0.23254,   0.20949,  -0.37386),
    ('missing_numbers',           -0.04065,   0.11074,   0.02961,   0.45229),
    ('missing_words',              0.02033,  -0.05012,  -0.02595,   0.11408),
    ('missing_share',             -0.07444,   0.24038,   0.11421,  -0.14331),
    ('unknown_run',                0.09417,   0.00715,   0.03599,   0.15767),
    ('known_run',                  0.31940,   0.21502,   0.23738,   0.07976),
    ('relative_run',               0.16131,   0.08086,   0.04469,   0.06166),
    ('bigram_share',              -0.22078,  -0.04036,  -0.12510,  -0.44329),
    ('trigram_share',             -0.25853,  -0.06137,  -0.14323,  -0.38419),
    ('best_passage',               0.03827,   0.03563,   0.10155,   0.36644),
    ('passage_ratio',              0.40097,   0.55772,   0.53287,  -0.14051),
    ('negations',                 -0.29907,  -0.32961,  -0.33219,   0.13141),
    ('clauses',                   -0.14859,  -0.11713,  -0.16227,  -0.12882),
    ('notice',                    -0.33498,  -0.26013,  -0.28450,  -0.11920),
    ('meta',                      -0.01444,   0.01420,   0.04221,  -0.09846),
    ('transition',                 0.07234,  -0.04796,   0.02119,  -0.16840),
    ('notice_meta',               -0.23320,  -0.17689,  -0.19440,   0.28156),
    ('notice_transition',          0.38166,   0.49010,   0.44485,  -1.24022),
    ('notice_tail',               -0.06130,  -0.04862,  -0.05482,   0.14664),
    ('notice_position',           -0.01465,  -0.01107,  -0.01462,  -0.12619),
    ('contrast',                   0.01655,  -0.14470,  -0.08986,  -0.18205),
    ('example',                   -0.00916,  -0.19731,  -0.16373,  -0.00475),
    ('scope',                      0.21309,   0.03076,   0.09781,   0.23707),
    ('modality',                  -0.04574,  -0.03691,  -0.07767,   0.07072),
    ('list',                      -0.17860,  -0.19032,  -0.12869,  -0.47370),
    ('quantity',                   0.19082,   0.14822,   0.20216,  -0.05576),
    ('layout',                     0.44539,   0.46073,   0.43773,   0.55567),
    ('quote',                     -0.53885,  -0.15184,  -0.22093,  -0.13052),
    ('attribution',                0.31131,   0.37200,   0.26314,   0.13154),
    ('abstract',                   0.03172,  -0.00974,   0.05562,  -0.23738),
    ('entropy',                   -0.03235,  -0.03314,  -0.03118,   0.04076),
    ('attention',                 -0.55536,  -0.40196,  -0.45516,   0.06017),
    ('cosine',                    -0.28748,  -0.27026,  -0.29204,   0.16792),
    ('unknown',                    0.24818,   0.12999,   0.19352,  -0.18215),
    ('paired',                    -0.41584,  -0.29772,  -0.35394,  -0.67394),
    ('document_words',             0.14557,   0.09238,   0.10196,      None),
    ('claims',                    -0.17795,  -0.22625,  -0.24102,      None),
    ('length_ratio',              -0.35444,  -0.37555,  -0.29677,      None),
    ('notices',                   -0.70377,  -0.45765,  -0.53249,      None),
    ('repetition_factor',         -0.01700,   0.13099,   0.04660,      None),
    ('max_unknown_count',         -0.01045,   0.02297,   0.01021,      None),
    ('max_unknown_share',          0.24034,   0.25108,   0.23602,      None),
    ('max_unknown_run',           -0.00426,  -0.00118,  -0.00346,      None),
    ('max_missing_lexemes',        0.50635,   0.27149,   0.34362,      None),
    ('max_bigrams',               -0.51891,  -0.54587,  -0.55463,      None),
    ('max_trigrams',              -0.23891,  -0.22131,  -0.22885,      None),
    ('max_passage_overlap',       -0.21535,  -0.57263,  -0.48951,      None),
    ('max_outside',                0.02409,   0.02234,   0.04557,      None),
    ('left',                          None,      None,      None,  -0.05812),
    ('right',                         None,      None,      None,   0.88185),
    ('length',                        None,      None,      None,   2.97297),
    ('first',                         None,      None,      None,   0.16008),
    ('last',                          None,      None,      None,   0.16437),
    ('overall_unknown',               None,      None,      None,  -0.80613),
    ('overall_bigrams',               None,      None,      None,  -0.31383),
    ('overall_notice',                None,      None,      None,  -0.15092),
)
_FAST_PARAMS = tuple(tuple(row[col] for row in _FAST_FACTORS if row[col] is not None)
                     for col in range(1, 5))


def fast_vector(x):
    """Fixed-scale evidence for one whole response or one sentence."""
    log = math.log1p
    return [1., log(x[0]), log(x[1]), log(x[4]), log(x[6]), log(x[8]),
            log(x[9]), x[10], log(x[11]), log(x[12]), x[14], x[16], x[18],
            x[23], x[25], log(x[26]), log(x[28]+x[30]), x[31], x[32], x[33],
            x[36], x[37], log(max(0,x[34])), log(max(0,x[35])),
            *x[43:53], x[53], x[57], x[61], x[65], x[69]]


def fast_features(answer, document):
    group, units = shape(answer, document)
    vec = fast_vector(group)
    vec.extend([math.log1p(group[73]), math.log1p(group[74]), math.log1p(group[77]),
                math.log1p(group[79]), group[82], group[96], group[102], group[108],
                math.log1p(group[114]), group[120], group[126], group[132], group[138]])
    candidates = [(a,b,fast_vector(row) + row[73:78] + [group[10],group[16],group[31]])
                  for a,b,row in units]
    return vec, candidates


def fast_scores(features, params):
    whole, units = features
    def score(x, weights):
        logit = sum(a*b for a,b in zip(x, weights, strict=True))
        return 1 / (1 + math.exp(-max(-40., min(40., logit))))
    return ([score(whole,w) for w in params[:3]],
            [(i,j,score(v,params[3])) for i,j,v in units])



def fast_route(answer, document):
    # Comparable lengths make overlapping D1 windows expensive.
    return 5*len(answer) >= 2*len(document)


def dense(answer, document):
    return (sum(answer.count(c) for c in '.!?;\n') > 48 or
            sum(document.count(c) for c in '.!?;\n') > 160 or
            answer.count(' ') > max(300, len(answer)//3))


def route(answer,document):
    if len(answer)>3500 or len(document)>24000:
        return 'stream'
    if WEIGHTS.is_file():
        return 'forest'
    # Limit the cost of pairwise candidate generation for multi-claim inputs.
    if dense(answer,document) or (not fast_route(answer,document) and len(claims(answer))>=15):
        return 'alignment'
    return 'ranker'


def aligned_spans(answer,document):
    """Group evidence in one pass over five lexical channels per token."""
    n,points=align(answer,document)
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


def select(answer,document,head=None,semantic=None):
    if len(answer)>3500 or len(document)>24000:
        return long_spans(answer,document)
    portable = head is None and not WEIGHTS.is_file()
    if portable and dense(answer,document):
        return [] if answer.strip() in document else aligned_spans(answer,document)
    special = direct(answer,document)
    if special is not None:
        return special
    if portable:
        if fast_route(answer,document):
            scores = fast_scores(fast_features(answer,document),_FAST_PARAMS)
            return decode(answer,document,scores,.26,'adaptive',checked=True)
        if route(answer,document)=='alignment':
            return aligned_spans(answer,document)
        # The product layer computes answer risk and mixture once after selection.
        from .module import lexical_session
        from .ranker import select_spans
        with lexical_session():
            return select_spans(answer,document)
    head = head or load()
    return decode(answer,document,estimate(answer,document,head,semantic),head['cut'],head['policy'],checked=True)
