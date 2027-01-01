"""Stateless text-only features and compact forest inference. No fitted corpus IDs."""
import re

# Generated pairs of SRE tables, with public re.compile as the portable path.
def _abi66():
    import sys
    if sys.implementation.name!='cpython' or sys.byteorder!='little':return 0
    import _sre
    if _sre.CODESIZE!=4:return 0
    return {((3,10,11),20171005):10,((3,12,14),20221023):12}.get((sys.version_info[:3],_sre.MAGIC),0)

def _words66(blob,new):
    import sys,zlib
    blob=zlib.decompress(bytes.fromhex(blob))
    m=blob[0]
    lanes=blob[1+3*m:]
    n=len(lanes)//4
    k=1+2*m if new else 1+m
    data=bytearray(4*n)
    data[::4]=lanes[:n].translate(bytes.maketrans(blob[1:1+m],blob[k:k+m]))
    for i in (1,2,3):
        data[i::4]=lanes[i*n:(i+1)*n]
    if sys.byteorder=='little':
        return memoryview(data).cast('I').tolist()
    import struct
    return list(struct.unpack('<%dI'%n,data))

def _regex66(patterns,shape,blob):
    abi=_abi66()
    if not abi:return tuple(re.compile(p,f) for p,f in patterns)
    import _sre
    words=_words66(blob,abi==12)
    out=[]
    k=0
    for (p,_),(f,g,n) in zip(patterns,shape,strict=True):
        out.append(_sre.compile(p,f,words[k:k+n],g,{},(None,)*(g+1)))
        k+=n
    return tuple(out)
_rx66=_regex66((('\\d+(?:[.,]\\d+)?|[a-zа-яё]+', 2), ('(?m)^##[ \\t][^\\n]*\\n', 0), ('.+?(?:[.!?;](?=\\s|$)|\\n|$)', 0), ('не[т длв]|отс|[уУ]то', 2), ('\\b\\d+(?:[.,]\\d+)?\\b', 0), ('\\S+', 0)),((34, 0, 160), (40, 0, 28), (32, 0, 58), (34, 0, 166), (32, 0, 42), (32, 0, 16)),'78dad553cb528340109c599605362f48b213120858a67c1c2c2fea51cbc7af78ccc583e551cb47955fed0a8610898986902ab50fcb7417bbd34cb3cd66cbf53a8a7afd201c46b1236b13c1ef073bbbb6231b096d777bfe606fbfc301b5350a1dd41e6f4ac0a00be8093aa40398893d75771bdea08ec6ae09064bc1d99a00803758089d57f7e9828a0126feb81648231a25aeb6c8815080ee4b24891fde87266a86d6b6576b01cbb6f3365876e2bc0eca3285999ea3ea26c99c253b0dc31ac7a7f14974ed726098c2c0350138ff293caf8ed2451d0f224167f408914d97f44c2f90f00b7a0235f0234e57053d7d2f73895ac89fb211d92432a90188b369eaef079d3364d5b0acd552f9abae8b654ecfa124f864fc58112b770ba78ff0139ffe040bf412d91427513a55b6a954d97c2f5635d575b1f154bbb029fca354adecbc8795aeeaeaa9befe9554ed5f4ef51d848f575e')
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
_WORD = _rx66[0]
_HEADER = _rx66[1]
@lru_cache(maxsize=1)
def _claim65():
    return _rx66[2]
def claims(answer):
    out = []
    for m in _claim65().finditer(answer):
        s = m.group().strip()
        if s:
            l = m.start()+m.group().find(s)
            out.append((l,l+len(s)-1,s))
    return out
def align(answer,document):
    if _bound65(answer,document) is not None:
        index=_Document(document)
        return index.size,list(index.words(answer,True))
    from .compact_claims import align as shared_align
    return shared_align(answer,document)
from .module import STOPWORDS, predict_type, stem
WEIGHTS = Path(__file__).with_name('evidence34.zlib')
def roots(text):
    return [w[:5] for w in _WORD.findall(text.lower().replace('ё','е'))
            if w.isdigit() or (len(w)>2 and w not in STOPWORDS)]
def ngrams(seq, n):
    from .lean_body65 import ngrams as _impl65
    return _impl65(seq,n)
def shape(answer, document, semantic=None):
    from .lean_body65 import shape as _impl65
    return _impl65(answer,document,semantic)
def forest(trees, x):
    from .lean_body65 import forest as _impl65
    return _impl65(trees,x)
@lru_cache(maxsize=2)
def load(path=WEIGHTS):
    import json,zlib
    data = json.loads(zlib.decompress(Path(path).read_bytes()))
    if data['schema'] != 'evidence-34':
        raise ValueError('Unsupported evidence weights')
    return data
def style(answer):
    from .lean_body65 import style as _impl65
    return _impl65(answer)
def adjust(y, x, keywords, head):
    from .lean_body65 import adjust as _impl65
    return _impl65(y,x,keywords,head)
def estimate(answer, document, head, semantic=None):
    from .lean_body65 import estimate as _impl65
    return _impl65(answer,document,head,semantic)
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
def _phrases65(answer, document):
    frame=_bound65(answer,document)
    if frame is not None and frame.terms65 is not None:
        return frame.terms65
    parts = claims(answer)
    frames = {}
    if len(document)<=4000:
        for _,_,text in claims(document):
            seq = _WORD.findall(text.casefold().replace('ё','е'))
            frames.setdefault(len(seq),[]).append(seq)
    copied = sum(s in document for a,b,s in parts)
    values=parts,frames,copied
    if frame is not None:frame.terms65=values
    return values
def _continue_direct65(answer, document):
    if same_quantity(answer,document):
        return []
    parts,frames,copied=_phrases65(answer,document)
    spans = []
    late = None
    exact = 0
    for a,b,s in parts:
        if s in document:continue
        if _rx66[3].search(s):
            from .lean_terms65 import NOTICE
            if NOTICE.search(s):continue
        sub = replace_one(s,frames) if frames and len(s)<280 else None
        if sub is not None:
            if sub:
                left,right,kind=sub
                spans.append(span(a+left,a+right,.96,kind))
            else:
                exact+=1
            continue
        if late is None:
            from .lean_terms65 import _residual65
            late=_residual65(document,parts,copied,spans)
        late(a,b,s)
    if copied+exact==len(parts) and parts:
        return spans
    return spans or None
def same_quantity(answer,document):
    'Conservative paraphrase check for one unqualified measurement and its entity.'
    if len(answer)>200 or len(document)>420 or not _rx66[4].search(answer):
        return False
    from .lean_terms65 import same_quantity as _impl65
    return _impl65(answer,document)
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
    return _continue_direct65(answer, document)
def decode(answer, document, scores, cut, policy='adaptive', checked=False):
    from .lean_body65 import decode as _impl65
    return _impl65(answer,document,scores,cut,policy,checked)
def long_spans(answer,document):
    'Linear pass. No cross product of document windows and answer windows.'
    from .lean_body65 import long_spans as _impl65
    return _impl65(answer,document)
_FAST_PARAMS = ((-1.86156, 0.14557, 0.15779, 0.00687, 0.14586, -0.04065, 0.02033, -0.07444, 0.09417, 0.3194, 0.16131, -0.22078, -0.25853, 0.03827, 0.40097, -0.29907, -0.14859, -0.33498, -0.01444, 0.07234, -0.2332, 0.38166, -0.0613, -0.01465, 0.01655, -0.00916, 0.21309, -0.04574, -0.1786, 0.19082, 0.44539, -0.53885, 0.31131, 0.03172, -0.03235, -0.55536, -0.28748, 0.24818, -0.41584, 0.14557, -0.17795, -0.35444, -0.70377, -0.017, -0.01045, 0.24034, -0.00426, 0.50635, -0.51891, -0.23891, -0.21535, 0.02409), (-1.02392, 0.06823, 0.01488, -0.04558, 0.23254, 0.11074, -0.05012, 0.24038, 0.00715, 0.21502, 0.08086, -0.04036, -0.06137, 0.03563, 0.55772, -0.32961, -0.11713, -0.26013, 0.0142, -0.04796, -0.17689, 0.4901, -0.04862, -0.01107, -0.1447, -0.19731, 0.03076, -0.03691, -0.19032, 0.14822, 0.46073, -0.15184, 0.372, -0.00974, -0.03314, -0.40196, -0.27026, 0.12999, -0.29772, 0.09238, -0.22625, -0.37555, -0.45765, 0.13099, 0.02297, 0.25108, -0.00118, 0.27149, -0.54587, -0.22131, -0.57263, 0.02234), (-1.1501, 0.08754, 0.05507, -0.00354, 0.20949, 0.02961, -0.02595, 0.11421, 0.03599, 0.23738, 0.04469, -0.1251, -0.14323, 0.10155, 0.53287, -0.33219, -0.16227, -0.2845, 0.04221, 0.02119, -0.1944, 0.44485, -0.05482, -0.01462, -0.08986, -0.16373, 0.09781, -0.07767, -0.12869, 0.20216, 0.43773, -0.22093, 0.26314, 0.05562, -0.03118, -0.45516, -0.29204, 0.19352, -0.35394, 0.10196, -0.24102, -0.29677, -0.53249, 0.0466, 0.01021, 0.23602, -0.00346, 0.34362, -0.55463, -0.22885, -0.48951, 0.04557), (-4.30655, 0.05947, 0.11195, 0.0226, -0.37386, 0.45229, 0.11408, -0.14331, 0.15767, 0.07976, 0.06166, -0.44329, -0.38419, 0.36644, -0.14051, 0.13141, -0.12882, -0.1192, -0.09846, -0.1684, 0.28156, -1.24022, 0.14664, -0.12619, -0.18205, -0.00475, 0.23707, 0.07072, -0.4737, -0.05576, 0.55567, -0.13052, 0.13154, -0.23738, 0.04076, 0.06017, 0.16792, -0.18215, -0.67394, -0.05812, 0.88185, 2.97297, 0.16008, 0.16437, -0.80613, -0.31383, -0.15092))
def fast_vector(x):
    'Fixed-scale evidence for one whole response or one sentence.'
    from .lean_body65 import fast_vector as _impl65
    return _impl65(x)
def fast_features(answer, document):
    from .lean_body65 import fast_features as _impl65
    return _impl65(answer,document)
def fast_scores(features, params):
    from .lean_body65 import fast_scores as _impl65
    return _impl65(features,params)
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
    'Group evidence in one pass over five lexical channels per token.'
    from .lean_body65 import aligned_spans as _impl65
    return _impl65(answer,document)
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
def __getattr__(name):
    if name=='CLAIM':return _claim65()
    if name in ('_SIGNALS','divide','run'):
        from . import support_windows
        return getattr(support_windows,name)
    if name=='json':
        import json
        return json
    if name=='zlib':
        import zlib
        return zlib
    if name in ('NOTICE','DIGIT','_QUANTITIES','_LINKS','_QUALIFIED'):
        from . import lean_terms65
        return getattr(lean_terms65,name)
    if name in ('META','TURN','NEG'):
        from . import lean_body65
        return getattr(lean_body65,name)
    raise AttributeError(name)
__all__ = ('json', 'math', 're', 'zlib', 'Counter', 'lru_cache', 'Path', 'CLAIM', 'claims', 'align', 'STOPWORDS', 'predict_type', 'stem', 'WEIGHTS', 'NOTICE', 'META', 'TURN', 'DIGIT', 'NEG', 'roots', 'ngrams', 'shape', 'forest', 'load', 'style', 'adjust', 'estimate', 'span', 'replace_one', 'same_quantity', 'direct', 'decode', 'long_spans', 'fast_vector', 'fast_features', 'fast_scores', 'fast_route', 'dense', 'route', 'aligned_spans', 'select')
def __dir__():
    return sorted(set(globals()) | {'CLAIM','json','zlib','NOTICE','DIGIT','_QUANTITIES','_LINKS','_QUALIFIED','META','TURN','NEG'})

from math import exp, fsum, log
from contextlib import contextmanager
from contextvars import ContextVar


_active65 = ContextVar("spanver.alignment_scope", default=None)


class _Frame65:
    __slots__ = ("answer", "document", "aligned", "fast", "terms65")

    def __init__(self, answer, document):
        self.answer, self.document = answer, document
        self.terms65 = self.aligned = self.fast = None


@contextmanager
def alignment_scope(answer, document):
    """One synchronous request, with teardown even for copied contexts."""
    frame = _Frame65(answer, document)
    token = _active65.set(frame)
    try:
        yield
    finally:
        frame.terms65 = frame.aligned = frame.fast = frame.answer = frame.document = None
        _active65.reset(token)


def _bound65(answer, document):
    frame = _active65.get()
    if (frame is not None and frame.answer is not None and frame.answer is answer
            and frame.document is document):
        return frame
    return None


def _aligned65(answer, document, align):
    frame = _bound65(answer, document)
    if frame is None:
        return align(answer, document)
    if frame.aligned is None:
        frame.aligned = align(answer, document)
    return frame.aligned




SCHEMA = 'compact-align65-whitespace-v1'
FEATURE_NAMES = ('entropy', 'attention', 'cosine', 'novelty', 'paired')
_TOKEN = _rx66[5]


class _Document:
    """One request. Stream source terms and retain counts and ordered pairs."""

    __slots__ = ('size', 'exact', 'roots', 'prefixes', 'pairs', 'weights')

    def __init__(self, document):
        text = _HEADER.sub('', document).casefold().replace('ё', 'е')
        exact = {}
        pairs = set()
        prev = None
        n = 0
        for m in _WORD.finditer(text):
            term = m[0]
            entry = exact.get(term)
            if entry is None:
                entry = exact[term] = [0, stem(term)]
            entry[0] += 1
            root = entry[1]
            if prev is not None:
                pairs.add((prev, root))
            prev = root
            n += 1
        roots, prefixes = {}, {}
        for frequency, root in exact.values():
            prefix = root[:4]
            roots[root] = roots.get(root, 0) + frequency
            prefixes[prefix] = prefixes.get(prefix, 0) + frequency
        self.size = n
        self.exact, self.roots, self.prefixes = exact, roots, prefixes
        self.pairs = pairs
        self.weights = exp(9), exp(6), exp(3)

    def _vector(self, u, v, z):
        # Preserve the arithmetic and operand order in compact_claims.align.
        exact, outside, prefix = self.weights
        a, c, d, e = u * exact, (v-u) * outside, (z-v) * prefix, self.size-z
        total = a+c+d+e+outside
        entropy = log(total)-(9*a+6*c+3*d+6*outside)/total
        return (entropy, 1-outside/total, 1. if u else 2/3 if v else 1/3 if z else 0.,
                int(v == 0))

    def words(self, answer, detailed):
        last = None
        cached = {}
        pairs = self.pairs
        for m in _WORD.finditer(answer):
            original = m[0]
            word = original.casefold().replace('ё', 'е')
            known = cached.get(word)
            if known is None:
                entry = self.exact.get(word)
                u, root = (0, stem(word)) if entry is None else entry
                v, z = self.roots.get(root, 0), self.prefixes.get(root[:4], 0)
                four = self._vector(u, v, z)
                if len(cached) < 8192 and len(word) <= 512:
                    cached[word] = (root, four)
            else:
                root, four = known
            values = (*four, int((last, root) in pairs))
            last = root
            if detailed:
                yield m.start(), values, len(word), word[0].isdigit(), original[0].isupper()
            else:
                yield m.start(), values


class _Mean:
    """Bound each transposition to 256 rows, retain one partial per block."""

    __slots__ = ('block', 'parts', 'count')

    def __init__(self):
        self.block, self.parts, self.count = [], [], 0

    def _flush(self):
        self.parts.append(tuple(map(fsum, zip(*self.block))))
        self.block.clear()

    def add(self, vector):
        self.block.append(vector)
        self.count += 1
        if len(self.block) == 256:
            self._flush()

    def value(self):
        if not self.count:
            return (0., 0., 0., 0., 0.)
        if self.block:
            self._flush()
        return tuple(fsum(row[i] for row in self.parts) / self.count for i in range(5))


def iter_words(answer: str, document: str):
    """Yield (answer_start, vector, normalized_length, is_digit, is_upper)."""
    yield from _Document(document).words(answer, True)


def iter_tokens(answer: str, document: str):
    """Yield (start, end_inclusive, five_features) for each original whitespace token.

    A token containing several lexical words has the mean of their vectors.
    A token without lexical words is an absent key (u=v=z=0, paired=0).
    It neither consumes nor resets the previous lexical word.
    """
    frame = _bound65(answer, document)
    if frame is None or frame.aligned is None:
        index = _Document(document)
        words = index.words(answer, False)
    else:
        index = None
        size, rows = frame.aligned
        words = iter(rows)
    active = next(words, None)
    absent = None
    for token in _TOKEN.finditer(answer):
        stop = token.end()
        if active is None or active[0] >= stop:
            if absent is None:
                if index is None:
                    # Zero lexical counts leave the n source keys and the outside key.
                    outside = exp(6)
                    total = size + outside
                    absent = (log(total) - 6*outside/total, 1-outside/total, 0., 1, 0)
                else:
                    absent = (*index._vector(0, 0, 0), 0)
            vector = absent
        else:
            vector = active[1]
            active = next(words, None)
            if active is not None and active[0] < stop:
                aggregate = _Mean()
                aggregate.add(vector)
                while active is not None and active[0] < stop:
                    aggregate.add(active[1])
                    active = next(words, None)
                vector = aggregate.value()
        yield token.start(), stop-1, vector


def summary(answer: str, document: str) -> dict:
    """One equally weighted row per token, no rounding and no stored input text."""
    aggregate = _Mean()
    for _, _, values in iter_tokens(answer, document):
        aggregate.add(values)
    return {
        'tokens': aggregate.count,
        'token_feature_means': list(aggregate.value()),
        'token_feature_schema': SCHEMA,
    }

# Last result per operation inside a single postprocessing call. The guarded
# callers never mutate any of the shared records. Do not use this for public API calls.
from functools import wraps as _wraps66
_math66=ContextVar("spanver.postprocess66",default=None)

def _once66(fn):
    @_wraps66(fn)
    def call(*args,**kw):
        slots=_math66.get()
        if not slots or kw:return fn(*args,**kw)
        old=slots.get(fn)
        if old is not None:
            prev,value=old
            if len(args)==len(prev) and all(x is y for x,y in zip(args,prev)):return value
            if fn.__name__=='_risk_matrix' and len(args)==len(prev)==2 and args[0] is prev[0] and args[1]==prev[1]:
                return value
        value=fn(*args)
        slots[fn]=args,value
        return value
    return call

@contextmanager
def _post66(a,d):
    slots={None:True} if _bound65(a,d) is not None else None
    token=_math66.set(slots)
    try:
        yield
    finally:
        if slots is not None:slots.clear()
        _math66.reset(token)
